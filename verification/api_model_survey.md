# 외부 API 모델 — 종료 모델 전수 조사와 실제 API 재검증 (2026-12-08)

## 1. 조사 범위와 방법

저장소 전체(노트북 45개, `utils/`, `.env.example`, `README.md`, `setup.sh`, `requirements*.txt`, `verification/scripts/` 포함)에서
모델 이름을 모두 찾아, 셀마다 **실제 실행 기본값**인지 **설명·역사적 참조**(주석, 종료 공지 표, 오류 예시)인지 나눴다.
모델 상태는 같은 날 제공처 공식 문서로 확인했다.

- Google: ai.google.dev/gemini-api/docs/deprecations · /models · /openai
- Groq: console.groq.com/docs/deprecations · /models · /tool-use · /structured-outputs
- OpenAI: developers.openai.com/api/docs/deprecations · /pricing · /models/gpt-4o-mini · /models/gpt-6-luna · /guides/reasoning

## 2. 결과 — 종료 모델은 실행 기본값에 없다

| 모델 | 공식 상태 (2026-12-08) | 저장소에서 나오는 곳 | 쓰임 | 조치 |
|---|---|---|---|---|
| `llama-3.3-70b-versatile` (Groq) | **2026-08-16 종료** (권장 대체 `openai/gpt-oss-120b`) | 8개 API 노트북 주석, 25번 종료 공지 표·설명 | 역사적 참조만 | 없음 |
| `gemini-2.0-flash` (Google) | **2026-06-01 종료** (권장 대체 `gemini-3.6-flash`) | 25번 404 오류 예시, 종료 공지 표 | 역사적 참조만 | 없음 |
| `qwen/qwen3.6-27b` (Groq) | 2026-09-14 종료 | 25번 설명("제외한 이유") | 역사적 참조만 | 없음 |
| `openai/gpt-oss-120b` (Groq) | Production, 종료 공지 없음. 도구 호출 O · 병렬 도구 호출 X · JSON 모드 O | 8개 API 노트북의 **Groq 기본값** | 실행 기본값 | 유지 (키 없어 실제 호출 BLOCKED) |
| `gemini-3.8-flash` (Google) | Stable, 종료 공지 없음. 함수 호출·구조화 출력 지원 | 8개 API 노트북의 **Google 기본값** | 실행 기본값 | 유지 (키 없어 실제 호출 BLOCKED) |
| `gpt-4o-mini` (OpenAI) | **Deprecated** — 스냅샷 `gpt-4o-mini-2024-07-18` 2027-01-14 종료 (공지 2026-10-14, 권장 대체 `gpt-6-luna`) | 25번 종료 공지 표, 8개 노트북 주석 | **이전 기본값 — 커밋 `ee199c2` 에서 기본값에서 뺐다** | `.env` 의 `LLM_MODEL=gpt-4o-mini` 로는 종료일 전까지 계속 쓸 수 있다 (실제 호출로 확인) |
| `gpt-6-luna` (OpenAI) | Latest, 종료 공지 없음. 추론 모델(기본 추론 단계 medium). $0.10 / 캐시 $0.01 / $0.50 (1M 토큰) | 8개 API 노트북의 **OpenAI 기본값** | 실행 기본값 (커밋 `ee199c2`) | 호출 함수가 `max_completion_tokens`·`reasoning_effort="none"` 으로 맞춘다 |

모의 서버 시험 코드는 `mock-ok`·`mock-404`·`mock-429-once` 같은 가짜 이름만 쓴다. 실제 API 시험 도구(`verification/scripts/openai_budget_proxy.py`·`openai_compat_probe.py`)에는
종료 모델 오류 안내를 확인하려고 두 종료 모델 이름이 **시험 입력**으로 들어 있다 (실행 기본값 아님).
`utils/`·`.env.example`·`README.md`·`setup.sh`·`requirements*.txt` 에는 모델 이름이 없다 (`.env` 의 `LLM_MODEL`·`LLM_PROVIDER`·`LLM_BASE_URL` 로 코드 수정 없이 바꾼다).

## 3. OpenAI 기본 모델 변경 — `gpt-4o-mini` → `gpt-6-luna` (커밋 `ee199c2`)

