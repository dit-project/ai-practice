#!/usr/bin/env bash
# 09·40번 수정 커밋의 전체 회귀 실행: bash run_fix_20261221.sh <SHA>
#  결과는 runs/fix-20261221/regress-<SHA7>/ 아래에만 쓴다 — 이전 실행 폴더(runs/final-*, runs/delta-*, runs/mock-api*)는 건드리지 않는다.
#  다섯 환경 모두 45개 전체를 노트북마다 새 커널로 실행한다.
#    A단계(동시): gpu-seq (Python 3.13 · GPU · 순차)  +  cpu-ind (Python 3.13 · CUDA 숨김 · 노트북마다 새 사본 · 역순)
#    B단계(동시): py314 (Python 3.14 · GPU · 순차)    +  reader-cpu (setup.sh CPU 경로 환경 · 순차)
#    C단계      : reader-setup (setup.sh GPU 경로 환경 · 순차) — Hugging Face 익명 한도 때문에 다른 실행과 겹치지 않게 혼자 돌린다
#  40번은 이제 운영체제가 고른 포트를 쓰므로 동시에 도는 실행에서도 순서를 따로 떼지 않는다 (12-08 에는 고정 포트 때문에 떼어 돌렸다).
#  그 뒤: utils 보존(순차 실행 뒤·01번 재실행 뒤), 모의 API(정상 8개 + 28번 404·401·429), 정적 검사,
#         40번 서버 별도 시험(test_40_server.py), Docker 파일 검사, README 수치 확인
#  독자 환경: setup.sh·requirements-lock.txt 는 이전 검증 커밋과 같다. requirements.txt 에는 httpx 한 줄이 더해졌으므로
#            12-08 에 setup.sh 로 만든 가상환경에서 `pip install --dry-run -r requirements.txt` 로 더 설치될 것이 없는지 먼저 확인한다.
set -u
SHA=$1
S7=${SHA:0:7}
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
D=$W/runs/fix-20261221/regress-$S7
source $W/tools/venv_env.sh
PYX="$W/venv313/Scripts/python.exe -X utf8"
export_to () { rm -rf "$1"; mkdir -p "$1"; (cd $W/repo && git archive "$SHA" | tar -x -C "$1"); }
runner () { (cd $W && $W/venv313/Scripts/python.exe $W/tools/run_notebooks.py "$@"); }
[ -e "$D" ] && { echo "$D 가 이미 있다 — 덮어쓰지 않는다"; exit 1; }
mkdir -p $D
for f in setup.sh requirements-lock.txt; do
  a=$(git -C $W/repo rev-parse "b7d4fa1:$f"); b=$(git -C $W/repo rev-parse "$SHA:$f")
  [ "$a" = "$b" ] || { echo "$f 가 b7d4fa1 과 다르다 — 독자 환경 재설치 필요"; exit 1; }
done
git -C $W/repo show "$SHA:requirements.txt" > $D/requirements_at_sha.txt
for NAME in reader-setup reader-cpu; do
  RS=$W/runs/$NAME
  [ -e "$RS/repo-$S7" ] && { echo "$RS/repo-$S7 가 이미 있다"; exit 1; }
  # 이 가상환경에 새 requirements.txt 를 설치하면 무엇이 더 깔리는가 (PyPI 조회만, 설치하지 않는다)
  "$RS/repo/venv/Scripts/python.exe" -m pip install --dry-run --disable-pip-version-check -r $D/requirements_at_sha.txt \
     > $D/pip_dry_run_$NAME.txt 2>&1
  echo "exit=$?" >> $D/pip_dry_run_$NAME.txt
  git clone -q --no-hardlinks "$W/repo" "$RS/repo-$S7" && git -C "$RS/repo-$S7" checkout -q "$SHA"
  cp -p "$RS/repo/.env" "$RS/repo-$S7/.env"
  [ "$(git -C "$RS/repo-$S7" rev-parse HEAD)" = "$SHA" ] || { echo "clone HEAD mismatch"; exit 1; }
done
echo "pip dry-run: reader-setup [$(grep -c 'Would install' $D/pip_dry_run_reader-setup.txt)] reader-cpu [$(grep -c 'Would install' $D/pip_dry_run_reader-cpu.txt)] (0 = 더 설치될 것 없음)"

# ── A단계 ──
mkdir -p $D/gpu-seq $D/cpu-ind/work $D/py314 $D/reader-setup $D/reader-cpu
export_to $D/gpu-seq/repo
export_to $D/cpu-ind/src
export_to $D/py314/repo
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py313
  runner --repo $D/gpu-seq/repo --out $D/gpu-seq/out --mode gpu --label fix-gpu-seq --source-sha $SHA > $D/gpu-seq/console.log 2>&1 ) &
PA1=$!
( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-py313
  runner --repo $D/cpu-ind/work --independent-src $D/cpu-ind/src --reverse --out $D/cpu-ind/out --mode cpu --label fix-cpu-ind \
    --source-sha $SHA > $D/cpu-ind/console.log 2>&1 ) &
PA2=$!
wait $PA1 $PA2
echo "[$(date +%H:%M:%S)] A done: gpu-seq $(grep -c ' COMPLETED ' $D/gpu-seq/console.log)/45, cpu-ind $(grep -c ' COMPLETED ' $D/cpu-ind/console.log)/45"

# ── B단계 ──
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py314
  runner --repo $D/py314/repo --out $D/py314/out --mode gpu --label fix-py314 --source-sha $SHA > $D/py314/console.log 2>&1 ) &
