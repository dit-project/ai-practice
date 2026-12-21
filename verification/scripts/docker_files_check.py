"""40번 노트북이 만든 Docker 관련 파일 검사 (정적 검사 — 이미지 빌드·컨테이너 실행은 하지 않는다)

usage: python -X utf8 docker_files_check.py RUN_REPO_DIR OUT.json
"""
import json
import py_compile
import re
import sys
from pathlib import Path

d = Path(sys.argv[1]) / "outputs" / "deploy"
res = {"dir": "outputs/deploy", "checks": {}, "note": "파일 생성·내용 정적 검사만 했다. docker build·docker run 은 하지 않았다 (이 PC 에 Docker 없음)."}
C = res["checks"]


def chk(name, ok, detail=""):
    C[name] = {"ok": bool(ok), "detail": detail}


files = ["Dockerfile", "docker-compose.yml", ".dockerignore", "main.py", "requirements.txt"]
for f in files:
    p = d / f
    chk(f"exists:{f}", p.exists() and p.stat().st_size > 0, f"{p.stat().st_size if p.exists() else 0} bytes")
df = (d / "Dockerfile").read_text(encoding="utf-8") if (d / "Dockerfile").exists() else ""
ins = [ln.split()[0] for ln in df.splitlines() if ln.strip() and not ln.lstrip().startswith("#") and not ln.startswith((" ", "\t"))]
for need in ("FROM", "WORKDIR", "COPY", "RUN", "EXPOSE", "CMD"):
    chk(f"dockerfile:{need}", need in ins)
chk("dockerfile:COPY requirements.txt 가 실제로 있음", "COPY requirements.txt" in df and (d / "requirements.txt").exists())
m = re.search(r'CMD \[(.+)\]', df)
cmd = json.loads("[" + m.group(1) + "]") if m else []
chk("dockerfile:CMD 가 uvicorn main:app", cmd[:2] == ["uvicorn", "main:app"], str(cmd))
expose = re.search(r"^EXPOSE (\d+)", df, re.M)
chk("dockerfile:EXPOSE 와 CMD 포트 일치", bool(expose) and expose.group(1) in cmd, f"EXPOSE {expose.group(1) if expose else None}")
try:
    py_compile.compile(str(d / "main.py"), doraise=True)
    src = (d / "main.py").read_text(encoding="utf-8")
    chk("main.py 구문", True)
    chk("main.py 에 FastAPI app", re.search(r"^app\s*=\s*FastAPI\(", src, re.M) is not None)
    chk("main.py 에 /health (HEALTHCHECK 대상)", '"/health"' in src or "'/health'" in src)
except Exception as e:
    chk("main.py 구문", False, repr(e)[:200])
try:
    import yaml
    y = yaml.safe_load((d / "docker-compose.yml").read_text(encoding="utf-8"))
    svc = next(iter(y["services"].values()))
    chk("compose: YAML 해석", True)
    chk("compose: build 와 포트 8000", svc.get("build") == "." and any("8000" in str(p) for p in svc.get("ports", [])), str(svc.get("ports")))
except Exception as e:
    chk("compose: YAML 해석", False, repr(e)[:200])
ign = (d / ".dockerignore").read_text(encoding="utf-8").split() if (d / ".dockerignore").exists() else []
chk(".dockerignore 가 .env 를 뺀다 (비밀정보)", ".env" in ign)
req = (d / "requirements.txt").read_text(encoding="utf-8").split() if (d / "requirements.txt").exists() else []
chk("deploy requirements 에 fastapi·uvicorn", any(r.startswith("fastapi") for r in req) and any(r.startswith("uvicorn") for r in req), " ".join(req))
res["ok"] = all(v["ok"] for v in C.values())
res["passed"] = sum(v["ok"] for v in C.values())
res["total"] = len(C)
Path(sys.argv[2]).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(f'docker files check: {res["passed"]}/{res["total"]}', "OK" if res["ok"] else "FAIL",
      [k for k, v in C.items() if not v["ok"]])
