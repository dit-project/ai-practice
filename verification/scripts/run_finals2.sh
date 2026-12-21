#!/usr/bin/env bash
# 최종 커밋 전수 실행: bash run_finals2.sh <SHA>
#  A단계(동시): final-gpu-seq (3.13, GPU, 순차) + final-cpu-ind (3.13, CUDA 숨김, 노트북마다 새 사본, 역순)
#  B단계(동시): final-314-seq (3.14, GPU, 순차) + reader-setup (새 clone + setup.sh GPU 경로 = PyTorch cu128, 역순)
#               + reader-cpu (새 clone + setup.sh CPU 경로 = PyTorch cpu 색인, 40번 제외 순차) → 끝난 뒤 reader-cpu 의 40번만
#  reader-setup·reader-cpu 환경은 tools/setup_reader.sh·setup_reader_cpu.sh <SHA> 로 미리 만든다.
#  40번은 고정 포트(8765)를 쓰므로 동시에 두 실행이 40번에 들어가지 않게 순서를 나눈다.
set -u
SHA=$1
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
source $W/tools/venv_env.sh
export_to () { rm -rf "$1"; mkdir -p "$1"; (cd $W/repo && git archive "$SHA" | tar -x -C "$1"); }
runner () { (cd $W && $W/venv313/Scripts/python.exe $W/tools/run_notebooks.py "$@"); }
ALL_BUT_40="00,01,02,03,04,05,06,07,08,09,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,41,42,43,44"

# 준비 확인: 두 독자 환경의 clone 이 검증 커밋인지
for RS in $W/runs/reader-setup $W/runs/reader-cpu; do
  H=$(git -C $RS/repo rev-parse HEAD 2>/dev/null || echo none)
  if [ "$H" != "$SHA" ]; then echo "$RS clone HEAD ($H) != $SHA"; exit 1; fi
  echo "$H" > $RS/clone_head.txt
done

# ── A단계 ──
export_to $W/runs/final-gpu-seq/repo
export_to $W/runs/final-cpu-ind/src
rm -rf $W/runs/final-gpu-seq/out $W/runs/final-cpu-ind/out $W/runs/final-cpu-ind/work
mkdir -p $W/runs/final-cpu-ind/work
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py313
  runner --repo $W/runs/final-gpu-seq/repo --out $W/runs/final-gpu-seq/out --mode gpu --label final-gpu-seq --source-sha $SHA \
    > $W/runs/final-gpu-seq/console.log 2>&1 ) &
PA1=$!
( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-py313
  runner --repo $W/runs/final-cpu-ind/work --independent-src $W/runs/final-cpu-ind/src --reverse --out $W/runs/final-cpu-ind/out \
    --mode cpu --label final-cpu-ind --source-sha $SHA > $W/runs/final-cpu-ind/console.log 2>&1 ) &
PA2=$!
wait $PA1 $PA2
echo "A done: gpu $(grep -c COMPLETED $W/runs/final-gpu-seq/console.log)/45, cpu-ind $(grep -c COMPLETED $W/runs/final-cpu-ind/console.log)/45"

# ── B단계 ──
export_to $W/runs/final-314-seq/repo
rm -rf $W/runs/final-314-seq/out
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py314
  runner --repo $W/runs/final-314-seq/repo --out $W/runs/final-314-seq/out --mode gpu --label final-314-seq --source-sha $SHA \
    > $W/runs/final-314-seq/console.log 2>&1 ) &
PB1=$!
# 독자가 가상환경을 활성화하고 Jupyter 를 연 상태를 흉내낸다 (PATH 앞에 venv/Scripts, VIRTUAL_ENV 설정)
RS=$W/runs/reader-setup
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-reader
  export PATH="$RS/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RS/repo/venv)"
  rm -rf $RS/out
  runner --repo $RS/repo --reverse --out $RS/out --mode gpu --label reader-setup --source-sha $SHA \
    > $RS/console.log 2>&1 ) &
PB2=$!
RC=$W/runs/reader-cpu
( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-reader-cpu
  export PATH="$RC/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RC/repo/venv)"
  rm -rf $RC/out
  runner --repo $RC/repo --out $RC/out --mode cpu --label reader-cpu --source-sha $SHA --only $ALL_BUT_40 \
    > $RC/console.log 2>&1 ) &
PB3=$!
wait $PB1 $PB2 $PB3
( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-reader-cpu
  export PATH="$RC/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RC/repo/venv)"
  runner --repo $RC/repo --out $RC/out --mode cpu --label reader-cpu --source-sha $SHA --only 40 >> $RC/console.log 2>&1 )
echo "B done: py314 $(grep -c COMPLETED $W/runs/final-314-seq/console.log)/45, reader-setup $(grep -c COMPLETED $RS/console.log)/45, reader-cpu $(grep -c COMPLETED $RC/console.log)/45"
