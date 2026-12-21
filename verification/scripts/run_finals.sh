#!/usr/bin/env bash
# 최종 검증 실행 (검증 대상 커밋을 인자로): bash run_finals.sh <SHA>
#  A단계(동시): final-gpu-seq (3.13, GPU, 순차) + final-cpu-ind (3.13, CUDA 숨김, 노트북마다 새 사본, 역순)
#  B단계(동시): final-314-seq (3.14, GPU, 순차) + reader-setup (새 git clone + setup.sh 로 설치한 환경, GPU, 역순)
#               reader-setup 환경은 tools/setup_reader.sh <SHA> 로 미리 만든다 (torch 는 setup.sh 의 cu128 명령으로 설치)
#  40번은 고정 포트(8765)를 쓰므로 동시 실행은 한쪽을 역순으로 돌려 겹치지 않게 한다.
set -u
SHA=$1
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
source $W/tools/venv_env.sh
export_to () { rm -rf "$1"; mkdir -p "$1"; (cd $W/repo && git archive "$SHA" | tar -x -C "$1"); }
runner () { (cd $W && $W/venv313/Scripts/python.exe $W/tools/run_notebooks.py "$@"); }

# ── A단계 ──
export_to $W/runs/final-gpu-seq/repo
export_to $W/runs/final-cpu-ind/src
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
RS=$W/runs/reader-setup
RHEAD=$(git -C $RS/repo rev-parse HEAD 2>/dev/null || echo none)
if [ "$RHEAD" != "$SHA" ]; then echo "reader-setup clone HEAD ($RHEAD) != $SHA — run tools/setup_reader.sh $SHA first"; exit 1; fi
echo "$RHEAD" > $RS/clone_head.txt
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py314
  runner --repo $W/runs/final-314-seq/repo --out $W/runs/final-314-seq/out --mode gpu --label final-314-seq --source-sha $SHA     > $W/runs/final-314-seq/console.log 2>&1 ) &
PB1=$!
# 독자가 가상환경을 활성화하고 Jupyter 를 연 상태를 흉내낸다 (PATH 앞에 venv/Scripts, VIRTUAL_ENV 설정)
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-reader
  export PATH="$RS/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RS/repo/venv)"
  rm -rf $RS/out
  runner --repo $RS/repo --reverse --out $RS/out --mode gpu --label reader-setup --source-sha $SHA     > $RS/console.log 2>&1 ) &
PB2=$!
wait $PB1 $PB2
echo "B done: py314 $(grep -c COMPLETED $W/runs/final-314-seq/console.log)/45, reader-setup $(grep -c COMPLETED $RS/console.log)/45"
