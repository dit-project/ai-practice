#!/usr/bin/env bash
# 로컬 OpenAI 호환 서버(LLM_BASE_URL) 경로 시험 — '모의' 서버(mock_openai.py) 사용. 실제 LLM 아님.
#  M1: API 노트북 8개(25·28·29·35·37·39·43·44)를 정상 응답(mock-ok)으로 실행
#  M2: 28번 오류 경로 — 404(mock-404), 401(bad-key), 429 1회 후 재시도(mock-429-once)
set -u
SHA=$1
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
source $W/tools/venv_env.sh
unset CUDA_VISIBLE_DEVICES
export VR_KERNEL=ai-release-py313
PORT=8799
(cd $W/tools && $W/venv313/Scripts/python.exe -m uvicorn mock_openai:app --host 127.0.0.1 --port $PORT --log-level warning > $W/runs/mock_server.log 2>&1) &
SRV=$!
for i in $(seq 1 60); do curl -s "http://127.0.0.1:$PORT/v1/models" > /dev/null && break; sleep 0.5; done
export LLM_BASE_URL="http://127.0.0.1:$PORT/v1" LLM_API_KEY=local LLM_MODEL=mock-ok
R=$W/runs/mock-api; rm -rf $R; mkdir -p $R/repo
(cd $W/repo && git archive "$SHA" | tar -x -C $R/repo)
# 노트북마다 따로 실행하고 서버 계수를 저장한다 (노트북별 호출 수·프롬프트 길이 → 실제 API 비용 추정용)
curl -s "http://127.0.0.1:$PORT/stats" > $R/stats_before.json
for N in 25 28 29 35 37 39 43 44; do
  (cd $W && $W/venv313/Scripts/python.exe tools/run_notebooks.py --repo $R/repo --out $R/out --mode gpu --label mock-api-ok --source-sha $SHA --only $N >> $R/console.log 2>&1)
  curl -s "http://127.0.0.1:$PORT/stats" > $R/stats_after_$N.json
done
curl -s "http://127.0.0.1:$PORT/stats" > $R/server_stats_ok.json
for CASE in 404 401 429; do
  RR=$W/runs/mock-api-$CASE; rm -rf $RR; mkdir -p $RR/repo
  (cd $W/repo && git archive "$SHA" | tar -x -C $RR/repo)
  case $CASE in
    404) export LLM_MODEL=mock-404 LLM_API_KEY=local ;;
    401) export LLM_MODEL=mock-ok LLM_API_KEY=bad-key ;;
    429) export LLM_MODEL=mock-429-once LLM_API_KEY=local ;;
  esac
  (cd $W && $W/venv313/Scripts/python.exe tools/run_notebooks.py --repo $RR/repo --out $RR/out --mode gpu --label mock-api-$CASE --source-sha $SHA \
     --only 28 > $RR/console.log 2>&1)
done
curl -s "http://127.0.0.1:$PORT/stats" > $R/server_stats_all.json
kill $SRV 2>/dev/null; sleep 1
# 아직 8799 포트를 쥐고 있는 프로세스가 있으면 그 PID 만 종료한다 (다른 Python 프로세스는 건드리지 않음)
for P in $(netstat -ano | grep -E "127\.0\.0\.1:$PORT .*LISTENING" | awk '{print $NF}' | sort -u); do taskkill //PID $P //F > /dev/null 2>&1; done
sleep 1; netstat -ano | grep -q -E "127\.0\.0\.1:$PORT .*LISTENING" && echo "WARN: port $PORT still open" || echo "mock server stopped (port $PORT closed)"
echo "mock done: ok $(grep -c COMPLETED $R/console.log)/8; 404 $(grep -c COMPLETED $W/runs/mock-api-404/console.log); 401 $(grep -c COMPLETED $W/runs/mock-api-401/console.log); 429 $(grep -c COMPLETED $W/runs/mock-api-429/console.log)"
