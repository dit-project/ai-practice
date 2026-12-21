"""순차 실행(01 → … → 42 → 43·44)이 끝난 실행 사본의 utils/*.py 가 저장소(검증 커밋)의 utils 와 같은지 확인.

usage: python -X utf8 utils_runtime_check.py RUN_REPO_DIR GIT_REPO SHA [OUT.json]
줄바꿈(CRLF/LF)만 다른 것은 '내용 같음'으로 본다 (Windows 의 write_text 는 CRLF 로 쓴다).
"""
import json
import subprocess
import sys
from pathlib import Path

run_repo, git_repo, sha = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
names = subprocess.run(["git", "-C", git_repo, "ls-tree", "--name-only", f"{sha}:utils"],
                       capture_output=True, text=True, check=True).stdout.split()
res = {"sha": sha, "files": {}, "extra_files_in_run": []}
for n in names:
    if not n.endswith(".py"):
        continue
    ref = subprocess.run(["git", "-C", git_repo, "show", f"{sha}:utils/{n}"], capture_output=True, check=True).stdout
    p = run_repo / "utils" / n
    if not p.exists():
        res["files"][n] = "MISSING_IN_RUN"
        continue
    cur = p.read_bytes()
    if cur == ref:
        res["files"][n] = "IDENTICAL"
    elif cur.replace(b"\r\n", b"\n") == ref.replace(b"\r\n", b"\n"):
        res["files"][n] = "SAME_CONTENT_EOL_DIFFERS"
    else:
        res["files"][n] = "DIFFERENT"
for p in sorted((run_repo / "utils").glob("*.py")):
    if p.name not in names:
        res["extra_files_in_run"].append(p.name)
res["ok"] = all(v in ("IDENTICAL", "SAME_CONTENT_EOL_DIFFERS") for v in res["files"].values())
print(json.dumps(res, ensure_ascii=False, indent=1))
if len(sys.argv) > 4:
    Path(sys.argv[4]).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
