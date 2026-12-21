"""09번·40번 집중 시험 결과를 한 파일로 요약한다. usage: python summarize_focus.py FIX_DIR OUT.json"""
import json
import sys
from pathlib import Path

D = Path(sys.argv[1])
KERNELS = {"ai-release-py313": "Python 3.13 · 고정 버전 환경", "ai-release-py314": "Python 3.14 · 고정 버전 환경",
           "ai-release-reader": "setup.sh GPU 경로 환경(설치 당시 최신 패키지)",
           "ai-release-reader-cpu": "setup.sh CPU 경로 환경(설치 당시 최신 패키지)",
           "ai-fix-latest": "Python 3.13 · 2026-12-21 최신 패키지(09·40번에 필요한 것만 새로 설치)",
           "ai-fix-0521": "Python 3.13 · uvicorn 0.52.1 + httpx 0.28.1 (그 밖은 2026-12-21 최신)"}
SERVER_CELL = "a946db4e"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8")) if Path(p).exists() else None


def imp(d):
    for s in d["steps"]:
        if s["kind"] == "probe" and s.get("name") == "importances":
            return s["probes"][0]


def cells(d):
    c = [s for s in d["steps"] if s["kind"] == "cell"]
    return sum(s["status"] == "OK" for s in c), len(c)


out = {"nb09": {"runs": [], "comparisons": []}, "nb40": {"full_runs": [], "scenarios": [], "before_runs": []}}

# ── 09 ──
for side in ("before", "after"):
    for f in sorted((D / side / "out").glob("nb09_*.json")):
        d = load(f)
        ok, n = cells(d)
        p = imp(d)
        out["nb09"]["runs"].append({
            "side": side, "file": f.name, "kernel": d["kernel"], "python": d["env"]["python"],
            "code_cells_ok": ok, "code_cells": n, "asserts": d["asserts"], "figures": d["figures"],
            "kernel_exit_resource_tracker": d["kernel_log_signatures"]["resource_tracker"],
            "kernel_exit_KeyError": d["kernel_log_signatures"]["KeyError"],
            "kernel_exit_Traceback": d["kernel_log_signatures"]["Traceback"],
            "raw_values": len(p["raw_hex"]), "summary_values": len(p["mean_hex"]) + len(p["std_hex"]) + len(p["gini_hex"]),
            "rf_n_jobs": p["rf_n_jobs"]})
for k in KERNELS:
    befores = [f for f in sorted((D / "before" / "out").glob("nb09_*.json")) if load(f)["kernel"] == k]
    afters = [f for f in sorted((D / "after" / "out").glob("nb09_*.json")) if load(f)["kernel"] == k]
    if not befores or not afters:
        continue
    ref = imp(load(befores[0]))
    cmp_ = {"kernel": k, "environment": KERNELS[k], "before_runs": len(befores), "after_runs": len(afters),
            "raw_120_identical": True, "summary_36_identical": True, "order_identical": True, "max_abs_diff": 0.0}
    for f in befores[1:] + afters:
        p = imp(load(f))
        cmp_["raw_120_identical"] &= p["raw_hex"] == ref["raw_hex"]
        cmp_["summary_36_identical"] &= (p["mean_hex"], p["std_hex"], p["gini_hex"]) == (ref["mean_hex"], ref["std_hex"], ref["gini_hex"])
        cmp_["order_identical"] &= (p["order"], p["order_perm"], p["overlap"]) == (ref["order"], ref["order_perm"], ref["overlap"])
        for key in ("raw_hex", "mean_hex", "std_hex", "gini_hex"):
            cmp_["max_abs_diff"] = max([cmp_["max_abs_diff"]] + [abs(float.fromhex(a) - float.fromhex(b)) for a, b in zip(p[key], ref[key])])
    cmp_["raw_values"], cmp_["summary_values"] = len(ref["raw_hex"]), len(ref["mean_hex"]) + len(ref["std_hex"]) + len(ref["gini_hex"])
    out["nb09"]["comparisons"].append(cmp_)

# ── 40 ──
for side, key in (("before", "before_runs"), ("after", "full_runs")):
    for f in sorted((D / side / "out").glob("nb40_*.json")):
        if "scenario" in f.name:
            continue
        d = load(f)
        ok, n = cells(d)
        table = next((s.get("stdout", "") for s in d["steps"] if s.get("cell_id") == SERVER_CELL), "")
        rows = [ln.split() for ln in table.splitlines() if ln[:1].isdigit() and "배" in ln]
        rec = {"file": f.name, "kernel": d["kernel"], "python": d["env"]["python"], "code_cells_ok": ok, "code_cells": n,
               "figures": d["figures"], "kernel_log": d["kernel_log_signatures"], "cell_output": d["cell_output_signatures"],
               "timing_rows": [{"n": int(r[0]), "sync_s": float(r[1]), "async_s": float(r[2])} for r in rows]}
        summary = [ln for ln in table.splitlines() if ln.startswith("HTTP 요청")]
        if summary:
            rec["summary_line"] = summary[0]
        out["nb40"][key].append(rec)
