"""주요 계산값·학습 결과를 실행별로 뽑아 비교표를 만든다.

usage: python -X utf8 key_metrics.py OUT.tsv RUN_LABEL=EXECUTED_DIR [RUN_LABEL=EXECUTED_DIR ...]
각 지표는 해당 노트북 실행 출력에서 정규식의 마지막 일치값을 쓴다. 학습·시간 지표는 환경(GPU/CPU)에 따라 달라질 수 있다.
"""
import csv
import json
import re
import sys
from pathlib import Path

METRICS = [  # (번호, 지표, 정규식(그룹 1 = 값), 성격)
    ("02", "SVD 보존율", r"보존율[^\d\n]*([\d.]+)%", "결정론"),
    ("03", "PCA 설명 분산비", r"([\d.]+)%[^\n]*설명", "결정론"),
    ("07", "정확도 (무의미 분류기 대비)", r"정확도[^\n]*?(0\.97\d)", "결정론"),
    ("14", "최종 시험 정확도", r"최종 시험 정확도:\s*([\d.]+)", "학습"),
    ("15", "CNN 최종 정확도", r"최종 정확도:\s*([\d.]+)", "학습"),
    ("20", "Attention α", r"결과: \[([\d. ]+)\]", "결정론"),
    ("22", "Teacher Forcing 토큰 정확도", r"최종 토큰 정확도:\s*([\d.]+)", "학습"),
    ("22", "생성 토큰 정확도", r"토큰 단위 정확도\s*:\s*([\d.]+)", "학습"),
    ("22", "시퀀스 완전 일치율", r"완전 일치 비율\s*:\s*([\d.]+)", "학습"),
    ("24", "온도 0.5 확률", r"(0\.972[^\n]{0,20})", "결정론"),
    ("26", "문장 1 토큰 수 GPT-2 / 직접 학습 BPE", r"인공지능은 데이터를 학습한다\s+\d+\s+(\d+)\s+(\d+)", "결정론"),
    ("26", "토큰 수 감소율", r"토큰 수가 (\d+)% 줄었다", "결정론"),
    ("27", "다국어 Recall@1·MRR@5", r"다국어[^\n]*?(\d\.\d{4})\s+(?:\d\.\d{4}\s+)?(\d\.\d{4})\s*$", "모델"),
    ("29", "기준 MRR@5 (재순위 없음)", r"기준 \(재순위 없음\)\s+[\d.]+\s+[\d.]+\s+([\d.]+)", "모델"),
    ("29", "다국어 재순위 MRR@5 / 변화", r"재순위: 다국어\s+[\d.]+\s+[\d.]+\s+([\d.]+)\s+([+-][\d.]+)", "모델"),
    ("30", "학습 파라미터 비율", r"(0\.0\d+)%", "결정론"),
    ("30", "전부 동결(특성 추출) 시험 정확도", r"전부 동결\s+[\d,]+\s+[\d.]+%\s+([\d.]+)", "학습"),
    ("31", "SFT 마지막 에폭 손실", r"에폭\s*\d+/\d+:\s*손실\s*([\d.]+)", "학습"),
    ("32", "LoRA 비율", r"(0\.39\d*%)", "결정론"),
    ("33", "FP32 퍼플렉서티", r"원본\(FP32\) 퍼플렉서티:\s*([\d.]+)", "모델"),
    ("33", "8비트 저하율", r"\n\s*8\s+[\d.]+\s+[\d.]+\s+(\+[\d.]+%)", "모델"),
    ("33", "6비트 저하율", r"\n\s*6\s+[\d.]+\s+[\d.]+\s+(\+[\d.]+%)", "모델"),
    ("34", "DPO 손실 (손계산)", r"(0\.644\d*)", "결정론"),
    ("34", "DPO 마지막 에폭 손실", r"에폭\s*\d+:\s*손실\s*([\d.]+)", "학습"),
    ("36", "영상 토큰", r"(94,080)", "결정론"),
    ("41", "KV Cache 속도 차이", r"속도 차이:\s*([\d.]+)배", "시간"),
]


def out_text(exe, num):
    m = list(Path(exe).glob(f"part*/{num}_*.ipynb"))
    if not m:
        return None
    nb = json.loads(m[0].read_text(encoding="utf-8"))
    t = []
    for c in nb["cells"]:
        for o in c.get("outputs", []):
            if "text" in o:
                t.append("".join(o["text"]))
            elif "data" in o and "text/plain" in o["data"]:
                t.append("".join(o["data"]["text/plain"]))
    return "\n".join(t)


out = Path(sys.argv[1])
runs = [a.split("=", 1) for a in sys.argv[2:]]
cache = {}
rows = []
for num, name, pat, kind in METRICS:
    row = {"number": num, "metric": name, "kind": kind}
    for label, exe in runs:
        key = (label, num)
        if key not in cache:
            cache[key] = out_text(exe, num)
        txt = cache[key]
        if txt is None:
            row[label] = "NOT_RUN"
            continue
        ms = list(re.finditer(pat, txt, re.M))
        row[label] = (" / ".join(g for g in ms[-1].groups() if g) if ms else "—")
    vals = [row[l] for l, _ in runs if row[l] not in ("NOT_RUN", "—")]
    row["same_in_all_runs"] = "Y" if vals and len(set(vals)) == 1 else ("N" if vals else "")
    rows.append(row)
fields = ["number", "metric", "kind"] + [l for l, _ in runs] + ["same_in_all_runs"]
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["number"], r["metric"][:22].ljust(22), " | ".join(str(r[l]) for l, _ in runs), "|", r["same_in_all_runs"])
