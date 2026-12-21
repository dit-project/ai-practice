#!/usr/bin/env bash
# 실제 OpenAI API 경로 시험 (2026-12-08 에 runs/real-api/run_real_api.sh 로 실행한 것과 같은 내용)
# 노트북은 비용 상한 중계 서버(127.0.0.1:8798)를 OPENAI_BASE_URL 로 쓴다 — 실제 키는 중계 서버만 .env 에서 읽는다.
# 순서:
#   1) 중계 서버:   CAP_USD=0.50 PROXY_LOG=runs/real-api/proxy_log.jsonl ENV_FILE=<저장소>/.env \
#                   python -m uvicorn openai_budget_proxy:app --app-dir tools --host 127.0.0.1 --port 8798
#   2) 호환성 확인: python -X utf8 tools/openai_compat_probe.py http://127.0.0.1:8798/v1 evidence/openai_compat_probe.json
#   3) 이 스크립트 (8개 API 노트북을 새 커널로 실행) → 4) 중계 서버 종료
set -u
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
R=$W/runs/real-api
source $W/tools/venv_env.sh
export OPENAI_API_KEY=proxy-dummy OPENAI_BASE_URL=http://127.0.0.1:8798/v1 CUDA_VISIBLE_DEVICES=-1 VR_KERNEL=ai-release-py313
unset LLM_MODEL LLM_PROVIDER LLM_BASE_URL LLM_API_KEY GROQ_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY
cd $W && $W/venv313/Scripts/python.exe tools/run_notebooks.py --repo $R/repo --out $R/out --mode cpu --label real-openai-expired-key \
  --source-sha b7d4fa1b327d93ead79b17610d28cf2f77b1699c --only 25,28,29,35,37,39,43,44 > $R/console.log 2>&1
curl -s http://127.0.0.1:8798/proxy/stats > $R/proxy_stats_after_notebooks.json
echo "real api run done: $(grep -c COMPLETED $R/console.log)/8"
