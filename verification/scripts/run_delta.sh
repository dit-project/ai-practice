#!/usr/bin/env bash
# 설명글·주석만 바뀐 소스의 재실행: bash run_delta.sh <SHA> "<바뀐 노트북 번호, 쉼표>"
#  - 기존 실행 폴더(runs/final-*, runs/mock-api*, runs/reader-*/out)는 건드리지 않는다 — 결과는 runs/delta-<SHA7>/ 아래에만 쓴다
#  - gpu-seq      : Python 3.13 · GPU · 45개 전체 순차 (새 커널)
#  - cpu-ind      : Python 3.13 · CUDA 숨김 · 바뀐 노트북만, 노트북마다 새 사본
#  - py314        : Python 3.14 · GPU · 바뀐 노트북만
#  - reader-setup : setup.sh GPU 경로 환경(최신 패키지) · 바뀐 노트북만
#  - reader-cpu   : setup.sh CPU 경로 환경(최신 패키지) · 바뀐 노트북만
#  - 그 뒤: utils 동등성(순차 실행 뒤, 01번 재실행 뒤), 모의 API(정상 8개 + 28번 404·401·429), 정적 검사, 독립 시험
#  GPU 를 쓰는 실행은 겹치지 않게 차례로 돌린다. 독자 환경은 setup.sh·requirements 가 b7d4fa1 과 같은 blob 일 때만 그때의 가상환경을 쓴다.
set -u
SHA=$1
ONLY=$2
S7=${SHA:0:7}
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
D=$W/runs/delta-$S7
source $W/tools/venv_env.sh
PYX="$W/venv313/Scripts/python.exe -X utf8"
export_to () { rm -rf "$1"; mkdir -p "$1"; (cd $W/repo && git archive "$SHA" | tar -x -C "$1"); }
runner () { (cd $W && $W/venv313/Scripts/python.exe $W/tools/run_notebooks.py "$@"); }
[ -e "$D" ] && { echo "$D 가 이미 있다 — 덮어쓰지 않는다"; exit 1; }
mkdir -p $D
for f in setup.sh requirements.txt requirements-lock.txt; do
  a=$(git -C $W/repo rev-parse "b7d4fa1:$f"); b=$(git -C $W/repo rev-parse "$SHA:$f")
  [ "$a" = "$b" ] || { echo "$f 가 b7d4fa1 과 다르다 — 독자 환경 재설치 필요"; exit 1; }
done
for RS in $W/runs/reader-setup $W/runs/reader-cpu; do
  [ -e "$RS/repo-$S7" ] && { echo "$RS/repo-$S7 가 이미 있다"; exit 1; }
  git clone -q --no-hardlinks "$W/repo" "$RS/repo-$S7" && git -C "$RS/repo-$S7" checkout -q "$SHA"
  cp -p "$RS/repo/.env" "$RS/repo-$S7/.env"
  [ "$(git -C "$RS/repo-$S7" rev-parse HEAD)" = "$SHA" ] || { echo "clone HEAD mismatch"; exit 1; }
done

# ── 1) GPU 전체 순차 + (동시에) CUDA 를 숨긴 두 환경을 차례로 ──
mkdir -p $D/gpu-seq $D/cpu-ind/work $D/py314 $D/reader-setup $D/reader-cpu
export_to $D/gpu-seq/repo
export_to $D/cpu-ind/src
export_to $D/py314/repo
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py313
  runner --repo $D/gpu-seq/repo --out $D/gpu-seq/out --mode gpu --label delta-gpu-seq --source-sha $SHA > $D/gpu-seq/console.log 2>&1 ) &
PG=$!
( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-py313
  runner --repo $D/cpu-ind/work --independent-src $D/cpu-ind/src --out $D/cpu-ind/out --mode cpu --label delta-cpu-ind \
    --source-sha $SHA --only $ONLY > $D/cpu-ind/console.log 2>&1 )
