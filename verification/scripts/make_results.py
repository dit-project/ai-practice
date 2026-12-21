"""실행 결과 → 공개용 요약 파일 (개인 경로 제거)

usage: python -X utf8 make_results.py OUT_DIR
만드는 것:
  notebook_execution_results.tsv / .json   실행별·노트북별 결과
  assertion_validation.json                 노트북별 정적 assert 수와 실행별 실행/통과 수
  regression_comparison.tsv                 기준(0f70d85)·중간(839b8cd)·이전 최종(b7d4fa1) ↔ 최종 (GPU·CPU)
  warnings_summary.tsv                      경고 종류별 요약 (최종 GPU 실행)
"""
import csv
import json
import os
import re
import sys
from collections import OrderedDict
from pathlib import Path

W = Path(os.environ.get("VR_WORK", "."))  # 검증 작업 폴더 (runs/, logs/, cache/ 가 있는 곳)
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

RUNS = OrderedDict([
    ("baseline-gpu-seq", ("runs/baseline-gpu-seq/out", "기준 커밋 · Python 3.13 · GPU · 순차")),
    ("baseline-cpu-seq", ("runs/baseline-cpu-seq/out", "기준 커밋 · Python 3.13 · CPU(GPU 숨김) · 순차")),
    ("final-gpu-seq", ("runs/final-gpu-seq/out", "최종 · Python 3.13 · GPU · 순차")),
    ("final-cpu-ind", ("runs/final-cpu-ind/out", "최종 · Python 3.13 · CPU(GPU 숨김) · 노트북마다 새 사본 · 역순")),
    ("final-314-seq", ("runs/final-314-seq/out", "최종 · Python 3.14 · GPU · 순차")),
    ("reader-setup", ("runs/reader-setup/out", "최종 · 새 clone + setup.sh GPU 경로(PyTorch cu128 색인, 최신 패키지) · GPU · 역순")),
    ("reader-cpu", ("runs/reader-cpu/out", "최종 · 새 clone + setup.sh CPU 경로(PyTorch cpu 색인, 최신 패키지) · CPU · 순차 (40번은 마지막)")),
    ("final-gpu-rerun01", ("runs/final-gpu-rerun01/out", "최종 · 42번 뒤 01번 재실행 (utils 보존 확인)")),
    ("mock-api", ("runs/mock-api/out", "최종 · 로컬 OpenAI 호환 '모의' 서버 (정상 응답)")),
    ("mock-api-404", ("runs/mock-api-404/out", "최종 · 모의 서버 404 (모델 없음)")),
    ("mock-api-401", ("runs/mock-api-401/out", "최종 · 모의 서버 401 (키 오류)")),
    ("mock-api-429", ("runs/mock-api-429/out", "최종 · 모의 서버 429 1회 후 정상")),
    ("real-api-openai", ("runs/real-api-v2/ee199c2-gpt-6-luna/out", "최종 · 실제 OpenAI API · 기본 모델 gpt-6-luna (비용 상한 중계 서버 경유)")),
    ("real-api-openai-4omini", ("runs/real-api-v2/ee199c2-gpt-4o-mini/out", "최종 · 실제 OpenAI API · LLM_MODEL=gpt-4o-mini (.env 지정)")),
    ("prev-b7d4fa1-gpu-seq", ("runs/sha-b7d4fa1/final-gpu-seq/out", "이전 최종(b7d4fa1, 모델 변경 전) · Python 3.13 · GPU · 순차")),
    ("prev-b7d4fa1-cpu-ind", ("runs/sha-b7d4fa1/final-cpu-ind/out", "이전 최종(b7d4fa1, 모델 변경 전) · Python 3.13 · CPU · 노트북마다 새 사본 · 역순")),
    ("interim-839b8cd-gpu-seq", ("runs/sha-839b8cd/final-gpu-seq/out", "중간(839b8cd, 33번 수정 전) · Python 3.13 · GPU · 순차")),
    ("interim-839b8cd-cpu-ind", ("runs/sha-839b8cd/final-cpu-ind/out", "중간(839b8cd, 33번 수정 전) · Python 3.13 · CPU · 노트북마다 새 사본 · 역순")),
])


def scrub(s):
    s = re.sub(r"[A-Za-z]:\\\\?Users\\\\?[^\\\s'\"]+", "<user-home>", s)
    s = re.sub(r"[A-Za-z]:[\\/]+ai-release-20261208[\\/]+[^\\/\s'\"]+", "<work>", s)
    return s


def load(out_dir):
    p = W / out_dir / "results.jsonl"
    if not p.exists():
        return None, None
    rows = OrderedDict()
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            rows[r["notebook"]] = r
    meta = json.loads((W / out_dir / "run_meta.json").read_text(encoding="utf-8"))
    return rows, meta


