"""09번·40번 집중 시험용 실행기 — 실제 Jupyter 커널(ipykernel)을 띄워 노트북을 실행하고 커널 종료까지 본다.

run_notebooks.py 와 다른 점
  - 커널 프로세스의 stdout/stderr 를 파일로 받아 **커널이 끝난 뒤** 남긴 메시지까지 기록한다
    (joblib/loky resource_tracker 의 KeyError 는 커널이 끝날 때 자식 프로세스가 stderr 로 낸다).
  - 시나리오(JSON)에 따라 셀 사이에 시험 코드를 끼워 넣거나, 같은 커널에서 셀을 다시 실행할 수 있다.
  - 노트북 파일 자체는 고치지 않는다. 끼워 넣는 코드는 실행 기록에 그대로 남긴다.

usage:
  python focus_kernel_run.py --nb PATH --kernel NAME --out OUT.json [--scenario SCEN.json] [--tag TEXT]

시나리오 형식 (없으면 모든 코드 셀을 한 번씩 실행):
  {"steps": [
     {"run": "all"}                         노트북의 코드 셀을 처음부터 끝까지
     {"run": "through", "cell_id": "…"}     처음부터 그 셀까지(포함)
     {"run": "cell", "cell_id": "…", "expect_error": false, "repeat": 1, "replace": ["옛 글", "새 글"]}
     {"code": "…", "name": "probe-x"}        시험 코드 (출력의 __PROBE__{json} 줄을 결과로 수집)
  ]}
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import nbformat
from jupyter_client.manager import KernelManager

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
SIGNATURES = {
    "resource_tracker": re.compile(r"resource_tracker"),
    "KeyError": re.compile(r"KeyError"),
    "WinError 10022": re.compile(r"WinError 10022|\b10022\b"),
    "Traceback": re.compile(r"Traceback \(most recent call last\)"),
    "Task exception": re.compile(r"Task exception was never retrieved|Exception in callback|Exception in thread"),
    "ResourceWarning": re.compile(r"ResourceWarning"),
}
ASSERT_SETUP = r'''
_vr_assert_counter = [0, 0]
def _vr_install():
    import ast
    class _VRAssertCounter(ast.NodeTransformer):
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
ASSERT_READ = 'import json as _j; print("__PROBE__" + _j.dumps({"asserts_executed": _vr_assert_counter[0], "asserts_passed": _vr_assert_counter[1]}))'


def strip(s):
    return ANSI.sub("", s or "")


def execute(kc, code, timeout=1800):
    """코드를 실행하고 (status, stdout, stderr, error, n_figures) 를 돌려준다."""
    msg_id = kc.execute(code, store_history=True, allow_stdin=False)
    out, err, error, figs = [], [], None, 0
    deadline = time.time() + timeout
    while True:
        try:
            msg = kc.get_iopub_msg(timeout=max(1, deadline - time.time()))
        except Exception:
            return "TIMEOUT", "".join(out), "".join(err), {"ename": "Timeout", "evalue": f"{timeout}s"}, figs
        if msg["parent_header"].get("msg_id") != msg_id:
            continue
        t, c = msg["msg_type"], msg["content"]
        if t == "stream":
            (out if c["name"] == "stdout" else err).append(c["text"])
        elif t in ("display_data", "execute_result"):
            if "image/png" in c.get("data", {}):
                figs += 1
            elif "text/plain" in c.get("data", {}) and t == "execute_result":
                out.append(c["data"]["text/plain"] + "\n")
        elif t == "error":
            error = {"ename": c["ename"], "evalue": strip(c["evalue"])[:2000],
                     "traceback": strip("\n".join(c["traceback"]))[-5000:]}
        elif t == "status" and c["execution_state"] == "idle":
            break
    reply = kc.get_shell_msg(timeout=60)
    while reply["parent_header"].get("msg_id") != msg_id:
        reply = kc.get_shell_msg(timeout=60)
    return ("ERROR" if error or reply["content"]["status"] != "ok" else "OK",
            "".join(out), "".join(err), error, figs)


def probes_in(text):
    res = []
    for line in text.splitlines():
        if line.startswith("__PROBE__"):
            res.append(json.loads(line[len("__PROBE__"):]))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nb", required=True)
    ap.add_argument("--kernel", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scenario", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--save-streams", action="store_true", help="셀의 stdout 전체를 결과에 남긴다")
    a = ap.parse_args()
    nb_path = Path(a.nb).resolve()
    out_path = Path(a.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    nb = nbformat.read(str(nb_path), as_version=4)
    code_cells = [(i, c) for i, c in enumerate(nb.cells) if c.cell_type == "code" and c.source.strip()]
    by_id = {c.get("id"): (i, c) for i, c in code_cells}
    scenario = json.loads(Path(a.scenario).read_text(encoding="utf-8")) if a.scenario else {"steps": [{"run": "all"}]}

    klog_path = out_path.with_suffix(".kernel.log")
    klog = open(klog_path, "wb")
    km = KernelManager(kernel_name=a.kernel)
    res = {"tag": a.tag, "notebook": nb_path.name, "notebook_sha256": hashlib.sha256(nb_path.read_bytes()).hexdigest(),
           "kernel": a.kernel, "code_cells_total": len(code_cells), "steps": [],
           "start": dt.datetime.now().astimezone().isoformat(timespec="seconds")}
    km.start_kernel(cwd=str(nb_path.parent), stdout=klog, stderr=klog)
    kc = km.client()
    kc.start_channels()
    kc.wait_for_ready(timeout=180)
    status, o, e, err, _ = execute(kc, ASSERT_SETUP)
    assert status == "OK", err
    status, o, e, err, _ = execute(kc, "import sys, platform; print('__PROBE__' + __import__('json').dumps({'python': sys.version.split()[0], 'platform': platform.platform(), 'executable': sys.executable}))")
    res["env"] = probes_in(o)[0]
    cells_done, figures = set(), 0

    def run_cell(i, c, expect_error=False, note="", replace=None):
        nonlocal figures
        t0 = time.time()
        source = c.source
        if replace:                      # 시험용으로 셀 글의 한 곳을 바꿔 실행한다 (노트북 파일은 그대로)
            assert source.count(replace[0]) == 1, replace[0]
            source = source.replace(replace[0], replace[1])
        st, o, e, err, figs = execute(kc, source)
        figures += figs
        rec = {"kind": "cell", "cell_index": i, "cell_id": c.get("id"), "status": st, "expect_error": expect_error,
               "seconds": round(time.time() - t0, 2), "error": err, "figures": figs, "note": note,
               "stderr": strip(e)[-3000:], "stdout_tail": strip(o)[-1500:]}
        if replace:
            rec["source_replaced"] = replace
        if a.save_streams:
            rec["stdout"] = strip(o)
        res["steps"].append(rec)
        if st == "OK":
            cells_done.add(i)
        return st

    stop = False
    for step in scenario["steps"]:
        if stop:
            break
        if step.get("run") in ("all", "through"):
            for i, c in code_cells:
                if run_cell(i, c) != "OK":
                    stop = True
                    break
                if step["run"] == "through" and c.get("id") == step["cell_id"]:
                    break
        elif step.get("run") == "cell":
            i, c = by_id[step["cell_id"]]
            for k in range(step.get("repeat", 1)):
                st = run_cell(i, c, expect_error=step.get("expect_error", False), note=step.get("note", ""),
                              replace=step.get("replace"))
                if (st != "OK") != step.get("expect_error", False):
                    res["steps"][-1]["unexpected"] = True
        elif "code" in step:
            t0 = time.time()
            st, o, e, err, _ = execute(kc, step["code"])
            res["steps"].append({"kind": "probe", "name": step.get("name", ""), "status": st, "error": err,
                                 "seconds": round(time.time() - t0, 2), "probes": probes_in(o),
                                 "stderr": strip(e)[-3000:], "code": step["code"]})
    st, o, e, err, _ = execute(kc, ASSERT_READ)
    res["asserts"] = probes_in(o)[0] if st == "OK" else None
    res["code_cells_ok_distinct"] = len(cells_done)
    res["figures"] = figures

    # ── 커널 종료: Jupyter 가 하는 것과 같은 순서(shutdown_request → 기다림) ──
    pid = km.provisioner.pid if getattr(km, "provisioner", None) else None
    t0 = time.time()
    kc.stop_channels()
    km.shutdown_kernel(now=False)
    res["shutdown_seconds"] = round(time.time() - t0, 2)
    res["kernel_pid"] = pid
    time.sleep(4)          # 커널이 끝난 뒤 자식 프로세스(resource_tracker 등)가 남기는 메시지를 기다린다
    klog.close()
    ktext = strip(klog_path.read_bytes().decode("utf-8", "replace"))
    res["kernel_log_bytes"] = len(ktext)
    res["kernel_log_signatures"] = {k: len(p.findall(ktext)) for k, p in SIGNATURES.items()}
    allout = "\n".join((s.get("stderr") or "") + "\n" + ((s.get("error") or {}).get("traceback") or "")
                       + "\n" + (s.get("stdout") or s.get("stdout_tail") or "") for s in res["steps"])
    res["cell_output_signatures"] = {k: len(p.findall(allout)) for k, p in SIGNATURES.items()}
    res["end"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    out_path.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    cells = [s for s in res["steps"] if s["kind"] == "cell"]
    print(f"{a.tag or nb_path.name}: cells ok {sum(s['status'] == 'OK' for s in cells)}/{len(cells)} "
          f"(distinct {len(cells_done)}/{len(code_cells)}), asserts {res['asserts']}, figures {figures}, "
          f"kernel log {res['kernel_log_signatures']}, cell out {res['cell_output_signatures']}")


if __name__ == "__main__":
    main()