| 제공처 | 결정 | 근거 |
|---|---|---|
| OpenAI | `gpt-6-luna` 로 변경 | `gpt-4o-mini` 스냅샷이 2027-01-14 종료(출판 약 4주 뒤)이고 공식 대체가 `gpt-6-luna` 다. 실제 호출로 노트북이 쓰는 기능이 모두 동작함을 확인했다 (아래 4절). |
| Groq | `openai/gpt-oss-120b` 유지 | 종료 모델의 공식 권장 대체, Production. 키가 없어 실제 호출은 하지 못했다 |
| Google | `gemini-3.8-flash` 유지 | Stable·종료 공지 없음. 키가 없어 실제 호출은 하지 못했다 |

**모델 이름만 바꾸지 않았다.** 이전 소스에 `LLM_MODEL=gpt-6-luna` 만 지정하면 노트북 호출이 `400 unsupported_parameter (max_tokens)` 로 실패했다(아래 표의 마지막 실행).
그래서 각 노트북의 호출 함수(25번 `adapt()`, 나머지 `llm_chat()`)에 gpt-6 계열 분기 하나를 더했다 — `max_tokens` 를 `max_completion_tokens` 로 바꾸고 `reasoning_effort="none"` 을 넣는다.
다른 모델의 호출은 바뀌지 않는다(독립 시험 `API-*` 호출 형식 48건).

**37번 도구 호출 시연도 보강했다 (커밋 `ee199c2`).** `gpt-6-luna` 는 간단한 계산을 도구 없이 직접 풀어, 3절 단계별 시연(계산기 요청 → 실행 → 16.8 → 최종 답)과
4절 '모델이 도구를 고르는가'의 '23 곱하기 17' 이 재현되지 않았다(중간 커밋 `b2433bf` 실제 실행). 노트북 8절 실패 유형 표의 처방대로 계산기 설명에
'언제 쓰는지'를 넣고, 흐름 시연인 3절 1단계만 `tool_choice="required"` 로 도구 호출을 요구했다 — 최종 소스에서는 두 모델 모두 책의 흐름대로 나온다
(독립 시험 `API-37-*` 3건).

## 4. 실제 API 재검증 (OpenAI) — 모의 서버 결과와 별개

- 인증: 정상 (최소 호출 1회 200) — 갱신된 OpenAI 키. 키는 비용 상한 중계 서버만 읽었고 노트북·로그·기록에 없다
- 호출 1203회 · usage 기준 비용 $0.0595 (승인 상한 $0.50) · 청구 확인: 확인 불가 — /organization/costs 403 (키에 api.usage.read 권한 없음). 실제 청구액은 OpenAI 콘솔(Usage)에서 확인

| 실행 | 결과 |
|---|---|
| 최종 소스 ee199c2 · 기본 모델 gpt-6-luna (새 기본값) | 8/8 완료 · 판정 PASS 8 · 호출 161회 (200: 161) · 입력 45,494 (캐시 4,807) · 출력 6,898 (추론 0) 토큰 · $0.00757 |
| 최종 소스 ee199c2 · LLM_MODEL=gpt-4o-mini (이전 기본값을 .env 로 지정) | 8/8 완료 · 판정 PASS 8 · 호출 155회 (200: 155) · 입력 33,607 (캐시 1,152) · 출력 8,360 (추론 0) 토큰 · $0.00997 |
| 중간 커밋 b2433bf (37번 수정 전) · gpt-6-luna | 8/8 완료 · 판정 PASS 7, FAIL 1 · 호출 167회 (200: 167) · 입력 52,930 (캐시 8,445) · 출력 6,956 (추론 0) 토큰 · $0.00801 |
| 중간 커밋 b2433bf (37번 수정 전) · LLM_MODEL=gpt-4o-mini | 8/8 완료 · 판정 PASS 8 · 호출 158회 (200: 158) · 입력 35,274 (캐시 1,152) · 출력 8,405 (추론 0) 토큰 · $0.01025 |
| 이전 소스 b7d4fa1 · 기본 모델 gpt-4o-mini (변경 전 기준) | 8/8 완료 · 판정 PASS 8 · 호출 157회 (200: 157) · 입력 34,707 (캐시 1,280) · 출력 8,322 (추론 0) 토큰 · $0.01010 |
| 이전 소스 b7d4fa1 · LLM_MODEL=gpt-6-luna (모델 이름만 바꾼 경우) | 8/8 완료 · 판정 EXPECTED_FAILURE 8 · 호출 121회 (200: 1) · 입력 18 (캐시 0) · 출력 28 (추론 0) 토큰 · $0.00002 |