FIELDS = ["run", "run_description", "source_commit", "python", "torch", "device", "notebook", "number",
          "code_cells_total", "code_cells_executed", "code_cells_completed", "status", "failed_code_cell_ordinal",
          "failed_cell_id", "error", "start", "end", "seconds", "asserts_static", "asserts_executed", "asserts_passed",
          "figures", "gpu_peak_reserved_gb", "peak_rss_gb", "notebook_sha256"]
all_rows, by_run = [], {}
for run, (d, desc) in RUNS.items():
    rows, meta = load(d)
    if rows is None:
        continue
    by_run[run] = rows
    for nb, r in rows.items():
        i = r.get("info") or {}
        dev = "GPU" if i.get("cuda_available") else ("CPU" if i.get("cuda_available") is False else "")
        err = ""
        if r.get("error"):
            err = scrub(f'{r["error"].get("ename")}: {(r["error"].get("evalue") or "")[:200]}')
        all_rows.append({
            "run": run, "run_description": desc, "source_commit": r.get("source_commit", "")[:12],
            "python": i.get("python"), "torch": i.get("torch"), "device": dev, "notebook": nb, "number": r["number"],
            "code_cells_total": r["code_cells_total"], "code_cells_executed": r["code_cells_executed"],
            "code_cells_completed": r["code_cells_completed"], "status": r["status"],
            "failed_code_cell_ordinal": r.get("failed_code_cell_ordinal"), "failed_cell_id": r.get("failed_cell_id"),
            "error": err, "start": r.get("start"), "end": r.get("end"), "seconds": r.get("seconds"),
            "asserts_static": r.get("static_assert_count"), "asserts_executed": i.get("asserts_executed"),
            "asserts_passed": i.get("asserts_passed"), "figures": r.get("figures"),
            "gpu_peak_reserved_gb": i.get("gpu_peak_reserved_gb"), "peak_rss_gb": i.get("peak_rss_gb"),
            "notebook_sha256": r.get("notebook_sha256"),
        })

