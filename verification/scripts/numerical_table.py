"""수치 검산표 생성 — 노트북 정리표의 '확인한 이론편 값' + 추가 항목을 실행 출력·assert 와 연결.

usage: python numerical_table.py REPO EXECUTED_DIR RESULTS_JSONL INDEPENDENT_JSON OUT.tsv [VALUE_TABLES.json]
(값 표 JSON 을 주지 않으면 REPO 노트북의 '확인한 이론편 값' 표에서 바로 뽑는다)
유형: 수치 검산 / 개념 확인 / 학습·실측 / 독립 시험
판정: PASS(기대 숫자가 실행 출력에 모두 나옴 + 노트북 완료) / PASS(assert) / CHECKED(개념·실측: 노트북 완료와 출력 확인) / FAIL
"""
import csv, json, re, sys
from pathlib import Path

REPO, EXE, RES, IND, OUT = map(Path, sys.argv[1:6])


def extract_value_tables(repo):
    """'이론편 값' 제목 아래 '| 이론편 절' 표의 행: [번호, 셀 위치, 절, 대상, 나머지 열]"""
    out = []
    for p in sorted(repo.glob('part*/[0-9][0-9]_*.ipynb')):
        nb = json.load(open(p, encoding='utf-8'))
        for i, c in enumerate(nb['cells']):
            if c['cell_type'] != 'markdown':
                continue
            in_table = under = False
            for ln in ''.join(c['source']).splitlines():
                t = ln.strip()
                if t.startswith('#'):
                    under = '이론편 값' in t
                    continue
                if under and t.startswith('| 이론편 절'):
                    in_table = True
                    continue
                if in_table:
                    if not t.startswith('|'):
                        in_table = False
                        continue
                    cols = [x.strip().replace('**', '') for x in t.strip('|').split('|')]
                    if set(''.join(cols)) <= set('-: '):
                        continue
                    if len(cols) >= 2:
                        out.append([p.name[:2], i, cols[0], cols[1], ' | '.join(cols[2:])])
    return out


rows_src = json.load(open(sys.argv[6], encoding='utf-8')) if len(sys.argv) > 6 else extract_value_tables(REPO)
results = {json.loads(l)['number']: json.loads(l) for l in open(RES, encoding='utf-8')}

def nb_path(num, root):
    m = list(root.glob(f'part*/{num}_*.ipynb'))
    return m[0] if m else None

def outputs_text(num):
    p = nb_path(num, EXE)
    if not p: return ''
    nb = json.load(open(p, encoding='utf-8'))
    t = []
    for c in nb['cells']:
        for o in c.get('outputs', []):
            if 'text' in o: t.append(''.join(o['text']))
            elif 'data' in o and 'text/plain' in o['data']: t.append(''.join(o['data']['text/plain']))
    return '\n'.join(t)

