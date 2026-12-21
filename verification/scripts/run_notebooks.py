"""노트북 실제 실행기 (nbclient) — 출판 릴리스 검증용.

- 노트북마다 새 Jupyter 커널을 띄워 첫 코드 셀부터 마지막 코드 셀까지 순서대로 실행한다.
- 작업 디렉터리는 노트북이 있는 폴더(Jupyter 기본 동작과 같음).
- 첫 오류에서 멈춘다("Run All"과 같은 동작). 오류 셀 위치·traceback을 기록한다.
- 계측 셀(숨김) 2개만 추가로 실행한다:
    시작 전: 실행된 assert 문 개수를 세는 AST 변환기 등록(원래 assert 는 그대로 남는다).
    종료 후: 실행 환경·assert 실행 수·GPU/RAM 최대 사용량 수집.
  계측 셀은 실행 결과 노트북에 저장하지 않는다.
- 저장된 출력(outputs)은 사용하지 않는다(실행 전에 모두 비운다).

사용 예:
  python run_notebooks.py --repo RUN_REPO_DIR --out OUT_DIR --mode gpu --label baseline-gpu-seq \
         --source-sha 0f70d85... [--only 01,02] [--independent-from EXPORT_SRC]
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys
import time
import traceback
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError, CellTimeoutError, DeadKernelError

KERNEL_NAME = os.environ.get("VR_KERNEL", "python3")  # 검증 때는 VR_KERNEL 로 지정
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

SETUP_CODE = r'''
_vr_assert_counter = [0, 0]   # [실행된 assert 수, 통과한 assert 수]
def _vr_install():
    import ast
    class _VRAssertCounter(ast.NodeTransformer):
        """assert 문 바로 앞에 실행 횟수 증가 문장을 넣는다 (원래 assert 는 그대로 둔다)."""
        def visit_Assert(self, node):
            self.generic_visit(node)
            inc = ast.parse("_vr_assert_counter[0] += 1").body[0]
            ok = ast.parse("_vr_assert_counter[1] += 1").body[0]
            for n in (inc, ok):
                ast.copy_location(n, node)
                ast.fix_missing_locations(n)
            return [inc, node, ok]
    get_ipython().ast_transformers.append(_VRAssertCounter())
_vr_install()
del _vr_install
'''

FINAL_CODE = r'''
import json as _vr_json, sys as _vr_sys, platform as _vr_platform, locale as _vr_locale, os as _vr_os
_vr_info = {"python": _vr_sys.version.split()[0], "executable": _vr_sys.executable,
            "platform": _vr_platform.platform(), "preferred_encoding": _vr_locale.getpreferredencoding(False),
            "asserts_executed": globals().get("_vr_assert_counter", [None, None])[0],
            "asserts_passed": globals().get("_vr_assert_counter", [None, None])[1],
            "cwd": _vr_os.getcwd(), "CUDA_VISIBLE_DEVICES": _vr_os.environ.get("CUDA_VISIBLE_DEVICES")}
try:
    import psutil as _vr_psutil
    _mi = _vr_psutil.Process().memory_info()
    _vr_info["peak_rss_gb"] = round(getattr(_mi, "peak_wset", _mi.rss) / 1024**3, 3)
except Exception as _e:
    _vr_info["peak_rss_gb"] = None
if "torch" in _vr_sys.modules:
    _t = _vr_sys.modules["torch"]
    _vr_info["torch"] = _t.__version__
    _vr_info["cuda_available"] = bool(_t.cuda.is_available())
    if _t.cuda.is_available():
        _vr_info["gpu"] = _t.cuda.get_device_name(0)
        _vr_info["gpu_peak_alloc_gb"] = round(_t.cuda.max_memory_allocated() / 1024**3, 3)
        _vr_info["gpu_peak_reserved_gb"] = round(_t.cuda.max_memory_reserved() / 1024**3, 3)
else:
    _vr_info["torch"] = None
for _m in ["numpy", "transformers", "sentence_transformers", "tokenizers", "peft", "gymnasium", "sklearn",
           "chromadb", "fastapi", "pydantic", "openai", "bitsandbytes", "torchvision", "matplotlib", "pandas"]:
    if _m in _vr_sys.modules:
        _vr_info.setdefault("modules", {})[_m] = getattr(_vr_sys.modules[_m], "__version__", "?")
print("__VR_INFO__" + _vr_json.dumps(_vr_info, ensure_ascii=False))
'''


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def strip_ansi(s):
    return ANSI.sub("", s or "")


def notebook_list(repo: Path):
    nbs = [repo / "setup_check.ipynb"]
    for part in sorted(repo.glob("part*")):
        nbs += sorted(part.glob("[0-9][0-9]_*.ipynb"))
    return nbs


def nb_number(path: Path):
    return "00" if path.name == "setup_check.ipynb" else path.name[:2]


def count_static_asserts(src):
    import ast
    lines = []
    for ln in src.split("\n"):
        s = ln.lstrip()
        lines.append("" if s.startswith(("!", "%")) else ln)
    try:
        tree = ast.parse("\n".join(lines))
    except SyntaxError:
        return None
    return sum(isinstance(n, ast.Assert) for n in ast.walk(tree))


def run_synthetic(client, nb, cell):
    """계측 셀을 노트북 끝에 임시로 붙여 실행하고 떼어 낸다 (nbclient 의 nb.cells[cell_index] 되쓰기 대비)."""
    nb.cells.append(cell)
    idx = len(nb.cells) - 1
    try:
        client.execute_cell(cell, idx, store_history=False)
    finally:
        assert nb.cells[idx] is cell or nb.cells[idx].source == cell.source
        nb.cells.pop(idx)


def run_one(nb_path: Path, out_dir: Path, args, run_meta):
    rel = nb_path.relative_to(Path(args.repo)).as_posix()
    nb = nbformat.read(str(nb_path), as_version=4)
    src_sha = sha256_file(nb_path)
    code_idx = [i for i, c in enumerate(nb.cells) if c.cell_type == "code" and c.source.strip()]
    static_asserts = sum((count_static_asserts(nb.cells[i].source) or 0) for i in code_idx)
    for c in nb.cells:  # 저장된 출력은 쓰지 않는다
        if c.cell_type == "code":
            c.outputs = []
            c.execution_count = None
    client = NotebookClient(nb, timeout=args.cell_timeout, kernel_name=KERNEL_NAME,
                            allow_errors=False, record_timing=True, startup_timeout=180,
                            resources={"metadata": {"path": str(nb_path.parent)}})
    res = {"notebook": rel, "number": nb_number(nb_path), "label": args.label, "mode": args.mode,
           "source_commit": args.source_sha, "notebook_sha256": src_sha,
           "code_cells_total": len(code_idx), "code_cells_executed": 0, "code_cells_completed": 0,
           "static_assert_count": static_asserts, "status": None, "failed_cell_index": None,
           "failed_cell_id": None, "failed_code_cell_ordinal": None, "error": None,
           "cell_seconds": {}, "figures": 0, "stderr_chunks": 0, "warnings_sample": [], "info": None}
    t0 = time.time()
    res["start"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    status = "COMPLETED"
    try:
        with client.setup_kernel(cwd=str(nb_path.parent)):
            # 주의: nbclient 는 실행한 셀을 nb.cells[cell_index] 에 되써 넣는다.
            #       계측 셀은 노트북 끝에 잠시 붙여 실행하고 바로 떼어 낸다 (원래 셀을 덮어쓰지 않도록).
            setup_cell = nbformat.v4.new_code_cell(SETUP_CODE)
            run_synthetic(client, nb, setup_cell)
            for ordinal, i in enumerate(code_idx, start=1):
                cell = nb.cells[i]
                c_t0 = time.time()
                res["code_cells_executed"] += 1
                try:
                    client.execute_cell(cell, i)
                    res["code_cells_completed"] += 1
                except CellExecutionError as e:
                    status = "ERROR"
                    res["failed_cell_index"], res["failed_code_cell_ordinal"] = i, ordinal
                    res["failed_cell_id"] = cell.get("id")
                    ename = evalue = tb = None
                    for o in cell.get("outputs", []):
                        if o.get("output_type") == "error":
                            ename, evalue = o.get("ename"), o.get("evalue")
                            tb = strip_ansi("\n".join(o.get("traceback", [])))
                    res["error"] = {"ename": ename, "evalue": strip_ansi(evalue)[:2000] if evalue else None,
                                    "traceback": (tb or strip_ansi(str(e)))[-6000:]}
                    break
                except CellTimeoutError as e:
                    status = "TIMEOUT"
                    res["failed_cell_index"], res["failed_code_cell_ordinal"] = i, ordinal
                    res["failed_cell_id"] = cell.get("id")
                    res["error"] = {"ename": "CellTimeoutError", "evalue": str(e)[:2000], "traceback": None}
                    break
                finally:
                    res["cell_seconds"][str(i)] = round(time.time() - c_t0, 2)
            if status != "TIMEOUT":
                final_cell = nbformat.v4.new_code_cell(FINAL_CODE)
                try:
                    run_synthetic(client, nb, final_cell)
                    for o in final_cell.get("outputs", []):
                        txt = o.get("text", "")
                        if "__VR_INFO__" in txt:
                            res["info"] = json.loads(txt.split("__VR_INFO__", 1)[1].strip().split("\n")[0])
                except Exception as e:  # 계측 실패는 판정에 영향 없음
                    res["info_error"] = repr(e)[:500]
    except DeadKernelError as e:
        status = "DEAD_KERNEL"
        res["error"] = {"ename": "DeadKernelError", "evalue": str(e)[:2000], "traceback": None}
    except Exception as e:
        status = "RUNNER_ERROR"
        res["error"] = {"ename": type(e).__name__, "evalue": str(e)[:2000],
                        "traceback": traceback.format_exc()[-6000:]}
    res["status"] = status
    res["end"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    res["seconds"] = round(time.time() - t0, 1)
    # 출력 집계
    for c in nb.cells:
        if c.cell_type != "code":
            continue
        for o in c.get("outputs", []):
            if o.get("output_type") in ("display_data", "execute_result") and "image/png" in o.get("data", {}):
                res["figures"] += 1
            if o.get("output_type") == "stream" and o.get("name") == "stderr":
                res["stderr_chunks"] += 1
                t = o.get("text", "")
                if "Warning" in t and len(res["warnings_sample"]) < 8:
                    res["warnings_sample"].append(strip_ansi(t)[:300])
    out_nb = out_dir / "executed" / rel
    out_nb.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(nb, str(out_nb))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="실행할 저장소 사본 (이 폴더 안에서 실행)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["gpu", "cpu"], required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--source-sha", required=True)
    ap.add_argument("--only", default="", help="쉼표로 구분한 번호 (00=setup_check)")
    ap.add_argument("--cell-timeout", type=int, default=7200)
    ap.add_argument("--reverse", action="store_true", help="역순 실행 (동시 실행 시 40번 고정 포트 충돌 회피용)")
    ap.add_argument("--independent-src", default="",
                    help="지정하면 노트북마다 이 원본에서 새 사본을 만들어 독립 실행 (clean-state)")
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    repo = Path(args.repo)
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    results_path = out_dir / "results.jsonl"
    run_meta = {"label": args.label, "mode": args.mode, "source_commit": args.source_sha,
                "repo": str(repo), "start": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                "kernel": KERNEL_NAME, "cell_timeout": args.cell_timeout,
                "env": {k: os.environ.get(k) for k in ["CUDA_VISIBLE_DEVICES", "HF_HOME", "TORCH_HOME",
                                                        "VIRTUAL_ENV", "PYTHONUTF8", "PYTHONHASHSEED"]},
                "independent": bool(args.independent_src), "reverse": args.reverse}
    (out_dir / "run_meta.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2), encoding="utf-8")
    src_for_list = Path(args.independent_src) if args.independent_src else repo
    nbs = [p for p in notebook_list(src_for_list) if not only or nb_number(p) in only]
    if args.reverse:
        nbs = nbs[::-1]
    for p in nbs:
        if args.independent_src:
            fresh = repo / f"{nb_number(p)}"
            if fresh.exists():
                shutil.rmtree(fresh)
            shutil.copytree(src_for_list, fresh)
            target = fresh / p.relative_to(src_for_list)
            base_repo = fresh
        else:
            target, base_repo = p, repo
        a2 = argparse.Namespace(**vars(args))
        a2.repo = str(base_repo)
        print(f"[{dt.datetime.now():%H:%M:%S}] START {target.relative_to(base_repo)}", flush=True)
        r = run_one(target, out_dir, a2, run_meta)
        print(f"[{dt.datetime.now():%H:%M:%S}] {r['status']:12s} {r['notebook']} "
              f"{r['code_cells_completed']}/{r['code_cells_total']} {r['seconds']}s"
              + (f" | {r['error']['ename']}: {(r['error']['evalue'] or '')[:160]}" if r['error'] else ""),
              flush=True)
        with open(results_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    run_meta["end"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    (out_dir / "run_meta.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