echo "cpu-ind done: $(grep -c ' COMPLETED ' $D/cpu-ind/console.log)"
RC=$W/runs/reader-cpu
( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-reader-cpu
  export PATH="$RC/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RC/repo/venv)"
  runner --repo $RC/repo-$S7 --out $D/reader-cpu/out --mode cpu --label delta-reader-cpu --source-sha $SHA --only $ONLY \
    > $D/reader-cpu/console.log 2>&1 )
echo "reader-cpu done: $(grep -c ' COMPLETED ' $D/reader-cpu/console.log)"
wait $PG
echo "gpu-seq done: $(grep -c ' COMPLETED ' $D/gpu-seq/console.log)/45"

# ── 2) GPU 를 쓰는 나머지 두 환경 (차례로) ──
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py314
  runner --repo $D/py314/repo --out $D/py314/out --mode gpu --label delta-py314 --source-sha $SHA --only $ONLY > $D/py314/console.log 2>&1 )
echo "py314 done: $(grep -c ' COMPLETED ' $D/py314/console.log)"
RS=$W/runs/reader-setup
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-reader
  export PATH="$RS/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RS/repo/venv)"
  runner --repo $RS/repo-$S7 --out $D/reader-setup/out --mode gpu --label delta-reader-setup --source-sha $SHA --only $ONLY \
    > $D/reader-setup/console.log 2>&1 )
echo "reader-setup done: $(grep -c ' COMPLETED ' $D/reader-setup/console.log)"

# ── 3) utils 동등성: 순차 실행 직후, 01번만 다시 실행한 뒤 ──
$PYX $W/tools/utils_runtime_check.py $D/gpu-seq/repo $W/repo $SHA $D/utils_after_sequence.json > /dev/null
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py313
  runner --repo $D/gpu-seq/repo --out $D/gpu-rerun01/out --mode gpu --label delta-gpu-rerun01 --source-sha $SHA --only 01 \
    > $D/gpu-rerun01.console.log 2>&1 )
$PYX $W/tools/utils_runtime_check.py $D/gpu-seq/repo $W/repo $SHA $D/utils_after_rerun01.json > /dev/null
echo "utils check written"

# ── 4) 모의 API (로컬 모의 서버 — 실제 LLM 아님) ──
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
    (cd $W && $W/venv313/Scripts/python.exe tools/run_notebooks.py --repo $R/repo --out $R/out --mode gpu --label delta-mock-api-ok --source-sha $SHA --only $N >> $R/console.log 2>&1)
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
    (cd $W && $W/venv313/Scripts/python.exe tools/run_notebooks.py --repo $RR/repo --out $RR/out --mode gpu --label delta-mock-api-$CASE --source-sha $SHA \
       --only 28 > $RR/console.log 2>&1)
  done
  curl -s "http://127.0.0.1:$PORT/stats" > $R/server_stats_all.json
  kill $SRV 2>/dev/null; sleep 1
  for P in $(netstat -ano | grep -E "127\.0\.0\.1:$PORT .*LISTENING" | awk '{print $NF}' | sort -u); do taskkill //PID $P //F > /dev/null 2>&1; done
  echo "mock done: ok $(grep -c COMPLETED $R/console.log)/8; 404 $(grep -c COMPLETED $D/mock-api-404/console.log); 401 $(grep -c COMPLETED $D/mock-api-401/console.log); 429 $(grep -c COMPLETED $D/mock-api-429/console.log)" )

# ── 5) 정적 검사 · 독립 시험 (검증 커밋의 내보낸 사본) ──
export_to $W/runs/_export_$S7
(cd $W && $PYX -I tools/static_validate.py runs/_export_$S7 $D/static_validation.json > $D/static_validation.log 2>&1)
(cd $W && API_BASELINE_REPO=runs/_export_b7d4fa1 $PYX tools/independent_tests.py runs/_export_$S7 $D/independent_tests.json pkg/git_baseline > $D/independent_tests.log 2>&1)
echo "static + independent done: $(tail -n 1 $D/independent_tests.log | cut -c1-200)"
echo "ALL DONE"
