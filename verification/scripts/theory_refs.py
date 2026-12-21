"""노트북·README 의 이론편 참조(「이론편 N.M절」, 머리말의 「이론편 대응: …」)를 모아
theory/README.md 차례에 실제로 있는 장·절인지 확인한다.
usage: python theory_refs.py REPO OUT.tsv
"""
import csv, json, re, sys
from pathlib import Path

REPO = Path(sys.argv[1]); OUT = Path(sys.argv[2])
toc = (REPO / 'theory/README.md').read_text(encoding='utf-8')
SECTIONS = {f'{a}.{b}': t for a, b, t in re.findall(r'^- (\d+)\.(\d+) (.+)$', toc, re.M)}
CHAPTERS = {a: t for a, t in re.findall(r'^### 제(\d+)장\. (.+)$', toc, re.M)}

rows = []
def scan(rel, cell, cid, kind, text):
    # 머리말: "이론편 대응: 8.5절(…), 9.3절(…)" / 본문: "이론편 11.1절", "이론편 22장"
    for line in text.split('\n'):
        contexts = []
        if '이론편 대응' in line:
            contexts.append(('머리말', line.split('이론편 대응', 1)[1]))
        for m in re.finditer(r'이론편\s*(\d{1,2}(?:\.\d)?(?:~\d{1,2}(?:\.\d)?)?)(절|장)', line):
            contexts.append(('본문', m.group(0)))
        for ctx, seg in contexts:
            for m in re.finditer(r'(\d{1,2})\.(\d)(?:~(\d{1,2})\.(\d))?절|(\d{1,2})(?:~(\d{1,2}))?장', seg):
                if m.group(1):
                    refs = [f'{m.group(1)}.{m.group(2)}'] + ([f'{m.group(3)}.{m.group(4)}'] if m.group(3) else [])
                    for r in refs:
                        ok = r in SECTIONS
                        rows.append([rel, cell, cid, kind, ctx, r + '절', SECTIONS.get(r, ''), 'OK' if ok else 'NOT_IN_TOC', line.strip()[:160]])
                elif m.group(5):
                    for ch in [m.group(5)] + ([m.group(6)] if m.group(6) else []):
                        ok = ch in CHAPTERS
                        rows.append([rel, cell, cid, kind, ctx, ch + '장', CHAPTERS.get(ch, ''), 'OK' if ok else 'NOT_IN_TOC', line.strip()[:160]])

for p in [REPO / 'setup_check.ipynb'] + sorted(REPO.glob('part*/*.ipynb')):
    rel = p.relative_to(REPO).as_posix()
    nb = json.loads(p.read_text(encoding='utf-8'))
    for i, c in enumerate(nb['cells']):
        scan(rel, i, c.get('id', ''), c['cell_type'], ''.join(c['source']))
scan('README.md', '', '', 'text', (REPO / 'README.md').read_text(encoding='utf-8'))
with open(OUT, 'w', encoding='utf-8', newline='') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\n')
    w.writerow(['파일', '셀', '셀 ID', '셀 종류', '위치', '이론편 참조', '차례의 제목', '판정', '문맥(저장소 문장)'])
    w.writerows(rows)
bad = [r for r in rows if r[7] != 'OK']
print('references', len(rows), 'distinct', len({r[5] for r in rows}), 'NOT_IN_TOC', len(bad))
for r in bad[:20]: print('  ', r)
