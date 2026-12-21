"""40번 집중 시험 시나리오를 만든다. usage: python make_scen40.py OUT.json"""
import json
import sys

SERVER_CELL = "a946db4e"      # 5절 — 실제 서버를 띄워 동시 요청 시험
APP_CELL = "48e5484e"         # 5절 — app_async 정의
GRAPH_CELL = "41177a08"       # 5절 — comparison 으로 그래프

PROBE = r'''
import json as _j, socket as _s, threading as _th, time as _t
def _vr_probe(label):
    _t.sleep(0.5)
    names = [t.name for t in _th.enumerate()]
    info = {"label": label, "threads_total": len(names),
            "anyio_worker_threads": sum("AnyIO worker" in n for n in names)}
    try:
        import psutil
        conns = psutil.Process().net_connections(kind="tcp")
        info["listen_ports"] = sorted(c.laddr.port for c in conns if c.status == psutil.CONN_LISTEN)
        info["tcp_conns_total"] = len(conns)
    except Exception as e:
        info["psutil_error"] = repr(e)[:200]
    g = globals()
    if "server_thread" in g:
        with _s.socket(_s.AF_INET, _s.SOCK_STREAM) as p:
            p.settimeout(1)
            info["port"] = g["port"]
            info["port_open"] = p.connect_ex(("127.0.0.1", g["port"])) == 0
        info["server_thread_alive"] = g["server_thread"].is_alive()
        info["listening_socket_fileno"] = g["server_sock"].fileno()
        info["server_started_flag"] = bool(g["server"].started)
        info["n_sent"] = g.get("n_sent"); info["n_failed"] = g.get("n_failed")
        info["comparison_n"] = [c["n"] for c in g.get("comparison", [])]
        info["comparison_keys"] = sorted(g["comparison"][0]) if g.get("comparison") else []
        info["comparison"] = [{k: round(float(v), 4) for k, v in c.items()} for c in g.get("comparison", [])]
    print("__PROBE__" + _j.dumps(info, ensure_ascii=False))
'''


def probe(label):
    return {"name": label, "code": f"_vr_probe({label!r})"}


BAD_JSON = '''
from fastapi import FastAPI
import asyncio, time
app_async = FastAPI(title="시험용 — 응답 내용이 틀린 서버")
@app_async.get("/sync")
def _bad_sync():
    time.sleep(WAIT_TIME)
    return {"mode": "sync"}
@app_async.get("/async")
async def _bad_async():
    await asyncio.sleep(WAIT_TIME)
    return {"mode": "WRONG"}
'''
BAD_STATUS = '''
from fastapi import FastAPI, HTTPException
import asyncio, time
app_async = FastAPI(title="시험용 — 500 을 돌려주는 서버")
@app_async.get("/sync")
def _bad_sync():
    raise HTTPException(status_code=500, detail="고의 오류")
@app_async.get("/async")
async def _bad_async():
    await asyncio.sleep(WAIT_TIME)
    return {"mode": "async"}
'''
BAD_STARTUP = '''
from contextlib import asynccontextmanager
from fastapi import FastAPI
@asynccontextmanager
async def _bad_lifespan(app):
    raise RuntimeError("고의 시작 실패")
    yield
app_async = FastAPI(title="시험용 — 시작하지 못하는 서버", lifespan=_bad_lifespan)
'''
DROP_CONN = '''
from fastapi import FastAPI
import asyncio, time, os
app_async = FastAPI(title="시험용 — 도중에 서버가 내려가는 경우")
@app_async.get("/sync")
def _sync():
    time.sleep(WAIT_TIME)
    return {"mode": "sync"}
_hits = [0]
@app_async.get("/async")
async def _async():
    _hits[0] += 1
    if _hits[0] == 5:
        server.should_exit = True      # 요청을 처리하다 말고 서버가 내려간다
    await asyncio.sleep(WAIT_TIME)
    return {"mode": "async"}
'''

steps = [
    {"run": "through", "cell_id": APP_CELL},
    {"name": "define-probe", "code": PROBE},
    probe("0-before-server"),
    {"run": "cell", "cell_id": SERVER_CELL, "note": "1차 (전체 실행 순서)"},
    probe("1-after-first-run"),
    {"run": "cell", "cell_id": SERVER_CELL, "note": "같은 커널에서 2차"},
    probe("2-after-second-run"),
    {"run": "cell", "cell_id": SERVER_CELL, "note": "같은 커널에서 3차"},
    probe("3-after-third-run"),
    {"name": "inject-bad-json", "code": BAD_JSON},
    {"run": "cell", "cell_id": SERVER_CELL, "expect_error": True, "note": "고의 오류: 응답 내용 불일치"},
    probe("4-after-bad-json"),
    {"name": "inject-bad-status", "code": BAD_STATUS},
    {"run": "cell", "cell_id": SERVER_CELL, "expect_error": True, "note": "고의 오류: HTTP 500"},
    probe("5-after-bad-status"),
    {"name": "inject-drop", "code": DROP_CONN},
    {"run": "cell", "cell_id": SERVER_CELL, "expect_error": True, "note": "고의 오류: 측정 도중 서버 종료"},
    probe("6-after-server-drop"),
    {"name": "inject-bad-startup", "code": BAD_STARTUP},
    {"run": "cell", "cell_id": SERVER_CELL, "expect_error": True, "note": "고의 오류: 서버 시작 실패"},
    probe("7-after-bad-startup"),
    {"run": "cell", "cell_id": APP_CELL, "note": "원래 앱으로 되돌림"},
    {"run": "cell", "cell_id": SERVER_CELL, "note": "오류 시험 뒤 정상 실행"},
    probe("8-after-recovery"),
    {"run": "cell", "cell_id": GRAPH_CELL, "note": "comparison 으로 그래프"},
]
json.dump({"steps": steps}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("steps", len(steps))
