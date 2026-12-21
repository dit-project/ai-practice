"""40번 노트북이 생성한 outputs/deploy/main.py 를 실제 uvicorn 프로세스로 띄워 시험한다.

usage: python test_40_server.py REPO OUT.json
- 노트북 셀 23 을 임시 폴더에서 실행해 main.py 를 만든다(노트북 코드 그대로).
- 서버는 별도 프로세스(uvicorn)로 띄우고, 끝나면 반드시 종료·포트 해제를 확인한다.
- 답변 로직은 노트북의 교육용 하드코딩이다(실제 LLM 연동 서버가 아님).
"""
import json, os, socket, subprocess, sys, tempfile, time, shutil, io, contextlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

REPO = Path(sys.argv[1]); OUT = Path(sys.argv[2])
R = []


def rec(tid, desc, expected, actual, ok, note=''):
    R.append(dict(id=tid, target=desc, expected=expected, actual=actual, result='PASS' if ok else 'FAIL', note=note))
    print(f"[{'PASS' if ok else 'FAIL'}] {tid} {desc} :: expected={expected} actual={actual}")


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def port_open(port):
    s = socket.socket(); s.settimeout(0.3)
    try:
        return s.connect_ex(('127.0.0.1', port)) == 0
    finally:
        s.close()


def start(deploy, port):
    log = open(deploy / f'uvicorn_{port}.log', 'w', encoding='utf-8')
    p = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'main:app', '--host', '127.0.0.1', '--port', str(port)],
                         cwd=deploy, stdout=log, stderr=subprocess.STDOUT)
    t0 = time.time()
    while time.time() - t0 < 30:
        try:
            if requests.get(f'http://127.0.0.1:{port}/health', timeout=1).status_code == 200:
                return p, time.time() - t0
        except Exception:
            time.sleep(0.2)
    return p, None


def stop(p, port):
    p.terminate()
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill(); p.wait(timeout=10)
    t0 = time.time()
    while port_open(port) and time.time() - t0 < 10:
        time.sleep(0.2)
    return not port_open(port), p.returncode


def main():
    nb = json.loads((REPO / 'part7/40_deployment.ipynb').read_text(encoding='utf-8'))
    cell = ''.join(nb['cells'][23]['source'])
    tmp = Path(tempfile.mkdtemp())
    (tmp / 'part7').mkdir()
    old = os.getcwd(); os.chdir(tmp / 'part7')
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(cell, '40#cell23', 'exec'), {})
    finally:
        os.chdir(old)
    deploy = tmp / 'outputs' / 'deploy'
    files = sorted(f.name for f in deploy.iterdir())
    rec('S40-files', '셀 23 생성 파일', ['.dockerignore', 'Dockerfile', 'docker-compose.yml', 'main.py', 'requirements.txt'],
        files, {'main.py', 'requirements.txt', 'Dockerfile', 'docker-compose.yml', '.dockerignore'} <= set(files))
    port = free_port()
    p, boot = start(deploy, port)
    rec('S40-boot', 'uvicorn 실제 기동 → /health 200', '30초 안', None if boot is None else f'{boot:.2f}s', boot is not None)
    if boot is None:
        stop(p, port); return finish(tmp)
    base = f'http://127.0.0.1:{port}'
    try:
        r = requests.get(f'{base}/health', timeout=5)
        rec('S40-health', 'GET /health', {'status': 'ok', 'version': '1.0.0'}, r.json(), r.status_code == 200 and r.json() == {'status': 'ok', 'version': '1.0.0'})
        r = requests.post(f'{base}/answer', json={'question': '재택근무는 몇 회까지 되나요?'}, timeout=5)
        j = r.json()
        rec('S40-answer', 'POST /answer 정상 질문', '200 + answer/sources/confidence/latency_ms', (r.status_code, sorted(j)),
            r.status_code == 200 and {'answer', 'sources', 'confidence', 'latency_ms'} <= set(j), note='답변은 교육용 하드코딩 (LLM 미연동)')
        for tid, body, exp in [('S40-empty', {'question': ''}, 422), ('S40-max-ok', {'question': '가' * 500}, 200),
                               ('S40-too-long', {'question': '가' * 501}, 422), ('S40-topk0', {'question': 'x', 'top_k': 0}, 422),
                               ('S40-topk11', {'question': 'x', 'top_k': 11}, 422), ('S40-missing', {}, 422),
                               ('S40-type', {'question': 123}, 422)]:
            r = requests.post(f'{base}/answer', json=body, timeout=5)
            rec(tid, f'POST /answer {str(body)[:40]}', exp, r.status_code, r.status_code == exp)
        r = requests.post(f'{base}/answer', data='{bad json', headers={'Content-Type': 'application/json'}, timeout=5)
        rec('S40-badjson', 'POST /answer 깨진 JSON', 422, r.status_code, r.status_code == 422)
        r = requests.get(f'{base}/openapi.json', timeout=5)
        paths = sorted(r.json().get('paths', {}))
        rec('S40-openapi', 'GET /openapi.json 경로', ['/answer', '/health'], paths, r.status_code == 200 and paths == ['/answer', '/health'])
        r = requests.get(f'{base}/docs', timeout=5)
        rec('S40-docs', 'GET /docs (Swagger UI)', 200, r.status_code, r.status_code == 200 and 'swagger' in r.text.lower())
        def one(i):
            return requests.post(f'{base}/answer', json={'question': f'질문 {i}'}, timeout=30).status_code
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=50) as ex:
            codes = list(ex.map(one, range(200)))
        dt = time.time() - t0
        rec('S40-concurrent', '동시 요청 200건 (50 스레드)', '모두 200', {c: codes.count(c) for c in set(codes)},
            codes.count(200) == 200, note=f'{dt:.2f}s')
    finally:
        closed, rc = stop(p, port)
        rec('S40-stop', '서버 종료 후 포트 해제', True, closed, closed, note=f'returncode={rc}')
    # 재기동
    port2 = free_port()
    p2, boot2 = start(deploy, port2)
    ok2 = boot2 is not None and requests.get(f'http://127.0.0.1:{port2}/health', timeout=5).status_code == 200
    closed2, _ = stop(p2, port2)
    rec('S40-restart', '재기동 → /health 200 → 종료', True, (ok2, closed2), ok2 and closed2)
    finish(tmp)


def finish(tmp):
    logs = {f.name: f.read_text(encoding='utf-8', errors='replace')[-1500:] for f in (tmp / 'outputs' / 'deploy').glob('uvicorn_*.log')}
    OUT.write_text(json.dumps({'results': R, 'uvicorn_logs_tail': logs,
                               'summary': {k: sum(1 for r in R if r['result'] == k) for k in ('PASS', 'FAIL')}},
                              ensure_ascii=False, indent=1), encoding='utf-8')
    shutil.rmtree(tmp, ignore_errors=True)
    print({k: sum(1 for r in R if r['result'] == k) for k in ('PASS', 'FAIL')})


if __name__ == '__main__':
    main()
