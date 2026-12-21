"""nbformat 4.5 셀 ID 정규화 — ID 가 없는 셀에만 결정적 8자리 16진수 ID 를 넣는다.

- 기존 ID(05번 노트북)는 그대로 둔다.
- ID = sha1("<상대경로>#<셀 번호>") 앞 8자리 (충돌하면 접미사로 늘림) — 다시 실행해도 같은 값.
- 키 순서는 Jupyter 관례(알파벳순: cell_type, execution_count, id, metadata, outputs, source)대로 넣는다.
- 셀 내용·순서·메타데이터는 바꾸지 않는다. 서식은 원본과 같다(indent=1, ensure_ascii=False, 끝 줄바꿈 없음).
usage: python add_cell_ids.py REPO
"""
import hashlib, json, sys
from pathlib import Path

repo = Path(sys.argv[1])
paths = [repo / 'setup_check.ipynb'] + sorted(repo.glob('part*/[0-9][0-9]_*.ipynb'))
total_added = 0
for p in paths:
    rel = p.relative_to(repo).as_posix()
    nb = json.loads(p.read_text(encoding='utf-8'))
    used = {c['id'] for c in nb['cells'] if c.get('id')}
    added = 0
    new_cells = []
    for i, c in enumerate(nb['cells']):
        if not c.get('id'):
            h = hashlib.sha1(f'{rel}#{i}'.encode('utf-8')).hexdigest()
            cid, n = h[:8], 8
            while cid in used:
                n += 1; cid = h[:n]
            used.add(cid); added += 1
            c = {k: c[k] for k in sorted(list(c.keys()) + ['id']) if k != 'id'} | {}
            ordered = {}
            for k in sorted(list(c.keys()) + ['id']):
                ordered[k] = cid if k == 'id' else c[k]
            c = ordered
        new_cells.append(c)
    nb['cells'] = new_cells
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')
    total_added += added
    print(f'{rel}: +{added} ids')
print('total ids added:', total_added)
