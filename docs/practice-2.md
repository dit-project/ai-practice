# 실습으로 배우는 인공지능 2 — 소스코드 안내

**LLM에서 에이전트까지, 측정하며 만든다** · 1~19장 → 파일 26~44

> 책의 QR 코드가 가리키는 페이지다. **이 주소는 출판 뒤에도 바꾸지 않는다.**
> 책과 이 저장소의 코드가 다르면 저장소가 최신이다 — 맨 아래 「정오표와 최신 수정사항」을 본다.

## 1. 먼저 할 일 — 공통 환경 설정

| 순서 | 할 일 | 어디에 |
|---:|---|---|
| 1 | 저장소 전체를 받는다 (한 권만 보더라도 전체를 받는다 — `utils/`·`data/` 를 함께 쓴다) | 아래 「3. 전체 소스코드 내려받기」 |
| 2 | 패키지를 설치한다 — `bash setup.sh` (Windows 는 Git Bash·WSL, PowerShell 이면 실습 1권 1장의 수동 절차) | [`setup.sh`](../setup.sh) · [README 빠른 시작](../README.md#빠른-시작) |
| 3 | 환경을 점검한다 — Python·패키지·GPU·한글 폰트 | [`setup_check.ipynb`](../setup_check.ipynb) |
| 4 | 장별로 더 필요한 패키지·내려받는 모델을 확인한다 | [장별 추가 설치](../README.md#장별-추가-설치) · [다운로드하는 모델·데이터](../README.md#다운로드하는-모델데이터) |

- PyTorch 는 `requirements.txt` 에 없다. `setup.sh` 가 GPU 유무에 맞춰 따로 설치한다 ([`requirements.txt`](../requirements.txt) 머리말).
- GPU 가 없어도 기본 실습은 CPU 로 실행된다 ([실행 환경](../README.md#실행-환경)).
- 「API 키 선택」이라고 적힌 장은 외부 LLM API 를 부르는 부분이 있다. 키가 없어도 안내를 출력하고 끝까지 실행된다. 키를 쓰려면 [`.env.example`](../.env.example) 을 `.env` 로 복사해 채운다 ([외부 API 사용 조건](../README.md#외부-api-사용-조건)).
- 실행이 안 되면 [문제가 생기면](../README.md#문제가-생기면) 을 먼저 본다.

## 2. 장별 노트북

실습 2권은 **책의 장 번호 + 25 = 파일 번호**다 (7장 → `32_…`). 노트북 안의 「○○장」 표기는 파일 번호 기준이다 — 예: 노트북의 「41장」은 실습 2권 16장.
노트북 이름을 누르면 GitHub 에서 바로 열린다. 실행하려면 저장소를 받아 Jupyter 나 VS Code 로 연다.

### 제6부 — 검색·RAG·파인튜닝

| 책의 장 | 파일 번호 | 실습 제목 | 노트북 |
|---:|---:|---|---|
| 1장 | 26 | 토크나이저 직접 학습 — BPE 구현 | [`part6/26_tokenizer_training.ipynb`](../part6/26_tokenizer_training.ipynb) |
| 2장 | 27 | Embedding과 벡터 검색 | [`part6/27_embedding_search.ipynb`](../part6/27_embedding_search.ipynb) |
| 3장 | 28 | RAG 파이프라인 구축 · API 키 선택 | [`part6/28_rag_pipeline.ipynb`](../part6/28_rag_pipeline.ipynb) |
| 4장 | 29 | Advanced RAG — 검색 품질 끌어올리기 · API 키 선택 | [`part6/29_advanced_rag.ipynb`](../part6/29_advanced_rag.ipynb) |
| 5장 | 30 | 전이학습 — 남의 모델을 내 것으로 | [`part6/30_transfer_learning.ipynb`](../part6/30_transfer_learning.ipynb) |
| 6장 | 31 | SFT — 지도 미세조정 | [`part6/31_sft_practice.ipynb`](../part6/31_sft_practice.ipynb) |
| 7장 | 32 | LoRA와 QLoRA — 적은 자원으로 파인튜닝 | [`part6/32_lora_qlora.ipynb`](../part6/32_lora_qlora.ipynb) |
| 8장 | 33 | 양자화 — 모델을 작게 만들기 | [`part6/33_quantization.ipynb`](../part6/33_quantization.ipynb) |

### 제7부 — 정렬·Agent·운영

| 책의 장 | 파일 번호 | 실습 제목 | 노트북 |
|---:|---:|---|---|
| 9장 | 34 | DPO — 선호로 학습하기 | [`part7/34_dpo_alignment.ipynb`](../part7/34_dpo_alignment.ipynb) |
| 10장 | 35 | Reasoning — 단계적 사고 · API 키 선택 | [`part7/35_reasoning_cot.ipynb`](../part7/35_reasoning_cot.ipynb) |
| 11장 | 36 | Multimodal AI — 이미지와 텍스트를 함께 | [`part7/36_multimodal_clip.ipynb`](../part7/36_multimodal_clip.ipynb) |
| 12장 | 37 | AI Agent — 스스로 판단하고 행동하기 · API 키 선택 | [`part7/37_ai_agent.ipynb`](../part7/37_ai_agent.ipynb) |
| 13장 | 38 | MCP와 Multi-Agent | [`part7/38_mcp_multiagent.ipynb`](../part7/38_mcp_multiagent.ipynb) |
| 14장 | 39 | 평가 자동화 — 무엇을 어떻게 측정할까 · API 키 선택 | [`part7/39_evaluation.ipynb`](../part7/39_evaluation.ipynb) |
| 15장 | 40 | 배포 — 만든 것을 서비스로 | [`part7/40_deployment.ipynb`](../part7/40_deployment.ipynb) |
| 16장 | 41 | LLM Serving과 LLMOps | [`part7/41_llm_serving.ipynb`](../part7/41_llm_serving.ipynb) |

### 제8부 — 종합 프로젝트

| 책의 장 | 파일 번호 | 실습 제목 | 노트북 |
|---:|---:|---|---|
| 17장 | 42 | 종합 복습 — 지금까지 만든 것들 | [`part8/42_review.ipynb`](../part8/42_review.ipynb) |
| 18장 | 43 | 프로젝트 A — 사내 문서 QA 시스템 · API 키 선택 | [`part8/43_project_doc_qa.ipynb`](../part8/43_project_doc_qa.ipynb) |
| 19장 | 44 | 프로젝트 B — 데이터 분석 Agent · API 키 선택 | [`part8/44_project_analysis_agent.ipynb`](../part8/44_project_analysis_agent.ipynb) |

## 3. 전체 소스코드 내려받기

| 방법 | 주소·명령 |
|---|---|
| ZIP 파일 | <https://github.com/dit-project/ai-practice/archive/refs/heads/main.zip> (압축을 풀면 `ai-practice-main` 폴더) |
| Git | `git clone https://github.com/dit-project/ai-practice.git` — 이후 갱신은 `git pull` |
| 저장소 첫 화면 | <https://github.com/dit-project/ai-practice> → **Code** → **Download ZIP** |

## 4. 정오표와 최신 수정사항

| 무엇을 | 어디에 |
|---|---|
| 인쇄 뒤에 고친 코드와 적용 방법 | [`docs/errata.md`](errata.md) |
| 책과 저장소가 일부러 다른 곳 (API 호출 함수, 글꼴 설정 등) | [README 「책과 저장소가 다를 때」](../README.md#책과-저장소가-다를-때) |
| 바뀐 내용 전체 | [커밋 기록](https://github.com/dit-project/ai-practice/commits/main) |
| 오류 제보 | [이슈](https://github.com/dit-project/ai-practice/issues) |

---

다른 권: [실습 1권 안내 페이지](practice-1.md) — 1~25장, 파일 01~25 · 저장소 전체 안내: [README](../README.md)