with open(OUT / "notebook_execution_results.tsv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
    w.writeheader()
    for r in all_rows:
        w.writerow({k: ("" if r[k] is None else r[k]) for k in FIELDS})

summary = OrderedDict()
for run, rows in by_run.items():
    rs = list(rows.values())
    summary[run] = {
        "description": RUNS[run][1],
        "source_commit": rs[0].get("source_commit"),
        "notebooks": len(rs),
        "completed": sum(r["status"] == "COMPLETED" for r in rs),
        "not_completed": [r["notebook"] for r in rs if r["status"] != "COMPLETED"],
        "code_cells_total": sum(r["code_cells_total"] for r in rs),
        "code_cells_completed": sum(r["code_cells_completed"] for r in rs),
        "asserts_executed": sum((r.get("info") or {}).get("asserts_executed") or 0 for r in rs),
        "asserts_passed": sum((r.get("info") or {}).get("asserts_passed") or 0 for r in rs),
        "figures": sum(r.get("figures") or 0 for r in rs),
        "seconds_total": round(sum(r.get("seconds") or 0 for r in rs), 1),
        "seconds_max": max(((r.get("seconds") or 0), r["number"]) for r in rs),
        "python": (rs[0].get("info") or {}).get("python"),
        "torch": next(((r.get("info") or {}).get("torch") for r in rs if (r.get("info") or {}).get("torch")), None),
    }
(OUT / "notebook_execution_results.json").write_text(
    json.dumps({"runs": summary, "rows": all_rows}, ensure_ascii=False, indent=1), encoding="utf-8")

# assert 검증
av = OrderedDict()
for run, rows in by_run.items():
    for nb, r in rows.items():
        i = r.get("info") or {}
        e = av.setdefault(nb, {"number": r["number"], "asserts_static": r.get("static_assert_count"), "runs": {}})
        e["runs"][run] = {"executed": i.get("asserts_executed"), "passed": i.get("asserts_passed"), "status": r["status"]}
issues = []
for nb, e in av.items():
    for run, x in e["runs"].items():
        if x["executed"] is None or x["passed"] is None:
            issues.append(f"{run} {nb}: assert 계수 없음")
        elif x["executed"] != x["passed"]:
            issues.append(f"{run} {nb}: 실패한 assert {x['executed'] - x['passed']}개")
        elif e["asserts_static"] and x["executed"] < e["asserts_static"] and run.startswith(("final", "reader")):
            issues.append(f"{run} {nb}: 실행된 assert({x['executed']})가 정적 개수({e['asserts_static']})보다 적음")
(OUT / "assertion_validation.json").write_text(json.dumps({
    "method": "IPython AST 변환기로 assert 문 앞뒤에 계수를 넣어, 실제로 실행된 assert 와 통과한 assert 를 센다 "
              "(실패하면 AssertionError 로 셀이 멈추므로 '실행-통과' 차이가 곧 실패 수). 정적 개수는 코드에 적힌 assert 문 수.",
    "issues": issues, "notebooks": av}, ensure_ascii=False, indent=1), encoding="utf-8")

# 회귀 비교
reg_fields = ["pair", "notebook", "number", "baseline_status", "final_status", "baseline_cells", "final_cells",
              "baseline_asserts", "final_asserts", "baseline_figures", "final_figures", "baseline_seconds",
              "final_seconds", "baseline_sha256", "final_sha256", "notebook_changed", "verdict"]
reg = []
for pair, (b, f_) in {"GPU": ("baseline-gpu-seq", "final-gpu-seq"), "CPU": ("baseline-cpu-seq", "final-cpu-ind"),
                      "839b8cd→최종 GPU": ("interim-839b8cd-gpu-seq", "final-gpu-seq"),
                      "839b8cd→최종 CPU": ("interim-839b8cd-cpu-ind", "final-cpu-ind"),
                      "b7d4fa1→최종 GPU": ("prev-b7d4fa1-gpu-seq", "final-gpu-seq"),
                      "b7d4fa1→최종 CPU": ("prev-b7d4fa1-cpu-ind", "final-cpu-ind")}.items():
    if b not in by_run or f_ not in by_run:
        continue
    for nb in by_run[f_]:
        rb, rf = by_run[b].get(nb), by_run[f_][nb]
        ib, if_ = (rb or {}).get("info") or {}, rf.get("info") or {}
        if rb is None:
            verdict = "NEW"
        elif rf["status"] != "COMPLETED":
            verdict = "REGRESSION"
        elif rb["status"] != "COMPLETED":
            verdict = "FIXED"
        elif (if_.get("asserts_passed") or 0) < (ib.get("asserts_passed") or 0):
            verdict = "CHECK(assert 감소)"
        else:
            verdict = "OK"
        reg.append({"pair": pair, "notebook": nb, "number": rf["number"],
                    "baseline_status": (rb or {}).get("status"), "final_status": rf["status"],
                    "baseline_cells": f'{(rb or {}).get("code_cells_completed")}/{(rb or {}).get("code_cells_total")}',
                    "final_cells": f'{rf["code_cells_completed"]}/{rf["code_cells_total"]}',
                    "baseline_asserts": f'{ib.get("asserts_passed")}/{ib.get("asserts_executed")}',
                    "final_asserts": f'{if_.get("asserts_passed")}/{if_.get("asserts_executed")}',
                    "baseline_figures": (rb or {}).get("figures"), "final_figures": rf.get("figures"),
                    "baseline_seconds": (rb or {}).get("seconds"), "final_seconds": rf.get("seconds"),
                    "baseline_sha256": ((rb or {}).get("notebook_sha256") or "")[:12],
                    "final_sha256": (rf.get("notebook_sha256") or "")[:12],
                    "notebook_changed": "Y" if (rb or {}).get("notebook_sha256") != rf.get("notebook_sha256") else "N",
                    "verdict": verdict})
with open(OUT / "regression_comparison.tsv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=reg_fields, delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(reg)

# 경고 요약 (최종 GPU)
CLASSES = [("HF_TOKEN 없이 내려받기 안내", r"unauthenticated requests to the HF Hub"),
           ("sentence-transformers 메서드 이름 변경 예고 (FutureWarning)", r"get_sentence_embedding_dimension"),
           ("peft: GPT-2 Conv1D 에 fan_in_fan_out 자동 설정 (UserWarning)", r"fan_in_fan_out"),
           ("huggingface_hub: Windows 심볼릭 링크 미지원 안내", r"symlinks"),
           ("FastAPI on_event 폐기 예고 (DeprecationWarning)", r"on_event"),
           ]
wrows = []
src = by_run.get("final-gpu-seq") or {}
for nb, r in src.items():
    for x in r.get("warnings_sample") or []:
        cls = next((c for c, pat in CLASSES if re.search(pat, x)), "기타")
        first = scrub(x.strip().splitlines()[0])[:200] if x.strip() else ""
        wrows.append((r["number"], cls, first))
seen, out_rows = set(), []
for row in wrows:
    k = (row[0], row[1])
    if k not in seen:
        seen.add(k)
        out_rows.append(row)
with open(OUT / "warnings_summary.tsv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["number", "class", "first_line(sanitized)"])
    w.writerows(out_rows)

print(json.dumps(summary, ensure_ascii=False, indent=1))
print("assert issues:", issues)
print("regression verdicts:", {v: sum(1 for r in reg if r["verdict"] == v) for v in {r["verdict"] for r in reg}})
