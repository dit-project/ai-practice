"""실제 API 실행(run_real_api_v2.sh) 결과를 노트북별로 정리한다 — HTTP 200 만이 아니라 출력·파싱·도구 실행까지 본다

usage: python -X utf8 analyze_real_api.py RUN_DIR PROXY_LOG OUT.json [DIGEST.md] [MODELS]
- RUN_DIR/out/results.jsonl 의 노트북별 시작·종료 시각으로 중계 기록(호출)을 노트북에 배정한다
  (같은 노트북을 다시 실행한 행이 있으면 마지막 실행만 쓴다 — 앞 실행의 행은 results.jsonl 에 그대로 남는다)
- MODELS(쉼표로 구분)를 주면 그 모델 이름의 호출만 센다 (같은 시간에 다른 시험이 중계 서버를 쓴 경우 대비)
- 출력에서 오류·건너뜀·파싱 실패 표시를 센다: [오류] · [건너뜀] · 'API 키 없음' · 'API 키가 없' · Traceback · '파싱 실패: '
- 비용: 중계 기록의 usage 기반 계산값 (제공처 청구액이 아님)
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

RUN, PLOG, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
DIGEST = Path(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] != "-" else None
MODELS = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else None
allrows = [json.loads(l) for l in (RUN / "out/results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
last = {}
for r in allrows:                                   # 노트북마다 마지막 실행
    last[r["number"]] = r
rows = sorted(last.values(), key=lambda r: r["start"])
plog = [json.loads(l) for l in PLOG.read_text(encoding="utf-8").splitlines() if l.strip()]
if MODELS:
    plog = [x for x in plog if not x.get("endpoint", "POST").startswith("POST") or x.get("model") in MODELS]
win = {r["number"]: {"start": r["start"][:19], "end": r["end"][:19]} for r in rows}   # 'YYYY-MM-DDTHH:MM:SS' (현지 시각)
MARKERS = {"오류": r"\[오류\]", "건너뜀": r"\[건너뜀\]", "API 키 없음": r"API 키 없음|API 키가 없", "Traceback": r"Traceback \(most recent",
           "파싱 실패": r"파싱 실패: "}
KEYWORDS = r"응답|답변|점수|도구|JSON|json|파싱|스트리밍|토큰|비용|판정|결과|정답|다수결|카파|Agent|에이전트|최종"


def outputs(nb_path):
    j = json.loads(nb_path.read_text(encoding="utf-8"))
    res = []
    for i, c in enumerate(j["cells"]):
        if c["cell_type"] != "code":
            continue
        txt = "".join("".join(o.get("text", "")) for o in c.get("outputs", []) if "text" in o)
        txt += "".join("".join(o.get("data", {}).get("text/plain", "")) for o in c.get("outputs", []) if o.get("output_type") == "execute_result")
        res.append((i, c.get("id"), txt))
    return res


report = {"run": RUN.name, "notebooks": [], "totals": {}}
tot = Counter()
for r in rows:
    num = r["number"]
    w = win.get(num, {})
    calls = [x for x in plog if x.get("endpoint", "POST /chat/completions").startswith("POST")
             and w.get("start", "9") <= x["ts"] <= w.get("end", "0")]
    gets = [x for x in plog if x.get("endpoint", "").startswith("GET") and w.get("start", "9") <= x["ts"] <= w.get("end", "0")]
    st = Counter(x["status"] for x in calls)
    toks = {k: sum(int(x.get(k) or 0) for x in calls) for k in ("prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens")}
    cost = sum(float(x.get("cost_usd") or 0) for x in calls)
    worst = sum(float(x.get("cost_usd_assumed_worst") or 0) for x in calls)
    outs = outputs(RUN / "out/executed" / r["notebook"])
    alltxt = "\n".join(t for _, _, t in outs)
    marks = {k: len(re.findall(p, alltxt)) for k, p in MARKERS.items()}
    sc = [int(x) for x in re.findall(r"조각 개수\s*:\s*(\d+)", alltxt)]   # 25번 스트리밍 셀이 출력한 조각 수
    excerpts = []
    for i, cid, t in outs:
        lines = [l.strip() for l in t.splitlines() if l.strip() and re.search(KEYWORDS, l)]
        if lines:
            excerpts.append({"cell": i, "id": cid, "lines": [l[:160] for l in lines[:6]]})
    nb = {"number": num, "notebook": r["notebook"], "status": r["status"], "cells": f'{r["code_cells_completed"]}/{r["code_cells_total"]}',
          "source_commit": r["source_commit"], "notebook_sha256": r.get("notebook_sha256"), "seconds": r.get("seconds"),
          "api_calls": len(calls), "http_status": {str(k): v for k, v in st.items()},
          "models": dict(Counter(x.get("returned_model") or x.get("model") for x in calls)),
          "finish_reasons": dict(Counter(x.get("finish_reason") for x in calls if x.get("finish_reason"))),
          "tool_call_responses": sum(1 for x in calls if (x.get("tool_calls") or 0) > 0),
          "tool_calls_total": sum(int(x.get("tool_calls") or 0) for x in calls),
          "json_mode_calls": sum(1 for x in calls if x.get("response_format") == "json_object"),
          "stream_calls": sum(1 for x in calls if x.get("stream")), "n_gt1_calls": sum(1 for x in calls if (x.get("n") or 1) > 1),
          "empty_content_calls": sum(1 for x in calls if x.get("status") == 200 and not x.get("stream") and (x.get("content_chars") or 0) == 0
                                     and not (x.get("tool_calls") or 0)),
          "errors": [{k: x.get(k) for k in ("status", "error_code", "error_param")} for x in calls if x["status"] != 200],
          "get_calls": [{k: x.get(k) for k in ("endpoint", "status")} for x in gets],
          **toks, "usage_cost_usd": round(cost, 8), "stream_worst_case_usd": round(worst, 8),
          "seconds_api_total": round(sum(float(x.get("seconds") or 0) for x in calls), 2),
          "stream_chunks_output": max(sc) if sc else 0, "output_markers": marks, "excerpts": excerpts}
    report["notebooks"].append(nb)
    for k in ("api_calls", "prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens", "tool_calls_total"):
        tot[k] += nb[k]
    tot["usage_cost_usd"] += cost
    tot["http_200"] += st.get(200, 0)
    tot["http_other"] += sum(v for k, v in st.items() if k != 200)
report["totals"] = {k: (round(v, 8) if isinstance(v, float) else v) for k, v in tot.items()}
report["completed"] = sum(1 for r in rows if r["status"] == "COMPLETED")
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{RUN.name}: completed {report['completed']}/{len(rows)}, calls {tot['api_calls']}, 200 {tot['http_200']}, other {tot['http_other']}, "
      f"tokens in {tot['prompt_tokens']} (cached {tot['cached_tokens']}) out {tot['completion_tokens']} (reasoning {tot['reasoning_tokens']}), "
      f"usage cost ${tot['usage_cost_usd']:.6f}")
for nb in report["notebooks"]:
    print(f"  {nb['number']} {nb['status']:9s} calls {nb['api_calls']:3d} http {nb['http_status']} finish {nb['finish_reasons']} "
          f"tools {nb['tool_calls_total']} json {nb['json_mode_calls']} stream {nb['stream_calls']} n>1 {nb['n_gt1_calls']} "
          f"empty {nb['empty_content_calls']} markers {nb['output_markers']} ${nb['usage_cost_usd']:.6f}")
if DIGEST:
    md = [f"# {RUN.name} — 노트북별 출력 발췌\n"]
    for nb in report["notebooks"]:
        md.append(f"## {nb['number']} {nb['notebook']} — {nb['status']} · API {nb['api_calls']}회 {nb['http_status']}\n")
        for ex in nb["excerpts"]:
            md.append(f"- 셀 {ex['cell']} (`{ex['id']}`)")
            md += [f"    - {l}" for l in ex["lines"]]
        md.append("")
    DIGEST.write_text("\n".join(md), encoding="utf-8")
