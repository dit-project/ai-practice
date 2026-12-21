"""01·42번 노트북이 만들어 쓰는 utils 파일 내용과 저장소 utils/*.py 가 같은지 확인 (필요하면 --write 로 동기화).
노트북 셀의 문자열 상수(gpu_code, seed_code, init_code, verify_code, common 등)를 AST 로 꺼내 비교한다."""
import ast, json, sys
from pathlib import Path
repo = Path(sys.argv[1]); write = '--write' in sys.argv
def strings_from(nb_rel):
    nb = json.loads((repo / nb_rel).read_text(encoding='utf-8'))
    found = {}
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] != 'code': continue
        src = ''.join(c['source'])
        try: tree = ast.parse(src)
        except SyntaxError: continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                for t in node.targets:
                    if isinstance(t, ast.Name) and t.id.endswith('_code'):
                        found[t.id] = (i, node.value.value)
            # (utils_dir / "x.py").write_text(var, ...)
            if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'write_text' and node.args:
                tgt = node.func.value
                fname = None
                if isinstance(tgt, ast.BinOp) and isinstance(tgt.right, ast.Constant):
                    fname = tgt.right.value
                arg = node.args[0]
                if fname and isinstance(arg, ast.Name):
                    found.setdefault('__map__', {})[fname] = arg.id
    return found
ok = True
for nb_rel in ['part1/01_setup_environment.ipynb', 'part8/42_review.ipynb']:
    f = strings_from(nb_rel)
    mapping = f.get('__map__', {})
    print(nb_rel, 'writes:', mapping)
    for fname, var in mapping.items():
        if var not in f: print('  ? no constant for', var); continue
        content = f[var][1]
        target = repo / 'utils' / fname
        cur = target.read_text(encoding='utf-8').replace('\r\n', '\n') if target.exists() else None
        same = (cur == content)
        print(f'  utils/{fname:12s} <- {var:12s} (cell {f[var][0]}) same={same}')
        if not same:
            ok = False
            if write:
                target.write_text(content, encoding='utf-8', newline='')
                print('    -> synced')
print('ALL SAME' if ok else 'DIFFERENCES FOUND')