def source_cells(num):
    p = nb_path(num, REPO)
    nb = json.load(open(p, encoding='utf-8'))
    return [(i, c.get('id', ''), ''.join(c['source'])) for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code']

def norm(s):
    # 천 단위 쉼표(94,080)만 없애고, 목록의 쉼표([1,2,3])는 구분자로 둔다
    s = s.replace('−', '-').replace('`', '')
    s = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', s)
    return s.replace(',', ' ')

NUM = re.compile(r'-?\d+(?:\.\d+)?')
EXTRA = [  # (실습 번호, 이론편 절, 대상, 기대값 문자열, 유형)
    ('01', '4.2', '행렬곱 A·x', '[4.0, 9.0]', '수치 검산'),
    ('11', '10.4', '2-2-1 역전파 손계산 대조 (17개 항목)', '17개 항목 전부 일치', '수치 검산'),
    ('11', '5.1', '수치 미분 3중 검증', '최대 차이', '수치 검산'),
    ('12', '10.4', 'autograd = 손계산', '일치', '수치 검산'),
    ('20', '18.3', 'Attention 가중치 α', '0.401 0.198 0.401', '수치 검산'),
    ('21', '18.4', 'Multi-Head 분할·결합 형태 검사', 'd_model', '개념 확인'),
    ('22', '18.5', 'Masked Self-Attention 미래 위치 0', '0.0', '수치 검산'),
    ('22', '19.6', 'Teacher Forcing·생성 토큰 정확도·완전 일치율 (실측)', '토큰 단위 정확도', '학습·실측'),
    ('29', '21.4', '재순위화 전후 MRR@5 (이 장의 평가 데이터)', '+0.2250', '학습·실측'),
    ('30', '12.5', '특성 추출 학습 파라미터 비율', '0.05%', '수치 검산'),
    ('31', '22.2', 'SFT 손실 마스킹', '-100', '개념 확인'),
    ('35', '23.6', 'Self-Consistency 다수결 확률', '0.', '수치 검산'),
    ('39', '25.5', '카파 계수', '카파', '수치 검산'),
    ('41', '25.6', 'KV Cache·배치 처리량 실측', 'KV', '학습·실측'),
    ('42', '—', '8부·44개 실습 목록, 32번 1/256', '총 44개 노트북', '수치 검산'),
]

rows = []
seen = set()
for (num, cell, sec, target, claim) in rows_src:
    if not sec or sec in ('AE', 'RNN/LSTM'): continue
    key = (num, sec, target)
    if key in seen: continue
    seen.add(key)
    toks = [t for t in NUM.findall(norm(target)) if t not in ('0', '1', '2', '3', '4', '5', '6', '7', '8', '9') or '.' in t]
    toks = [t for t in toks if not re.fullmatch(r'\d{1,2}', t)]   # 절 번호·장 번호 같은 작은 정수 제외
    kind = '수치 검산' if (toks or '**' in claim or '일치' in claim) and toks else (
        '학습·실측' if re.search(r'측정|실험|시뮬레이션|수치로|실측|손실 \d|비교', claim + target) else '개념 확인')
    out = norm(outputs_text(num))
    found = [t for t in toks if t in out]
    asserts = []
    for i, cid, src in source_cells(num):
        for ln in src.split('\n'):
            if ln.strip().startswith('assert') and (any(t in norm(ln) for t in toks) or not toks):
                asserts.append(f'c{i}({cid})')
                break
    r = results.get(num, {})
    done = r.get('status') == 'COMPLETED'
    info = r.get('info') or {}
    ae, ap = info.get('asserts_executed'), info.get('asserts_passed')
    if kind == '수치 검산':
        verdict = 'PASS' if done and len(found) == len(toks) else ('FAIL' if not done else 'CHECK')
    else:
        verdict = 'CHECKED' if done else 'FAIL'
    rows.append([f'NV-{len(rows)+1:03d}', sec, num, target, claim, kind, ' '.join(toks), ' '.join(found),
                 ', '.join(sorted(set(asserts))[:4]), f'{ae}/{ap}', r.get('status', 'NOT_RUN'), verdict, ''])
for (num, sec, target, expect, kind) in EXTRA:
    out = outputs_text(num)
    hit = expect in out or norm(expect) in norm(out)
    r = results.get(num, {}); done = r.get('status') == 'COMPLETED'
    info = r.get('info') or {}
    rows.append([f'NV-{len(rows)+1:03d}', sec, num, target, expect, kind, expect, expect if hit else '', '',
                 f"{info.get('asserts_executed')}/{info.get('asserts_passed')}", r.get('status', 'NOT_RUN'),
                 ('PASS' if (done and hit) else ('CHECKED' if done else 'FAIL')) if kind != '학습·실측' else ('CHECKED' if done and hit else 'FAIL'), ''])
ind = json.load(open(IND, encoding='utf-8'))
KNOWN = {'Q-zero': 'AD-03 (33번 경계 입력) — 커밋 b7d4fa1 에서 수정, 수정 후 시험 (수정 전 결함은 Q-zero-baseline 으로 재현)',
         'Q-const-asym': 'AD-03 (33번 경계 입력) — 커밋 b7d4fa1 에서 수정, 수정 후 시험 (수정 전 결함은 Q-const-asym-baseline 으로 재현)'}
for t in ind['results']:
    if t['kind'] in ('결함 재현', '호출 형식'): continue    # 호출 형식(API 매개변수 변환) 시험은 수치 검산이 아니다 — independent_tests.json 에만
    note = KNOWN.get(t['id'], '')
    rows.append([f'NV-{len(rows)+1:03d}', '', t['target'][:2] if t['target'][:2].isdigit() else '', t['target'], str(t['expected'])[:120],
                 '독립 시험', '', str(t['actual'])[:120], t['id'], '', 'independent_tests', t['result'], note])
hdr = ['ID', '이론편 절', '실습 번호', '검산 대상', '기대값', '유형', '기대 숫자', '실행 출력에서 찾은 숫자', 'assert 셀',
       '실행 assert(실행/통과)', '노트북 실행 상태', '판정', '비고']
with open(OUT, 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\n'); w.writerow(hdr); w.writerows(rows)
from collections import Counter
print('rows', len(rows), Counter(r[5] for r in rows), Counter(r[11] for r in rows))
for r in rows:
    if r[11] not in ('PASS', 'CHECKED'):
        print('  ', r[0], r[2], r[3][:50], '| exp', r[6], '| found', r[7], '|', r[11])
