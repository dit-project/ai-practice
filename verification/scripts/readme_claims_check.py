"""README 의 수치 주장(목차 '핵심' 열, '이론편과 대조하는 검산값' 표)이 실제 실행 출력에 나오는지 확인.

usage: python -X utf8 readme_claims_check.py README.md EXECUTED_DIR [OUT.json]
숫자 토큰(소수·천 단위·음수·퍼센트)을 뽑아 해당 노트북의 실행 출력(text/plain·stream)에서 찾는다.
"""
import json
import re
import sys
from pathlib import Path

readme, exe = Path(sys.argv[1]), Path(sys.argv[2])
text = readme.read_text(encoding="utf-8")


def outputs(num):
    m = list(exe.glob(f"part*/{num}_*.ipynb"))
    if not m:
        return ""
    nb = json.loads(m[0].read_text(encoding="utf-8"))
    t = []
    for c in nb["cells"]:
        for o in c.get("outputs", []):
            if "text" in o:
                t.append("".join(o["text"]))
            elif "data" in o and "text/plain" in o["data"]:
                t.append("".join(o["data"]["text/plain"]))
    return "\n".join(t)


def norm(s):
    s = s.replace("−", "-").replace("`", "").replace("**", "")
    return re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)


NUM = re.compile(r"[-+]?\d+(?:\.\d+)?%?")
rows = []
# 목차 표: | 번호 | [`NN_name`](...) | 이론편 | 핵심 |
for m in re.finditer(r"^\| (\d{1,2}) \| \[`(\d{2})_[^`]+`\][^|]*\|[^|]*\| (.+?) \|\s*$", text, re.M):
    rows.append(("목차", m.group(2), m.group(3)))
# 검산값 표: | 이론편 절 | 값 | N장 / N·M장 |
sec = text.split("## 이론편과 대조하는 검산값과 개념", 1)[-1].split("\n---", 1)[0]
for m in re.finditer(r"^\| ([^|]+) \| ([^|]+) \| ([^|]+) \|\s*$", sec, re.M):
    if m.group(1).strip() in ("이론편 절",) or set(m.group(1).strip()) <= set("-"):
        continue
    nums = re.findall(r"(\d+)장", m.group(3))
    for n in nums:
        rows.append(("검산값", f"{int(n):02d}", m.group(2)))

res = []
for kind, num, claim in rows:
    c = norm(claim)
    toks = [t for t in NUM.findall(c)]
    # 장·절 번호, 작은 정수(문맥 번호) 제외
    toks = [t for t in toks if not re.fullmatch(r"[-+]?\d{1,2}", t)]
    out = norm(outputs(num))
    found, missing = [], []
    for t in toks:
        base = t.rstrip("%")
        variants = {t, base, base.lstrip("+"), t.lstrip("+")}
        if base.startswith("0.") and t.endswith("%") is False:
            variants.add(base[1:])
        (found if any(v and v in out for v in variants) else missing).append(t)
    res.append({"kind": kind, "notebook": num, "claim": claim.strip(), "numbers": toks, "found": found,
                "missing": missing, "verdict": "OK" if not missing else ("NO_NUMBERS" if not toks else "CHECK")})
bad = [r for r in res if r["verdict"] == "CHECK"]
print(f"rows {len(res)}, with numbers {sum(1 for r in res if r['numbers'])}, CHECK {len(bad)}")
for r in bad:
    print("  CHECK", r["kind"], r["notebook"], r["claim"][:70], "| missing", r["missing"])
if len(sys.argv) > 3:
    Path(sys.argv[3]).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
