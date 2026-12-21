"""정적 전수검사: JSON · nbformat 스키마 · 셀 ID · 코드 셀 구문 · 매직/셸 줄 · 문법 위치의 유니코드 기호.

usage: python static_validate.py REPO OUT.json
- 매직(%)·셸(!) 줄은 구문 검사에서 빈 줄로 바꾸고 따로 집계한다.
- 유니코드 검사: 토큰 단위로 보아 문자열·주석 밖(=문법 위치)에 …(U+2026)·둥근 따옴표·U+2212 가 있으면 오류.
  문자열·주석 안의 의도된 기호는 집계만 한다.
"""
import io, json, sys, tokenize, warnings
from pathlib import Path
import nbformat

REPO = Path(sys.argv[1]); OUT = Path(sys.argv[2])
SUSPECT = {'…': 'ELLIPSIS(…)', '“': 'LEFT DQUOTE(“)', '”': 'RIGHT DQUOTE(”)', '‘': "LEFT SQUOTE(‘)",
           '’': "RIGHT SQUOTE(’)", '−': 'MINUS(−)', ' ': 'NBSP', '​': 'ZWSP', '­': 'SOFT HYPHEN'}


def nb_paths():
    ps = [REPO / 'setup_check.ipynb']
    for part in sorted(REPO.glob('part*')):
        ps += sorted(part.glob('[0-9][0-9]_*.ipynb'))
    return ps


def code_check(src):
    lines = src.split('\n')
    magics = [l.strip() for l in lines if l.lstrip().startswith(('%', '!'))]
    py = '\n'.join('' if l.lstrip().startswith(('%', '!')) else l for l in lines)
    res = {'syntax_ok': True, 'syntax_error': None, 'magics': magics, 'grammar_unicode': [], 'string_unicode': {}}
    try:
        compile(py, '<cell>', 'exec')
    except SyntaxError as e:
        res['syntax_ok'] = False
        res['syntax_error'] = f'{e.msg} (line {e.lineno})'
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(py).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        toks = []
    for t in toks:
        for ch, name in SUSPECT.items():
            if ch in t.string:
                if t.type in (tokenize.STRING, tokenize.COMMENT, tokenize.FSTRING_MIDDLE if hasattr(tokenize, 'FSTRING_MIDDLE') else -1):
                    res['string_unicode'][name] = res['string_unicode'].get(name, 0) + t.string.count(ch)
                else:
                    res['grammar_unicode'].append({'char': name, 'token': t.string[:40], 'line': t.start[0]})
    return res


def main():
    report = {'repo': str(REPO), 'notebooks': [], 'totals': {}}
    tot = dict(notebooks=0, practice_notebooks=0, cells=0, code_cells=0, code_cells_nonempty=0, markdown_cells=0,
               practice_code_cells=0, practice_code_cells_nonempty=0, setup_code_cells=0,
               missing_ids=0, duplicate_ids=0, syntax_errors=0, grammar_unicode=0, magic_lines=0,
               nbformat_errors=0, json_errors=0, stored_outputs=0)
    for p in nb_paths():
        rel = p.relative_to(REPO).as_posix()
        entry = {'notebook': rel, 'json_ok': True, 'nbformat_ok': True, 'nbformat_error': None}
        raw = p.read_text(encoding='utf-8')
        try:
            d = json.loads(raw)
        except Exception as e:
            entry['json_ok'] = False; tot['json_errors'] += 1; report['notebooks'].append(entry); continue
        with warnings.catch_warnings(record=True) as wl:
            warnings.simplefilter('always')
            try:
                nb = nbformat.reads(raw, as_version=4)
                nbformat.validate(nb)
            except Exception as e:
                entry['nbformat_ok'] = False; entry['nbformat_error'] = str(e)[:300]; tot['nbformat_errors'] += 1
        entry['nbformat_warnings'] = sorted({type(w.message).__name__ for w in wl})
        ids = [c.get('id') for c in d['cells']]
        entry['cells'] = len(d['cells'])
        entry['missing_ids'] = sum(1 for i in ids if not i)
        entry['duplicate_ids'] = len([i for i in ids if i]) - len({i for i in ids if i})
        entry['nbformat_version'] = f"{d.get('nbformat')}.{d.get('nbformat_minor')}"
        entry['kernelspec'] = d.get('metadata', {}).get('kernelspec', {}).get('name')
        code = [c for c in d['cells'] if c['cell_type'] == 'code']
        entry['code_cells'] = len(code)
        entry['code_cells_nonempty'] = sum(1 for c in code if ''.join(c['source']).strip())
        entry['markdown_cells'] = sum(1 for c in d['cells'] if c['cell_type'] == 'markdown')
        entry['stored_outputs'] = sum(1 for c in code if c.get('outputs'))
        issues = []
        entry['string_unicode'] = {}
        for i, c in enumerate(d['cells']):
            if c['cell_type'] != 'code':
                continue
            r = code_check(''.join(c['source']))
            if not r['syntax_ok']:
                issues.append({'cell': i, 'type': 'SyntaxError', 'detail': r['syntax_error']})
            for g in r['grammar_unicode']:
                issues.append({'cell': i, 'type': 'GrammarUnicode', 'detail': g})
            if r['magics']:
                entry.setdefault('magic_lines', []).extend([{'cell': i, 'line': m[:80]} for m in r['magics']])
            for k, v in r['string_unicode'].items():
                entry['string_unicode'][k] = entry['string_unicode'].get(k, 0) + v
        entry['issues'] = issues
        report['notebooks'].append(entry)
        practice = rel != 'setup_check.ipynb'
        tot['notebooks'] += 1; tot['practice_notebooks'] += int(practice)
        tot['cells'] += entry['cells']; tot['code_cells'] += entry['code_cells']
        tot['code_cells_nonempty'] += entry['code_cells_nonempty']; tot['markdown_cells'] += entry['markdown_cells']
        if practice:
            tot['practice_code_cells'] += entry['code_cells']; tot['practice_code_cells_nonempty'] += entry['code_cells_nonempty']
        else:
            tot['setup_code_cells'] += entry['code_cells']
        tot['missing_ids'] += entry['missing_ids']; tot['duplicate_ids'] += entry['duplicate_ids']
        tot['syntax_errors'] += sum(1 for x in issues if x['type'] == 'SyntaxError')
        tot['grammar_unicode'] += sum(1 for x in issues if x['type'] == 'GrammarUnicode')
        tot['magic_lines'] += len(entry.get('magic_lines', [])); tot['stored_outputs'] += entry['stored_outputs']
    report['totals'] = tot
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(tot, ensure_ascii=False, indent=1))
    for e in report['notebooks']:
        if e.get('issues') or not e.get('nbformat_ok', True):
            print(e['notebook'], e.get('issues'), e.get('nbformat_error'))


if __name__ == '__main__':
    main()