| 노트북 | 기능 | gpt-6-luna (최종) | gpt-4o-mini (최종, `.env`) | gpt-4o-mini (이전 소스) | gpt-6-luna 이름만 (이전 소스) |
|---|---|---|---|---|---|
| 25 | 기본 호출·대화·온도·스트리밍·토큰·비용·JSON·재시도 | PASS (16회) | PASS (16회) | PASS (16회) | EXPECTED_FAILURE (9회) |
| 28 | RAG (검색 결과로 답변) | PASS (12회) | PASS (12회) | PASS (12회) | EXPECTED_FAILURE (12회) |
| 29 | 고급 RAG (질의 재작성·HyDE·재순위) | PASS (39회) | PASS (39회) | PASS (39회) | EXPECTED_FAILURE (39회) |
| 35 | 추론 (CoT·Self-Consistency n>1) | PASS (10회) | PASS (10회) | PASS (10회) | EXPECTED_FAILURE (10회) |
| 37 | Agent (도구 호출·ReAct·안전장치) | PASS (9회) | PASS (8회) | PASS (8회) | EXPECTED_FAILURE (6회) |
| 39 | 평가 자동화 (LLM-as-Judge) | PASS (24회) | PASS (24회) | PASS (24회) | EXPECTED_FAILURE (24회) |
| 43 | 종합 프로젝트 A (문서 QA) | PASS (7회) | PASS (7회) | PASS (7회) | EXPECTED_FAILURE (7회) |
| 44 | 종합 프로젝트 B (분석 Agent, 도구 호출) | PASS (44회) | PASS (39회) | PASS (41회) | EXPECTED_FAILURE (14회) |

판정 기준: 끝까지 실행 · 모든 호출 HTTP 200 · 출력에 오류·건너뜀·파싱 실패 표시 없음 · 빈 응답 없음 · 기능별 호출 확인
(25번 JSON·스트리밍, 35번 n>1, 37·44번 도구 호출). 이전 소스에 이름만 바꾼 실행은 실패가 예상된 비교 실행(EXPECTED_FAILURE)이다.

### 모델 호환성

