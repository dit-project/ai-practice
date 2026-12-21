#!/usr/bin/env bash
# 최종 소스 후보 전수 실행 (API 모델 변경 커밋): bash run_finals3.sh <SHA>
#  A단계(동시): final-gpu-seq (3.13, GPU, 순차) + final-cpu-ind (3.13, CUDA 숨김, 노트북마다 새 사본, 역순)
#  B단계(동시): final-314-seq (3.14, GPU, 순차) + reader-setup (setup.sh GPU 경로 환경, 역순)
#               + reader-cpu (setup.sh CPU 경로 환경, 40번 제외 순차) → 끝난 뒤 reader-cpu 의 40번만
#  독자 환경: setup.sh·requirements*.txt 가 이전 검증 커밋(b7d4fa1)과 같은 blob 이므로 그때 setup.sh 로 만든 가상환경을
#  그대로 쓰고, 노트북은 검증 커밋의 새 clone 에서 실행한다 (setup.sh 가 만든 빈 .env 도 같이 둔다).
set -u
SHA=$1
S7=${SHA:0:7}
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
source $W/tools/venv_env.sh
export_to () { rm -rf "$1"; mkdir -p "$1"; (cd $W/repo && git archive "$SHA" | tar -x -C "$1"); }
runner () { (cd $W && $W/venv313/Scripts/python.exe $W/tools/run_notebooks.py "$@"); }
ALL_BUT_40="00,01,02,03,04,05,06,07,08,09,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,41,42,43,44"

# 설치 파일이 이전 검증 커밋과 같은지 (같지 않으면 독자 환경을 다시 만들어야 한다)
for f in setup.sh requirements.txt requirements-lock.txt; do
  a=$(git -C $W/repo rev-parse "b7d4fa1:$f"); b=$(git -C $W/repo rev-parse "$SHA:$f")
  [ "$a" = "$b" ] || { echo "$f 가 b7d4fa1 과 다르다 — 독자 환경 재설치 필요"; exit 1; }
done
for RS in $W/runs/reader-setup $W/runs/reader-cpu; do
  rm -rf "$RS/repo-$S7"
  git clone -q --no-hardlinks "$W/repo" "$RS/repo-$S7" && git -C "$RS/repo-$S7" checkout -q "$SHA"
  cp -p "$RS/repo/.env" "$RS/repo-$S7/.env"
  echo "$(git -C "$RS/repo-$S7" rev-parse HEAD)" > "$RS/clone_head.txt"
  [ "$(cat "$RS/clone_head.txt")" = "$SHA" ] || { echo "clone HEAD mismatch"; exit 1; }
done

# ── A단계 ──
mkdir -p $W/runs/final-gpu-seq $W/runs/final-cpu-ind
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
echo "A done: gpu $(grep -c ' COMPLETED ' $W/runs/final-gpu-seq/console.log)/45, cpu-ind $(grep -c ' COMPLETED ' $W/runs/final-cpu-ind/console.log)/45"

# ── B단계 ──
mkdir -p $W/runs/final-314-seq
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
  runner --repo $RS/repo-$S7 --reverse --out $RS/out --mode gpu --label reader-setup --source-sha $SHA \
    > $RS/console.log 2>&1 ) &
PB2=$!
RC=$W/runs/reader-cpu
( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-reader-cpu
  export PATH="$RC/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RC/repo/venv)"
  rm -rf $RC/out
  runner --repo $RC/repo-$S7 --out $RC/out --mode cpu --label reader-cpu --source-sha $SHA --only $ALL_BUT_40 \
    > $RC/console.log 2>&1 ) &
PB3=$!
wait $PB1 $PB2 $PB3
( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-reader-cpu
  export PATH="$RC/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RC/repo/venv)"
  runner --repo $RC/repo-$S7 --out $RC/out --mode cpu --label reader-cpu --source-sha $SHA --only 40 >> $RC/console.log 2>&1 )
echo "B done: py314 $(grep -c ' COMPLETED ' $W/runs/final-314-seq/console.log)/45, reader-setup $(grep -c ' COMPLETED ' $RS/console.log)/45, reader-cpu $(grep -c ' COMPLETED ' $RC/console.log)/45"
