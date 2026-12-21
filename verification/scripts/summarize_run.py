"""실행 결과(results.jsonl) 요약: python -X utf8 summarize_run.py <run_out_dir> [--tsv out.tsv]

노트북별 상태, 실행/전체 코드 셀, 실행·통과 assert 수, 그림 수, 소요 시간, GPU 최대 메모리, 경고 수를 보여 준다.
같은 노트북이 여러 번 기록돼 있으면 마지막 기록을 쓴다.
"""
import json
import sys
from pathlib import Path


def load(out_dir):
    rows = {}
    for line in Path(out_dir, "results.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["notebook"]] = r
    return [rows[k] for k in sorted(rows, key=lambda n: ("00" if "setup_check" in n else Path(n).name[:2]))]


def brief(r):
    i = r.get("info") or {}
    return {
        "no": r["number"],
        "notebook": r["notebook"],
        "status": r["status"],
        "cells": f'{r["code_cells_executed"]}/{r["code_cells_total"]}',
        "asserts_exec": i.get("asserts_executed"),
        "asserts_pass": i.get("asserts_passed"),
        "static_asserts": r.get("static_assert_count"),
        "figures": r.get("figures"),
        "seconds": r.get("seconds"),
        "gpu_peak_gb": i.get("gpu_peak_reserved_gb"),
        "cuda": i.get("cuda_available"),
        "torch": i.get("torch"),
        "python": i.get("python"),
        "warnings": len(r.get("warnings_sample") or []),
        "error": (r["error"]["ename"] + ": " + (r["error"]["evalue"] or "")[:120]) if r.get("error") else "",
    }


def main():
    out_dir = sys.argv[1]
    rows = [brief(r) for r in load(out_dir)]
    keys = list(rows[0].keys())
    if "--tsv" in sys.argv:
        dst = sys.argv[sys.argv.index("--tsv") + 1]
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write("\t".join(keys) + "\n")
            for b in rows:
                f.write("\t".join("" if b[k] is None else str(b[k]) for k in keys) + "\n")
    tot = {"notebooks": len(rows), "completed": sum(b["status"] == "COMPLETED" for b in rows),
           "asserts_exec": sum(b["asserts_exec"] or 0 for b in rows),
           "asserts_pass": sum(b["asserts_pass"] or 0 for b in rows),
           "figures": sum(b["figures"] or 0 for b in rows),
           "seconds": round(sum(b["seconds"] or 0 for b in rows), 1),
           "max_seconds": max((b["seconds"] or 0, b["no"]) for b in rows)}
    for b in rows:
        print(f'{b["no"]} {b["status"]:10s} {b["cells"]:>6s} assert {b["asserts_exec"]}/{b["asserts_pass"]} '
              f'(static {b["static_asserts"]}) fig {b["figures"]} {b["seconds"]}s gpu {b["gpu_peak_gb"]} {b["error"]}')
    print("TOTAL", json.dumps(tot, ensure_ascii=False))


if __name__ == "__main__":
    main()