| 비교 항목 | gpt-4o-mini | gpt-6-luna |
|---|---|---|
| 실제 API 모델 ID (응답의 model) | gpt-4o-mini-2024-07-18 | gpt-6-luna |
| API 접근 (models.retrieve) | PASS | PASS |
| 서비스 종료 예정 (OpenAI 공지, 2026-12-08 확인) | 스냅샷 gpt-4o-mini-2024-07-18 2027-01-14 종료 (공지 2026-10-14, 대체 gpt-6-luna) | 종료 공지 없음 (Latest) |
| Chat Completion 기본 호출 | PASS | PASS |
| max_tokens | PASS | FAIL (400 unsupported_parameter param=max_tokens) — max_completion_tokens 를 써야 함 |
| max_completion_tokens | PASS | PASS |
| temperature=0.7 | PASS | 추론 기본(medium) FAIL (400 unsupported_value) · low FAIL (400 unsupported_value) · none PASS |
| top_p=0.9 | PASS | medium FAIL (400 unsupported_parameter) · low FAIL (400 unsupported_parameter) · none PASS |
| n=2 (Self-Consistency) | PASS | temperature=1.0 과 함께: medium PASS · none PASS |
| JSON 모드 (json_object) | PASS | medium PASS · none PASS |
| 구조화 출력 (json_schema strict, 스키마 검사) | PASS | medium PASS · none PASS |
| 스트리밍 | PASS | medium PASS · none PASS |
| 도구 호출 → 결과 전달 → 최종 답 | PASS | medium FAIL (400: 이 추론 단계에서는 Chat Completions 함수 도구 불가 — none 또는 Responses API) · low FAIL (400: 이 추론 단계에서는 Chat Completions 함수 도구 불가 — none 또는 Responses API) · none PASS |
| 작은 출력 한도 (30 토큰) | — | medium FAIL (빈 응답) · none PASS (none 은 잘린 답 — finish=length) |
| 응답 구조 (Chat Completions 객체의 채워진 필드) | choices, created, id, model, object, service_tier, system_fingerprint, usage | choices, created, id, model, object, service_tier, usage |
| usage 세부 (기본 호출) | {"prompt": 19, "cached": 0, "completion": 31, "reasoning": 0} | {"prompt": 18, "cached": 0, "completion": 28, "reasoning": 0} |
| RAG 응답 (28·29·43 실제 실행) | 28 PASS (호출 12), 29 PASS (호출 39), 43 PASS (호출 7) | 28 PASS (호출 12), 29 PASS (호출 39), 43 PASS (호출 7) |
| Agent 실행 (37·44 실제 실행) | 37 PASS (호출 8, 도구 6), 44 PASS (호출 39, 도구 60) | 37 PASS (호출 9, 도구 6), 44 PASS (호출 44, 도구 64) |
| 토큰 사용량 (이번 검증 전체, 모델별) | 입력 139,425 · 출력 34,076 · 캐시 4,736 | 입력 108,287 · 출력 16,724 · 캐시 13,252 · 추론 304 |
| 평균 응답 시간 (성공 호출 1회) | 1.479 초 | 1.349 초 |
| API 비용 (usage 기준, 이번 검증 전체) | $0.04100 (644회) | $0.01800 (541회) |
| 단가 (1M 토큰: 입력 / 캐시 / 출력) | $0.15 / $0.075 / $0.60 | $0.10 / $0.01 / $0.50 |

### 실제 오류 응답

| 경우 | 결과 |
|---|---|
| 401 (잘못된 키, 실제 OpenAI 응답) | 확인 (401 invalid_api_key) |
| 404 (없는·종료 모델, 실제 OpenAI 응답) | 확인 (404 model_not_found ×2) |
| 400 (지원하지 않는 매개변수, 실제 응답) | 확인 (120회 — 이전 소스에 gpt-6-luna 지정) |
| 429 (호출 한도, 실제) | NOT_TESTED — 한도에 닿지 않음 (모의 서버 429 시험은 PASS) |
| 5xx (서버 오류, 실제) | NOT_TESTED — 발생하지 않음 |
| 이전 키 만료 (401 expired_secret_key, 2026-12-08 오후) | 확인 — 8개 노트북이 안내 후 키 없는 경로로 끝까지 실행 (이전 기록) |

## 5. 사용량·비용 (usage 기준 — 제공처 청구액 아님)

| 모델 | 호출 | 입력 토큰 (캐시) | 출력 토큰 (추론) | usage 기준 비용 |
|---|---:|---:|---:|---:|
| `gpt-4o-mini` | 644 | 139,425 (4,736) | 34,076 (0) | $0.041004 |
| `gpt-6-luna` | 541 | 108,287 (13,252) | 16,724 (304) | $0.017998 |
| `gpt-4o-mini-2024-07-18` | 16 | 2,072 (0) | 391 (0) | $0.000545 |
| `llama-3.3-70b-versatile` | 1 | 0 (0) | 0 (0) | $0.000000 |
| `gemini-2.0-flash` | 1 | 0 (0) | 0 (0) | $0.000000 |
| **합계** | **1203** | **249,784** (17,988) | **51,191** (304) | **$0.059548** |

실행 전 예상: 호환성 확인 ≤ $0.02, 8개 노트북 1회 ≤ $0.035 (gpt-4o-mini) · ≤ $0.03 (gpt-6-luna). 시험 기록: [`results/real_api_test.json`](results/real_api_test.json).
다시 하는 방법: [`scripts/run_real_api_v2.sh`](scripts/run_real_api_v2.sh) 머리말 — 상한 중계 서버 → 호환성 확인 → 8개 노트북.
