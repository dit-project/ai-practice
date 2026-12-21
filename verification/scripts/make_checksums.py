"""verification/checksums.sha256 — 검증한 소스(최종 커밋의 파일)와 검증 기록 파일의 SHA-256

usage: python -X utf8 make_checksums.py GIT_REPO SHA OUT
- 소스: 검증 커밋의 노트북·utils·설치 파일 (git 에서 바로 읽은 blob — 작업 사본의 줄바꿈 변환과 무관)
- 기록: verification/ 아래 파일 (이 파일 자신은 뺀다), README.md
"""
import hashlib
import subprocess
import sys
from pathlib import Path

repo, sha, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
names = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", sha], capture_output=True, text=True,
                       encoding="utf-8", check=True).stdout.split("\n")
src = [n for n in names if n and (n.endswith(".ipynb") or n.startswith("utils/") or n in (
    "setup.sh", "requirements.txt", "requirements-lock.txt", ".env.example", "theory/README.md"))]
lines = [f"# 검증 커밋 {sha} 의 소스 파일 (git blob 기준, 줄바꿈 LF)"]
for n in sorted(src):
    blob = subprocess.run(["git", "-C", str(repo), "show", f"{sha}:{n}"], capture_output=True, check=True).stdout
    lines.append(f"{hashlib.sha256(blob).hexdigest()}  {n}")
lines.append("")
lines.append("# 검증 기록 (줄바꿈을 LF 로 맞춘 내용 — 커밋된 git blob 과 같다. Windows 의 CRLF 변환과 무관)")


def lf(b):
    return b.replace(b"\r\n", b"\n")


for p in sorted((repo / "verification").rglob("*")):
    if p.is_file() and p.resolve() != out.resolve() and "__pycache__" not in p.parts:
        lines.append(f"{hashlib.sha256(lf(p.read_bytes())).hexdigest()}  {p.relative_to(repo).as_posix()}")
p = repo / "README.md"
lines.append(f"{hashlib.sha256(lf(p.read_bytes())).hexdigest()}  README.md")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("checksums:", len(src), "source files +", len(lines) - len(src) - 3, "record files")