for f in sorted((D / "after" / "out").glob("nb40_scenario_*.json")):
    d = load(f)
    runs, probes = [], []
    for s in d["steps"]:
        if s["kind"] == "cell" and s["cell_id"] == SERVER_CELL:
            runs.append({"note": s["note"], "status": s["status"], "expected_error": s["expect_error"],
                         "as_expected": (s["status"] != "OK") == s["expect_error"],
                         "error": (s["error"] or {}).get("evalue")})
        elif s["kind"] == "probe" and s["probes"]:
            probes.append(s["probes"][0])
    base = probes[0]
    checks = []
    for p in probes[1:]:
        checks.append({"label": p["label"], "n_sent": p.get("n_sent"), "n_failed": p.get("n_failed"),
                       "comparison_n": p.get("comparison_n"), "comparison_keys": p.get("comparison_keys"),
                       "server_thread_alive": p.get("server_thread_alive"), "port_open": p.get("port_open"),
                       "listening_socket_closed": p.get("listening_socket_fileno") == -1,
                       "threads_same_as_before": p["threads_total"] == base["threads_total"],
                       "anyio_worker_threads": p["anyio_worker_threads"],
                       "listening_ports_same_as_before": p.get("listen_ports") == base.get("listen_ports"),
                       "port": p.get("port")})
    ok_runs = [r for r in runs if not r["expected_error"]]
    out["nb40"]["scenarios"].append({
        "file": f.name, "kernel": d["kernel"], "environment": KERNELS.get(d["kernel"]), "python": d["env"]["python"],
        "server_cell_runs": runs, "all_as_expected": all(r["as_expected"] for r in runs),
        "normal_runs_in_same_kernel": len(ok_runs), "fault_runs_detected": sum(r["expected_error"] and r["status"] == "ERROR" for r in runs),
        "after_each_run": checks,
        "all_released": all((not c["server_thread_alive"]) and (not c["port_open"]) and c["listening_socket_closed"]
                            and c["threads_same_as_before"] and c["listening_ports_same_as_before"] for c in checks),
        "ports_used": [c["port"] for c in checks], "kernel_log": d["kernel_log_signatures"],
        "winerror_10022_in_cell_output": d["cell_output_signatures"]["WinError 10022"]})
# ── 40: Linux·macOS 용 분기(server.run)를 Windows 에서 실행한 것 — 다른 운영체제 시험이 아니다 ──
out["nb40"]["other_os_branch_on_windows"] = []
for f in sorted((D / "after" / "out").glob("otheros_branch_*.json")):
    d = load(f)
    c = [s for s in d["steps"] if s["kind"] == "cell" and s.get("source_replaced")][0]
    pr = [s for s in d["steps"] if s["kind"] == "probe"][0]["probes"][0]
    out["nb40"]["other_os_branch_on_windows"].append({
        "kernel": d["kernel"], "environment": KERNELS.get(d["kernel"]), "python": d["env"]["python"], "status": c["status"],
        "n_sent": pr["n_sent"], "n_failed": pr["n_failed"], "comparison_n": pr["comparison_n"],
        "server_thread_alive": pr["server_thread_alive"], "port_open": pr["port_open"],
        "listening_socket_closed": pr["listening_socket_fileno"] == -1,
        "note": "셀의 `if sys.platform == \"win32\":` 를 `if False:` 로 바꿔 실행 — uvicorn 이 고르는 루프(Windows 에서는 Proactor)"})
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

print("== 09 comparisons")
for c in out["nb09"]["comparisons"]:
    print("  ", c)
print("== 09 runs")
for r in out["nb09"]["runs"]:
    print("  ", r["side"], r["file"], f"{r['code_cells_ok']}/{r['code_cells']}", r["asserts"], "tracker", r["kernel_exit_resource_tracker"], "n_jobs(rf)", r["rf_n_jobs"])
print("== 40 full runs")
for key in ("before_runs", "full_runs"):
    for r in out["nb40"][key]:
        print("  ", key, r["file"], f"{r['code_cells_ok']}/{r['code_cells']}", "fig", r["figures"], [(t["n"], t["sync_s"], t["async_s"]) for t in r["timing_rows"]], r.get("summary_line", ""))
print("== 40 scenarios")
for s in out["nb40"]["scenarios"]:
    print("  ", s["kernel"], "as_expected", s["all_as_expected"], "normal", s["normal_runs_in_same_kernel"], "faults", s["fault_runs_detected"], "released", s["all_released"], "ports", s["ports_used"])
    for r in s["server_cell_runs"]:
        if r["error"]:
            print("       ", r["note"], "→", r["error"][:150])
