#!/usr/bin/env bash
# 실제 OpenAI API 로 8개 API 노트북 실행 (비용 상한 중계 서버 127.0.0.1:8798 경유 — 실제 키는 중계 서버만 읽는다)
# usage: bash run_real_api_v2.sh <SOURCE_SHA> <LABEL> [LLM_MODEL]
#   LLM_MODEL 을 주면 노트북의 기본 모델 대신 그 모델을 쓴다 (.env 의 LLM_MODEL 과 같은 방식)
# 전체 순서 (2026-12-08 재검증):
#   1) 중계 서버: CAP_USD=0.50 PROXY_LOG=runs/real-api-v2/proxy_log.jsonl ENV_FILE=<저장소>/.env \
#                 python -m uvicorn openai_budget_proxy:app --app-dir tools --host 127.0.0.1 --port 8798
#   2) 인증 확인: python -X utf8 tools/openai_compat_probe.py http://127.0.0.1:8798/v1 runs/real-api-v2/auth_check.json --auth-only
#   3) 호환성 확인: openai_compat_probe.py … compat_probe.json, 이어서 --luna-round2, --costs-only
#   4) 이 스크립트로 8개 노트북 실행 (모델·커밋별) → tools/analyze_real_api.py 로 노트북별 판정
#   5) 결과 정리 → 중계 서버 종료
set -u
SHA=$1
LABEL=$2
MODEL=${3:-}
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
R=$W/runs/real-api-v2/$LABEL
mkdir -p "$R"
source $W/tools/venv_env.sh >/dev/null 2>&1
# 실행용 저장소 사본 (검증 대상 커밋 그대로)
if [ ! -d "$R/repo/.git" ]; then
  git clone -q --no-hardlinks "$W/repo" "$R/repo" && git -C "$R/repo" checkout -q "$SHA"
fi
[ "$(git -C "$R/repo" rev-parse HEAD)" = "$SHA" ] || { echo "SHA mismatch"; exit 1; }
export OPENAI_API_KEY=proxy-dummy OPENAI_BASE_URL=http://127.0.0.1:8798/v1 CUDA_VISIBLE_DEVICES=-1 VR_KERNEL=ai-release-py313
unset LLM_MODEL LLM_PROVIDER LLM_BASE_URL LLM_API_KEY GROQ_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY
[ -n "$MODEL" ] && export LLM_MODEL=$MODEL
curl -s http://127.0.0.1:8798/proxy/stats > "$R/proxy_stats_before.json"
cd $W && $W/venv313/Scripts/python.exe tools/run_notebooks.py --repo "$R/repo" --out "$R/out" --mode cpu --label "$LABEL" \
  --source-sha "$SHA" --only 25,28,29,35,37,39,43,44 > "$R/console.log" 2>&1
curl -s http://127.0.0.1:8798/proxy/stats > "$R/proxy_stats_after.json"
echo "real api run $LABEL done: $(grep -c ' COMPLETED ' "$R/console.log")/8 (model: ${MODEL:-notebook default})"
