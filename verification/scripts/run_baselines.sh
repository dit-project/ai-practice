#!/usr/bin/env bash
# 기준선(0f70d85) 재실행: GPU 순차 → CPU 순차(CUDA_VISIBLE_DEVICES=-1)
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
source $W/tools/venv_env.sh
for MODE in gpu cpu; do
  R=$W/runs/baseline-$MODE-seq
  rm -rf $R; mkdir -p $R/repo
  (cd ${VR_GIT:-.} && git archive 0f70d85 | tar -x -C $R/repo)
  if [ "$MODE" = cpu ]; then export CUDA_VISIBLE_DEVICES=-1; else unset CUDA_VISIBLE_DEVICES; fi
  (cd $W && python.exe $W/tools/run_notebooks.py --repo $R/repo --out $R/out --mode $MODE --label baseline-$MODE-seq \
      --source-sha 0f70d85bea644765cfc8cc179a6bf4babeb79a66 > $R/console.log 2>&1)
  echo "$MODE done: $(grep -c COMPLETED $R/console.log) completed, $(grep -c -E ' (ERROR|TIMEOUT|DEAD_KERNEL|RUNNER_ERROR) ' $R/console.log) failed"
done