PB1=$!
RC=$W/runs/reader-cpu
( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-reader-cpu
  export PATH="$RC/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RC/repo/venv)"
  runner --repo $RC/repo-$S7 --out $D/reader-cpu/out --mode cpu --label fix-reader-cpu --source-sha $SHA \
    > $D/reader-cpu/console.log 2>&1 ) &
PB2=$!
wait $PB1 $PB2
echo "[$(date +%H:%M:%S)] B done: py314 $(grep -c ' COMPLETED ' $D/py314/console.log)/45, reader-cpu $(grep -c ' COMPLETED ' $D/reader-cpu/console.log)/45"

# ── C단계 ──
RS=$W/runs/reader-setup
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-reader
  export PATH="$RS/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RS/repo/venv)"
  runner --repo $RS/repo-$S7 --out $D/reader-setup/out --mode gpu --label fix-reader-setup --source-sha $SHA \
    > $D/reader-setup/console.log 2>&1 )
echo "[$(date +%H:%M:%S)] C done: reader-setup $(grep -c ' COMPLETED ' $D/reader-setup/console.log)/45"

# ── utils 보존: 순차 실행 직후, 01번만 다시 실행한 뒤 ──
$PYX $W/tools/utils_runtime_check.py $D/gpu-seq/repo $W/repo $SHA $D/utils_after_sequence.json > /dev/null
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py313
  runner --repo $D/gpu-seq/repo --out $D/gpu-rerun01/out --mode gpu --label fix-gpu-rerun01 --source-sha $SHA --only 01 \
    > $D/gpu-rerun01.console.log 2>&1 )
$PYX $W/tools/utils_runtime_check.py $D/gpu-seq/repo $W/repo $SHA $D/utils_after_rerun01.json > /dev/null
echo "[$(date +%H:%M:%S)] utils check written"

# ── 모의 API (로컬 모의 서버 — 실제 LLM 아님, 과금 없음) ──
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py313
  PORT=8799
  (cd $W/tools && $W/venv313/Scripts/python.exe -m uvicorn mock_openai:app --host 127.0.0.1 --port $PORT --log-level warning > $D/mock_server.log 2>&1) &
  SRV=$!
  for i in $(seq 1 60); do curl -s "http://127.0.0.1:$PORT/v1/models" > /dev/null && break; sleep 0.5; done
  export LLM_BASE_URL="http://127.0.0.1:$PORT/v1" LLM_API_KEY=local LLM_MODEL=mock-ok
  R=$D/mock-api; mkdir -p $R/repo
  (cd $W/repo && git archive "$SHA" | tar -x -C $R/repo)
  curl -s "http://127.0.0.1:$PORT/stats" > $R/stats_before.json
  for N in 25 28 29 35 37 39 43 44; do
    (cd $W && $W/venv313/Scripts/python.exe tools/run_notebooks.py --repo $R/repo --out $R/out --mode gpu --label fix-mock-api-ok --source-sha $SHA --only $N >> $R/console.log 2>&1)
    curl -s "http://127.0.0.1:$PORT/stats" > $R/stats_after_$N.json
  done
  for CASE in 404 401 429; do
    RR=$D/mock-api-$CASE; mkdir -p $RR/repo
    (cd $W/repo && git archive "$SHA" | tar -x -C $RR/repo)
    case $CASE in
      404) export LLM_MODEL=mock-404 LLM_API_KEY=local ;;
      401) export LLM_MODEL=mock-ok LLM_API_KEY=bad-key ;;
      429) export LLM_MODEL=mock-429-once LLM_API_KEY=local ;;
    esac
    (cd $W && $W/venv313/Scripts/python.exe tools/run_notebooks.py --repo $RR/repo --out $RR/out --mode gpu --label fix-mock-api-$CASE --source-sha $SHA \
       --only 28 > $RR/console.log 2>&1)
  done
  curl -s "http://127.0.0.1:$PORT/stats" > $R/server_stats_all.json
  kill $SRV 2>/dev/null; sleep 1
  for P in $(netstat -ano | grep -E "127\.0\.0\.1:$PORT .*LISTENING" | awk '{print $NF}' | sort -u); do taskkill //PID $P //F > /dev/null 2>&1; done
  echo "[$(date +%H:%M:%S)] mock done: ok $(grep -c COMPLETED $R/console.log)/8; 404 $(grep -c COMPLETED $D/mock-api-404/console.log); 401 $(grep -c COMPLETED $D/mock-api-401/console.log); 429 $(grep -c COMPLETED $D/mock-api-429/console.log)" )

# ── 정적 검사 · 40번 서버 별도 시험 · Docker 파일 · README 수치 ──
export_to $W/runs/_export_$S7
(cd $W && $PYX -I tools/static_validate.py runs/_export_$S7 $D/static_validation.json > $D/static_validation.log 2>&1)
(cd $W && PYTHONIOENCODING=utf-8 $PYX tools/test_40_server.py runs/_export_$S7 $D/server40_tests.json > $D/server40_tests.log 2>&1)
(cd $W && $PYX -I tools/docker_files_check.py $D/gpu-seq/repo $D/docker_files_check.json > $D/docker_files_check.log 2>&1)
(cd $W && $PYX -I tools/readme_claims_check.py runs/_export_$S7/README.md $D/gpu-seq/out/executed $D/readme_claims.json > $D/readme_claims.log 2>&1)
echo "[$(date +%H:%M:%S)] static done"
echo "server40: $(tail -n 1 $D/server40_tests.log | cut -c1-200)"
echo "ALL DONE"
