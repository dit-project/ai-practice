# 검증 실행용 환경: 저장소 venv·API 키 변수를 제거하고 검증 venv와 격리 캐시를 쓴다.
W=${VR_WORK:-$(pwd)}   # 검증 작업 폴더 (venv313·venv314·py313·runs·cache 가 있는 곳)
export PATH="$W/venv313/Scripts:$PATH"
export HF_HOME="$W/cache/hf"
export TORCH_HOME="$W/cache/torch"
unset VIRTUAL_ENV OPENAI_API_KEY GEMINI_API_KEY GROQ_API_KEY OPENROUTER_API_KEY ANTHROPIC_API_KEY HF_TOKEN \
      LLM_MODEL LLM_PROVIDER LLM_BASE_URL LLM_API_KEY LLM_CALL_INTERVAL PYTHONUTF8 PYTHONHASHSEED
