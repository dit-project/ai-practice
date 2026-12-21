#!/usr/bin/env bash
# 최종 실행 뒤 추가 시험: bash post_finals.sh <SHA>
#  1) final-gpu-seq 사본: 순차 실행(01→…→44) 직후 utils 동등성 확인
#  2) 같은 사본에서 01번만 다시 실행(42번 뒤 01번 재실행) → utils 동등성 다시 확인
#  3) 로컬 모의 서버 시험을 검증 커밋으로 다시 (노트북별 호출 계수 저장)
set -u
SHA=$1
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
source $W/tools/venv_env.sh
PYX="$W/venv313/Scripts/python.exe -X utf8"
R=$W/runs/final-gpu-seq/repo
mkdir -p $W/evidence
$PYX $W/tools/utils_runtime_check.py $R $W/repo $SHA $W/evidence/utils_after_sequence.json > /dev/null
( unset CUDA_VISIBLE_DEVICES; export VR_KERNEL=ai-release-py313
  rm -rf $W/runs/final-gpu-rerun01; mkdir -p $W/runs/final-gpu-rerun01
  cd $W && $PYX tools/run_notebooks.py --repo $R --out $W/runs/final-gpu-rerun01/out --mode gpu --label final-gpu-rerun01 \
    --source-sha $SHA --only 01 > $W/runs/final-gpu-rerun01/console.log 2>&1 )
$PYX $W/tools/utils_runtime_check.py $R $W/repo $SHA $W/evidence/utils_after_rerun01.json > /dev/null
$PYX -c "
import json
a = json.load(open(r'$W/evidence/utils_after_sequence.json'.replace('/c/','C:/'), encoding='utf-8'))
b = json.load(open(r'$W/evidence/utils_after_rerun01.json'.replace('/c/','C:/'), encoding='utf-8'))
json.dump({'after_sequence_01_to_44': a, 'after_rerun_01_after_42': b}, open(r'$W/evidence/utils_runtime_check.json'.replace('/c/','C:/'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('utils after sequence ok=', a['ok'], '| after rerun01 ok=', b['ok'])
"
grep -E "COMPLETED|FAILED" $W/runs/final-gpu-rerun01/console.log
bash $W/tools/run_mock_api.sh $SHA
