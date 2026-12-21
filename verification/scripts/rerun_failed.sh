#!/usr/bin/env bash
# 전수 실행 뒤, 마지막 실행이 COMPLETED 가 아닌 노트북만 같은 환경·같은 커밋으로 다시 실행한다 (외부 서비스 한도 등 일시적 실패용)
# usage: bash rerun_failed.sh <SHA>
#   결과는 같은 out 폴더의 results.jsonl 에 이어 붙는다 — 판정은 마지막 행, 앞 시도는 기록으로 남는다
set -u
SHA=$1
S7=${SHA:0:7}
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
source $W/tools/venv_env.sh
runner () { (cd $W && $W/venv313/Scripts/python.exe $W/tools/run_notebooks.py "$@"); }
failed () {   # <results.jsonl> → 마지막 행이 COMPLETED 가 아닌 번호들 (쉼표)
  $W/venv313/Scripts/python.exe -X utf8 -c "
import json, sys
last = {}
for l in open(sys.argv[1], encoding='utf-8'):
    if l.strip():
        r = json.loads(l); last[r['number']] = r
print(','.join(n for n, r in sorted(last.items()) if r['status'] != 'COMPLETED'))
" "$1"
}
for ENVK in final-gpu-seq final-cpu-ind final-314-seq reader-setup reader-cpu; do
  OUT=$W/runs/$ENVK/out
  [ -f $OUT/results.jsonl ] || continue
  F=$(failed $OUT/results.jsonl)
  [ -z "$F" ] && { echo "$ENVK: 실패 없음"; continue; }
  echo "$ENVK: 다시 실행 $F"
  case $ENVK in
    final-gpu-seq) ( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py313
                     runner --repo $W/runs/final-gpu-seq/repo --out $OUT --mode gpu --label final-gpu-seq --source-sha $SHA --only $F >> $W/runs/$ENVK/console.log 2>&1 ) ;;
    final-cpu-ind) ( export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-py313
                     runner --repo $W/runs/final-cpu-ind/work --independent-src $W/runs/final-cpu-ind/src --out $OUT --mode cpu --label final-cpu-ind \
                       --source-sha $SHA --only $F >> $W/runs/$ENVK/console.log 2>&1 ) ;;
    final-314-seq) ( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py314
                     runner --repo $W/runs/final-314-seq/repo --out $OUT --mode gpu --label final-314-seq --source-sha $SHA --only $F >> $W/runs/$ENVK/console.log 2>&1 ) ;;
    reader-setup)  ( RS=$W/runs/reader-setup; unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-reader
                     export PATH="$RS/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RS/repo/venv)"
                     runner --repo $RS/repo-$S7 --out $OUT --mode gpu --label reader-setup --source-sha $SHA --only $F >> $RS/console.log 2>&1 ) ;;
    reader-cpu)    ( RC=$W/runs/reader-cpu; export CUDA_VISIBLE_DEVICES=-1; export VR_KERNEL=ai-release-reader-cpu
                     export PATH="$RC/repo/venv/Scripts:$PATH"; export VIRTUAL_ENV="$(cygpath -w $RC/repo/venv)"
                     runner --repo $RC/repo-$S7 --out $OUT --mode cpu --label reader-cpu --source-sha $SHA --only $F >> $RC/console.log 2>&1 ) ;;
  esac
  echo "$ENVK: 다시 실행 뒤 남은 실패: $(failed $OUT/results.jsonl)"
done
