#!/usr/bin/env bash
# 독자 경로 재현 (NVIDIA GPU 가 없는 PC — setup.sh 의 CPU 분기): 새 clone → README·책 순서대로 setup.sh (가상환경 생성 → 활성화 후 설치 → 한 번 더 실행해 재실행 안정성 확인)
#  - PATH 는 독자 PC 와 비슷하게: python.org 형 Python(3.13.17) + Git Bash + Windows 시스템 + WindowsApps(Store 별칭)
#  - pip 캐시: 기본은 작업 폴더의 빈 캐시(독자처럼 처음부터 내려받음). KEEP_PIP_CACHE=1 이면 이전 캐시를 그대로 쓴다
#    (설치할 버전은 캐시와 상관없이 PyPI·PyTorch 색인에서 정해진다)
#  - 설치 뒤 requirements.txt 의 모든 패키지와 PyTorch 를 import 해 본다
#  - 끝나면 이 venv 를 커널 ai-release-reader 로 등록
set -u
SHA=$1
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
R=$W/runs/reader-cpu
rm -rf "$R"; mkdir -p "$R"
WA=$(cygpath -u "$LOCALAPPDATA")/Microsoft/WindowsApps
READER_PATH="$W/py313:/usr/bin:/mingw64/bin:/c/Windows:$WA"   # GPU 없는 PC 흉내: nvidia-smi 가 있는 System32 를 PATH 에서 뺀다
export PIP_CACHE_DIR="$(cygpath -m "$W")/cache/pip-reader-cpu"
if [ "${KEEP_PIP_CACHE:-0}" != "1" ]; then rm -rf "$PIP_CACHE_DIR"; fi
run_env() {
  env -i HOME="${HOME:-}" TEMP="${TEMP:-}" TMP="${TMP:-}" SYSTEMROOT="${SYSTEMROOT:-}" WINDIR="${WINDIR:-}" \
      LOCALAPPDATA="${LOCALAPPDATA:-}" APPDATA="${APPDATA:-}" USERPROFILE="${USERPROFILE:-}" \
      PROGRAMDATA="${ProgramData:-${PROGRAMDATA:-}}" COMSPEC="${COMSPEC:-}" PATHEXT="${PATHEXT:-}" USERNAME="${USERNAME:-}" \
      PIP_CACHE_DIR="$PIP_CACHE_DIR" PATH="$READER_PATH" "$@"
}
cd "$R"
git clone -q --branch release/publication-final-20261208 ${VR_GIT:-.} repo
cd repo
git checkout -q "$SHA"
echo "clone: $(git log -1 --format='%H %s')" > "$R/setup_summary.txt"
echo "pip cache: $([ "${KEEP_PIP_CACHE:-0}" = "1" ] && echo 'reused' || echo 'empty (fresh download)')" >> "$R/setup_summary.txt"
echo "nvidia-smi: $(run_env bash -c 'command -v nvidia-smi' | sed -E 's#/c/Users/[^/]+#/c/Users/<user>#')" >> "$R/setup_summary.txt"
echo "python3 on reader PATH: $(run_env bash -c 'command -v python3' | sed -E 's#/c/Users/[^/]+#/c/Users/<user>#') (Store 별칭 여부 확인용)" >> "$R/setup_summary.txt"
T0=$(date +%s)
run_env bash setup.sh > "$R/setup_pass1.log" 2>&1; echo "pass1 exit=$?" >> "$R/setup_summary.txt"
run_env bash -c 'source venv/Scripts/activate && bash setup.sh' > "$R/setup_pass2.log" 2>&1; echo "pass2 exit=$?" >> "$R/setup_summary.txt"
T1=$(date +%s)
echo "setup seconds (pass1+pass2): $((T1-T0))" >> "$R/setup_summary.txt"
# 재실행 안정성: 같은 명령을 한 번 더 — 이미 설치된 PyTorch 를 다시 받지 않고 끝까지 가야 한다
run_env bash -c 'source venv/Scripts/activate && bash setup.sh' > "$R/setup_pass3.log" 2>&1; echo "pass3 (rerun) exit=$?" >> "$R/setup_summary.txt"
grep -a -c "이미 설치됨: torch" "$R/setup_pass3.log" | sed 's/^/pass3 torch already-installed lines: /' >> "$R/setup_summary.txt"
"$W/venv313/Scripts/python.exe" -X utf8 -c "
import sys
for n in ('setup_pass1.log', 'setup_pass2.log', 'setup_pass3.log'):
    b = open(r'$(cygpath -m "$R")/' + n, 'rb').read()
    try:
        b.decode('utf-8'); print(n, 'utf-8 OK')
    except UnicodeDecodeError as e:
        print(n, 'NOT utf-8', e)
" >> "$R/setup_summary.txt" 2>&1
venv/Scripts/python.exe -c "import sys, torch; print('python', sys.version.split()[0]); print('torch', torch.__version__, 'cuda', torch.version.cuda, 'available', torch.cuda.is_available())" >> "$R/setup_summary.txt" 2>&1
# 설치 후 import 검증 (requirements.txt 의 모든 항목 + PyTorch)
venv/Scripts/python.exe -X utf8 - > "$R/import_check.json" 2>> "$R/setup_summary.txt" <<'PYEOF'
import importlib, importlib.metadata as md, json
pairs = [("numpy", "numpy"), ("matplotlib", "matplotlib"), ("pandas", "pandas"), ("scipy", "scipy"),
         ("scikit-learn", "sklearn"), ("jupyter", "jupyter_core"), ("notebook", "notebook"), ("ipykernel", "ipykernel"),
         ("ipywidgets", "ipywidgets"), ("gymnasium", "gymnasium"), ("transformers", "transformers"), ("openai", "openai"),
         ("sentence-transformers", "sentence_transformers"), ("chromadb", "chromadb"), ("peft", "peft"),
         ("accelerate", "accelerate"), ("fastapi", "fastapi"), ("uvicorn", "uvicorn"), ("requests", "requests"),
         ("tqdm", "tqdm"), ("python-dotenv", "dotenv"), ("torch", "torch"), ("torchvision", "torchvision"),
         ("torchaudio", "torchaudio")]
res = {}
for dist, mod in pairs:
    try:
        importlib.import_module(mod)
        res[dist] = {"import": mod, "ok": True, "version": md.version(dist)}
    except Exception as e:
        res[dist] = {"import": mod, "ok": False, "error": repr(e)[:200]}
print(json.dumps({"ok": sum(v["ok"] for v in res.values()), "total": len(res), "packages": res}, ensure_ascii=False, indent=1))
PYEOF
"$W/venv313/Scripts/python.exe" -c "import json; d = json.load(open(r'$(cygpath -m "$R")/import_check.json', encoding='utf-8')); print('imports ok', d['ok'], '/', d['total'])" >> "$R/setup_summary.txt" 2>&1
venv/Scripts/python.exe -m pip freeze > "$R/freeze_reader.txt" 2>/dev/null
ls -la .env data outputs >> "$R/setup_summary.txt" 2>&1
venv/Scripts/python.exe -m ipykernel install --user --name ai-release-reader-cpu --display-name "ai-release-reader-cpu" >> "$R/setup_summary.txt" 2>&1
echo "kernel registered" >> "$R/setup_summary.txt"
echo DONE >> "$R/setup_summary.txt"
