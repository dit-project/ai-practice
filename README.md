# 실습으로 배우는 인공지능 — 실습 코드

**『이론으로 배우는 인공지능』과 짝을 이루는 실습서 두 권의 코드 저장소**

세 권의 구성과 이 저장소의 대응은 다음과 같다.

| 책 | 범위 | 이 저장소 |
|---|---|---|
| **이론으로 배우는 인공지능** — 역사부터 에이전트까지, 손으로 계산하며 읽는 원리 | 1\~25장 | [`theory/README.md`](theory/README.md) (차례만 싣는다) |
| **실습으로 배우는 인공지능 1** — 손으로 만드는 딥러닝, NumPy에서 Transformer까지 | 1\~25장 | `part1` \~ `part5` (파일 01\~25) |
| **실습으로 배우는 인공지능 2** — LLM에서 에이전트까지, 측정하며 만든다 | 1\~19장 | `part6` \~ `part8` (파일 26\~44) |

## 독자용 바로가기 — 책의 QR 코드

| 책 | 소스코드 안내 페이지 | 범위 |
|---|---|---|
| **실습으로 배우는 인공지능 1** | [`docs/practice-1.md`](docs/practice-1.md) | 책 1\~25장 → 파일 01\~25 |
| **실습으로 배우는 인공지능 2** | [`docs/practice-2.md`](docs/practice-2.md) | 책 1\~19장 → 파일 26\~44 |

두 페이지에는 장별 노트북 링크, 환경 설정, 전체 내려받기 안내가 있다. 인쇄 뒤에 고친 코드는 [`docs/errata.md`](docs/errata.md)(정오표·최신 수정사항)에 적는다.
세 주소는 출판 뒤에도 바꾸지 않는다.

---

실습 44개 · 코드 셀 703개(환경 점검 노트북 9개 별도) · 그래프 147개

**출판 검증 (2026-12-08)** — Windows 11에서 44개 실습과 `setup_check.ipynb` 를 노트북마다 새 커널로
첫 셀부터 마지막 셀까지 실행했다 (GPU·CPU, Python 3.13·3.14, 새 clone 에서 `setup.sh` 로 설치한 GPU·CPU 환경). 결과와 재현 방법은 [`verification/`](verification/README.md)에 있다.

---

## 빠른 시작

```bash
# 1) 저장소 받기
git clone https://github.com/dit-project/ai-practice.git
cd ai-practice

# 2) 환경 자동 설치 (가상환경 생성 → 활성화 → 재실행)
bash setup.sh

# 3) API 키 입력 (25장 이후 실습용, 선택)
cp .env.example .env
# (모델이 종료되어 404 가 나면 .env 의 LLM_MODEL 에 현재 모델 이름을 적는다 — 25번 노트북 2절)

# 4) 환경 점검
jupyter notebook setup_check.ipynb
```

> Git 을 쓰지 않는다면 **Code** → **Download ZIP** 으로 받아도 된다.
> 이후 갱신 내용은 `git pull` 로 받을 수 있다.

> **Windows**: Git Bash 또는 WSL 에서 `setup.sh` 를 실행하세요.
> PowerShell 을 쓴다면 실습 1권 1장의 수동 절차를 따르면 됩니다.

**설치가 끝나면 [`setup_check.ipynb`](setup_check.ipynb) 를 먼저 실행**하세요.
Python·패키지·GPU·한글 폰트를 한 번에 점검하고, 문제가 있으면 해결 방법을 알려줍니다.

---

## 책과 저장소가 다를 때

책은 인쇄한 날의 코드를 담고, 이 저장소는 그 뒤에도 고친다. **둘이 다르면 저장소가 최신이다.** 실습은 이 저장소의 노트북으로 실행하면 된다.

| 다른 곳 | 책 | 저장소 | 이유 |
|---|---|---|---|
| 외부 API 의 기본 모델 이름 | 인쇄 시점(2026-12)의 이름 | 제공처가 모델을 종료하면 여기서 먼저 고친다 | 모델 이름은 제공처가 바꾸거나 종료한다 — 아래 [외부 API 사용 조건](#외부-api-사용-조건), 25번 노트북 2절 끝 |
| API 호출 함수 | 호출 형식만 맞춘다 (`adapt()`) | 그에 더해 오류 종류별 안내, 429 재시도, 키 없는 경로 전환 (`llm_chat()`), `LLM_PROVIDER`·`LLM_CALL_INTERVAL`·`LLM_BASE_URL` | 지면 때문에 책에는 싣지 않았다 |
| 그래프의 글꼴 설정 | 한글 글꼴 하나 | `["DejaVu Sans", 한글 글꼴]` | 로그축 눈금의 경고를 없앤다 (3장 1절) |
| 환경 대응 코드 (3장 글꼴 찾기, 5장 도구 실행) | 인쇄 시점의 코드 | 다른 운영체제 후보, Windows 의 `npm.cmd` 등을 더 살핀다 | 설치 환경에 따른 차이를 줄인다 |
| 「[변동 가능]」 주석 | 없음 | 모델·패키지 이름처럼 바뀔 수 있는 곳에 붙였다 | 다음에 고칠 곳을 찾기 쉽게 |
| 설치 명령·패키지 버전 | 인쇄 시점 기준 | `setup.sh`·`requirements.txt` 가 기준 | 버전이 오르면 여기서 고친다 |
| 장 번호 | 실습 2권은 1~19장 | 파일 번호 26~44 | 아래 [전체 목차](#전체-목차)의 대응 |
| 실습 1권 9장 8절의 순열 중요도 (09번) | `permutation_importance(…, n_jobs=-1)` | `n_jobs=1` | Windows 에서 커널을 끝낼 때 joblib 정리 과정의 `KeyError` 가 남는다. 결과 값은 같다 — [정오표](docs/errata.md) |
| 실습 2권 15장 5절의 서버 실행 코드 (40번) | 고정 포트 8765 · `requests` · 서버를 내리지 않는다 | 운영체제가 고른 포트 · `httpx` · 응답 내용 확인 · 끝나면 서버 종료 · Windows 는 Selector 이벤트 루프 | 셀을 다시 실행할 때의 포트 충돌과 Windows 의 소켓 오류(`WinError 10022` 등)를 없앤다 — [정오표](docs/errata.md) |

- 책의 코드를 직접 입력했는데 API 호출이 `404` 로 실패하면 모델이 종료된 것이다. 이 저장소의 노트북으로 실행하거나, `.env` 에 `LLM_MODEL=<현재 모델 이름>` 을 적는다.
- 출력 문구의 띄어쓰기·문장부호처럼 실행 결과에 영향이 없는 차이도 있다.
- 인쇄 뒤에 **코드**를 고친 곳과 책의 코드에 적용하는 방법은 [`docs/errata.md`](docs/errata.md) 에 날짜순으로 적는다.
- 무엇이 언제 바뀌었는지는 커밋 기록(`git log`)에 있다. 책의 코드가 실행되지 않는 곳을 찾으면 이슈로 알려 주기 바란다.

---

## 실행 환경

| 항목 | 값 |
|---|---|
| 운영체제 | Windows 11 (Linux·macOS 도 쓸 수 있게 작성 — 출판 검증은 Windows 11) |
| Python | 3.10 이상 지원 · 출판 검증 3.13.17 / 3.14.0 |
| PyTorch | 2.x (CUDA 버전은 공식 사이트에서 생성) · 출판 검증 2.14.1 (cu130), `setup.sh` 로 설치되는 2.11.0 (cu128)·2.15.0 (CPU) |
| GPU | 8GB VRAM 기준 · **없어도 01~44번의 기본 실습은 CPU로 실행** |
| 편집기 | VS Code |

**GPU가 없어도 기본 실습은 모두 실행된다.** GPU를 숨긴 상태(CPU만)로 44개를 하나씩 새로 받은 사본에서
실행해 확인했다. 노트북 하나에 길어야 약 6분(30번) 걸렸다 (출판 검증 PC 기준, 다른 실행과 동시에 돌린 상한값).

| 구분 | 내용 |
|---|---|
| CPU 기본 실습 | 01~44번 전부 (외부 API 없이 실행되는 경로 포함) |
| GPU가 필요한 것 | 32번 8절의 실제 4비트 QLoRA 학습 — 노트북은 코드 형태와 메모리 계산만 보여 준다 (선택: `pip install bitsandbytes`, 출판 검증에서 별도 시험으로 실제 학습 확인) |
| 내려받는 것 | 데이터셋·사전학습 모델 (아래 표, 처음 한 번) |
| 외부 API (선택) | 25·28·29·35·37·39·43·44번의 생성 부분 — 키가 없으면 안내를 출력하고 키 없는 경로로 계속 진행한다 |

---

## 저장소 구조

```
ai-practice/
├── setup.sh              환경 자동 설치
├── setup_check.ipynb     환경 점검 (실습 전 실행)
├── requirements.txt      패키지 목록
├── .env.example          API 키 양식
├── requirements-lock.txt 출판 검증 환경의 전체 패키지 버전
├── part1/  1~6장         환경과 기초 도구
├── part2/  7~11장        머신러닝과 신경망
├── part3/  12~15장       딥러닝 학습 기법
├── part4/  16~19장       딥러닝 아키텍처
├── part5/  20~25장       Transformer와 LLM
├── part6/  26~33장       검색·RAG·파인튜닝
├── part7/  34~41장       정렬·Agent·운영
├── part8/  42~44장       종합 프로젝트
├── theory/               이론편 차례 (25장 145절)
├── docs/                 독자용 안내 페이지(책의 QR 코드)·정오표
├── utils/                공통 함수 (1장·42장에서 만드는 것과 같은 내용)
├── verification/         출판 검증 기록과 재현 스크립트
└── data/                 데이터셋 저장 위치
```

> `venv/`, `.env`, `outputs/`, 내려받은 데이터셋은 저장소에 포함되지 않는다.
> 실습을 실행하면 자동으로 만들어진다.

---

## 전체 목차

> 아래 번호는 **저장소의 파일 번호**다. 책의 장 번호와 다를 수 있다.
>
> - **실습 1권**(1~25장) — 파일 번호와 장 번호가 같다
> - **실습 2권**(1\~19장) — 파일 26\~44가 각각 1\~19장에 해당한다
>   (예: `32_lora_qlora` → 실습 2권 7장)

### 제1부 — 환경과 기초 도구 (1~6장)

| # | 장 | 이론편 대응 | 핵심 |
|---|---|---|---|
| 1 | [`01_setup_environment`](part1/01_setup_environment.ipynb) | — | 설치·검증, 사양별 가능 범위 |
| 2 | [`02_numpy_basics`](part1/02_numpy_basics.ipynb) | 4장 | 이론편 손계산 5개 검증 |
| 3 | [`03_matplotlib_visualization`](part1/03_matplotlib_visualization.ipynb) | 4~5장 | PCA 97.67%, 경사하강 6스텝 |
| 4 | [`04_linear_regression_numpy`](part1/04_linear_regression_numpy.ipynb) | 8장 | **일부러 발산시켜 표준화 체득** |
| 5 | [`05_claude_code_vibe_coding`](part1/05_claude_code_vibe_coding.ipynb) | — | AI 코드 검증 도구 |
| 6 | [`06_data_preprocessing`](part1/06_data_preprocessing.ipynb) | 8.5절 | **데이터 누수 6유형** |

### 제2부 — 머신러닝과 신경망 (7~11장)

| # | 장 | 이론편 대응 | 핵심 |
|---|---|---|---|
| 7 | [`07_sklearn_supervised`](part2/07_sklearn_supervised.ipynb) | 8~9장 | 정확도 0.970 / 무의미 분류기 0.910 |
| 8 | [`08_sklearn_unsupervised_eval`](part2/08_sklearn_unsupervised_eval.ipynb) | 9장 | K-Means 직접구현 = sklearn |
| 9 | [`09_tree_ensemble`](part2/09_tree_ensemble.ipynb) | 9.1절 | **지니 0.32, 앙상블의 조건** |
| 10 | [`10_perceptron_mlp_numpy`](part2/10_perceptron_mlp_numpy.ipynb) | 10장 | **XOR 실패 재현 → 해결** |
| 11 | [`11_backprop_numpy`](part2/11_backprop_numpy.ipynb) ★ | 10.4절 | **17개 항목 3중 검증** |

### 제3부 — 딥러닝 학습 기법 (12~15장)

| # | 장 | 이론편 대응 | 핵심 |
|---|---|---|---|
| 12 | [`12_pytorch_basics`](part3/12_pytorch_basics.ipynb) | 10~11장 | autograd = 손계산 일치 |
| 13 | [`13_optimizers`](part3/13_optimizers.ipynb) | 11.1절 | **Adam 편향보정 손계산** |
| 14 | [`14_regularization`](part3/14_regularization.ipynb) | 11.3·11.6절 | **BatchNorm ±1.3416** |
| 15 | [`15_cnn_practice`](part3/15_cnn_practice.ipynb) | 12장 | 합성곱 (0, −210) |

### 제4부 — 딥러닝 아키텍처 (16~19장)

| # | 장 | 이론편 대응 | 핵심 |
|---|---|---|---|
| 16 | [`16_rnn_lstm_practice`](part4/16_rnn_lstm_practice.ipynb) | 13장 | LSTM c=0.924, h=0.462 |
| 17 | [`17_reinforcement_learning`](part4/17_reinforcement_learning.ipynb) | 14장 | Q값 0→5.0→2.25 |
| 18 | [`18_autoencoder_vae`](part4/18_autoencoder_vae.ipynb) | 15장 | 재파라미터화 4개 값 |
| 19 | [`19_gan_diffusion`](part4/19_gan_diffusion.ipynb) | 16장 | 노이즈 누적표 검증 |

### 제5부 — Transformer와 LLM (20~25장)

| # | 장 | 이론편 대응 | 핵심 |
|---|---|---|---|
| 20 | [`20_attention_from_scratch`](part5/20_attention_from_scratch.ipynb) ★ | 17·18.3절 | **α=(0.401, 0.198, 0.401)** |
| 21 | [`21_transformer_encoder`](part5/21_transformer_encoder.ipynb) | 18장 | PE·Residual·LayerNorm 실험 |
| 22 | [`22_transformer_decoder`](part5/22_transformer_decoder.ipynb) | 18장 | 마스킹, 전체 모델 학습 |
| 23 | [`23_huggingface_basics`](part5/23_huggingface_basics.ipynb) | 19~20장 | GPT-2 내부 = 우리 구현 |
| 24 | [`24_generation_and_chatml`](part5/24_generation_and_chatml.ipynb) | 20장 | 온도 0.972/0.782/0.526 |
| 25 | [`25_llm_api`](part5/25_llm_api.ipynb) | 20·22장 | API 키 발급, 비용 계산 |

### 제6부 — 검색·RAG·파인튜닝 (26~33장)

| # | 장 | 이론편 대응 | 핵심 |
|---|---|---|---|
| 26 | [`26_tokenizer_training`](part6/26_tokenizer_training.ipynb) | 20.2절 | **BPE 직접 구현 — 공동 최빈 쌍·OOV·복원 검산** |
| 27 | [`27_embedding_search`](part6/27_embedding_search.ipynb) | 20~21장 | 코사인 0.995/0.070 |
| 28 | [`28_rag_pipeline`](part6/28_rag_pipeline.ipynb) | 21장 | 검색 실패의 영향 실험 |
| 29 | [`29_advanced_rag`](part6/29_advanced_rag.ipynb) | 21.4절 | **재순위화 MRR@5 +0.225** (이 장의 평가 데이터) |
| 30 | [`30_transfer_learning`](part6/30_transfer_learning.ipynb) | 12.5절 | **0.05% 파라미터로 학습** |
| 31 | [`31_sft_practice`](part6/31_sft_practice.ipynb) | 22장 | 손실 마스킹 구현 |
| 32 | [`32_lora_qlora`](part6/32_lora_qlora.ipynb) ★ | 22장 | **해당 행렬 학습 파라미터 0.39%(1/256)** |
| 33 | [`33_quantization`](part6/33_quantization.ipynb) | 22.5절 | **8비트 +2.4% / 6비트 +1295%** (그룹 단위 없는 이 예제의 실측) |

### 제7부 — 정렬·Agent·운영 (34~41장)

| # | 장 | 이론편 대응 | 핵심 |
|---|---|---|---|
| 34 | [`34_dpo_alignment`](part7/34_dpo_alignment.ipynb) ★ | 23장 | **DPO 손실 0.644** |
| 35 | [`35_reasoning_cot`](part7/35_reasoning_cot.ipynb) | 23.6절 | CoT 원리, Self-Consistency |
| 36 | [`36_multimodal_clip`](part7/36_multimodal_clip.ipynb) | 24장 | CLIP, 영상 토큰 94,080 |
| 37 | [`37_ai_agent`](part7/37_ai_agent.ipynb) | 25장 | 도구 호출·ReAct·안전장치 |
| 38 | [`38_mcp_multiagent`](part7/38_mcp_multiagent.ipynb) | 25장 | JSON-RPC 직접 구현 |
| 39 | [`39_evaluation`](part7/39_evaluation.ipynb) | 21.5·25.5절 | **LLM-as-Judge, 카파** |
| 40 | [`40_deployment`](part7/40_deployment.ipynb) | 25.6절 | **FastAPI 서버 실제 구동** · Docker 파일 작성 |
| 41 | [`41_llm_serving`](part7/41_llm_serving.ipynb) | 25.6절 | KV Cache·배치 실측 |

### 제8부 — 종합 프로젝트 (42~44장)

| # | 장 | 이론편 대응 | 핵심 |
|---|---|---|---|
| 42 | [`42_review`](part8/42_review.ipynb) | 전체 | 복습 + `utils` 모듈 생성 |
| 43 | [`43_project_doc_qa`](part8/43_project_doc_qa.ipynb) | 20~23장 | **프로젝트 A — 문서 QA** |
| 44 | [`44_project_analysis_agent`](part8/44_project_analysis_agent.ipynb) | 25장 | **프로젝트 B — 분석 Agent** |

> **42장을 먼저 실행**해야 합니다 (`utils` 모듈 생성).
> (저장소에는 `utils/` 가 이미 들어 있어 42장을 건너뛰어도 43·44장은 실행된다 — 출판 검증에서 확인)
> 43·44장은 서로 독립적이므로 관심 있는 쪽부터 해도 됩니다.

★ 이론편과 실습을 잇는 핵심 장

---

## 장별 추가 설치

| 장 | 패키지 | 설치 명령 |
|---|---|---|
| 17 | gymnasium | `pip install gymnasium` |
| 23~ | transformers | `pip install transformers` |
| 25 | openai, python-dotenv | `pip install openai python-dotenv` |
| 27~ | sentence-transformers | `pip install sentence-transformers` |
| 28 | chromadb | `pip install chromadb` |
| 32 | peft | `pip install peft` |
| 36 | pillow | `pip install pillow` |
| 40 | fastapi, uvicorn, httpx | `pip install fastapi uvicorn httpx` |
| 32 (선택) | bitsandbytes | `pip install bitsandbytes` — CUDA GPU 전용, 8절의 실제 4비트 QLoRA를 직접 해 볼 때만 |

한 번에 설치하려면 `pip install -r requirements.txt`
(출판 검증과 같은 버전으로 맞추려면 `pip install -r requirements-lock.txt` — PyTorch 는 먼저 따로 설치)

---

## 다운로드하는 모델·데이터

| 장 | 이름 (저장소 이름) | 용량 | 방법 |
|---|---|---|---|
| 14, 15, 18, 19, 30 | FashionMNIST | 약 80MB (압축 30MB) | `torchvision` 자동 |
| 23, 24, 26 | GPT-2 (`gpt2`) | 530MB | Hugging Face 자동 |
| 27 | 영어 임베딩 (`sentence-transformers/all-MiniLM-L6-v2`) | 90MB | Hugging Face 자동 |
| 27, 28, 29, 39, 43 | 다국어 임베딩 (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`) | 460MB | Hugging Face 자동 |
| 29 | 재순위 모델 (`BAAI/bge-reranker-base`) | 1.1GB | Hugging Face 자동 |
| 29 | 영어 재순위 모델 (`cross-encoder/ms-marco-MiniLM-L-6-v2`) | 90MB | Hugging Face 자동 |
| 30 | ResNet-18 | 45MB | torchvision 자동 |
| 31~34, 41 | DistilGPT-2 (`distilgpt2`) | 340MB | Hugging Face 자동 |
| 36 | CLIP (`openai/clip-vit-base-patch32`) | 640MB | Hugging Face 자동 |

**총 약 3.3GB.** 한 번 받으면 캐시에 저장되어 재사용됩니다. 출판 검증 때 받은 각 모델의 리비전은
[`verification/environment_manifest.json`](verification/environment_manifest.json)에 적어 두었다.

> **외부 서비스는 바뀐다.** 위 모델·데이터는 외부 저장소에서 받으므로 이름이 바뀌거나 사라질 수 있다.
> 가장 자주 바뀌는 것은 **API 모델 이름**(`gemini-…`, `openai/gpt-oss-…` 등)이며, 종료되면 `404` 가 난다.
> 25장 이후 노트북은 `.env` 의 `LLM_MODEL` · `LLM_PROVIDER` · `LLM_BASE_URL` 로 코드 수정 없이 바꿀 수 있다.
> 이 저장소의 API 모델 기본값은 2026-10-15 에 제공처 공식 공지로 확인한 것이다.

---

## 외부 API 사용 조건

25·28·29·35·37·39·43·44번은 LLM API 로 답변 생성·평가·도구 호출을 해 본다. **API 키는 선택이다.**

| 항목 | 내용 |
|---|---|
| 키가 없을 때 | 실제 호출 부분만 건너뛰고 안내를 출력한다. 검색·계산 등 나머지는 끝까지 실행된다 |
| 키 넣는 곳 | `.env` (`.env.example` 을 복사) — `.gitignore` 에 있어 저장소에 올라가지 않는다 |
| 제공처 | Google AI Studio·Groq·OpenRouter 는 카드 없이 시작할 수 있다. OpenAI 는 카드 등록이 필요하다. 키가 여러 개면 `LLM_PROVIDER` 로 고른다 |
| 비용 | 유료 키는 호출한 만큼 과금된다. 제공처 콘솔에서 사용 한도(예산)를 먼저 정해 두자 |
| 오류가 나면 | `404` 모델 종료·변경 → `LLM_MODEL` · `401` 키 오류 → `.env` 확인 · `429` 한도 → `LLM_CALL_INTERVAL`. 404·401 이 나면 노트북은 이후 호출을 건너뛰고 키 없는 경로로 계속한다 |
| 직접 띄운 서버 | Ollama 등 OpenAI 호환 서버는 `LLM_BASE_URL` · `LLM_MODEL` · `LLM_API_KEY` 로 연결한다 |

> 출판 검증(2026-12-08)에서 OpenAI 로 8개 노트북을 실제로 호출해 확인했다 — 일반 응답·대화·스트리밍·JSON·도구 호출·RAG·평가.
> OpenAI 기본 모델은 `gpt-4o-mini`(2027-01-14 종료 공지)의 공식 대체인 `gpt-6-luna` 이고, `.env` 에 `LLM_MODEL=gpt-4o-mini` 를 적어 이전 모델로
> 실행한 경우도 확인했다. Groq·Google 은 키가 없어 실제 호출로는 확인하지 못했다. 실제 모델의 답변은 제공처와 시점에 따라 달라진다.

---

## 이론편과 대조하는 검산값과 개념

이론편의 "직접 계산해 보기"에서 계산한 값과 다룬 개념을 코드로 확인합니다.
수치 검산은 `assert` 문으로 자동 검증되므로, 값이 어긋나면 즉시 알 수 있습니다.
(출판 검증에서 대조한 전체 항목: [`verification/numerical_verification.tsv`](verification/numerical_verification.tsv))

| 이론편 절 | 값 | 실습 |
|---|---|---|
| 4.2~4.4 | 행렬곱·고유값·SVD·PCA | 2·3장 |
| 8.2 | MSE = 0.18 | 4장 |
| 9.3 | 정확도 0.970 / 무의미 0.910 | 7장 |
| **9.1** | **지니 0 / 0.32 / 0.5** | **9장** |
| 10.3 | 시그모이드 도함수 0.25 | 10장 |
| **10.4** | **2-2-1 역전파 17개 항목** | **11장** ★ |
| **11.1** | **Adam 편향보정** | **13장** |
| **11.3** | **BatchNorm ±1.3416** | **14장** |
| 12.2 | 합성곱 (0, −210) | 15장 |
| 13.4 | LSTM c=0.924 | 16장 |
| 14.3 | Q값 0→5.0→2.25 | 17장 |
| 15.4 | 재파라미터화 4개 값 | 18장 |
| **18.3** | **Attention α=(0.401, 0.198, 0.401)** | **20장** ★ |
| **20.2** | **BPE ((e, s) 빈도 9 공동 최다 → est)** | **26장** |
| 20.5 | 온도별 확률 3개 | 24장 |
| 21.3 | 코사인 1.000/0.995/0.070 | 27장 |
| **22.4** | **LoRA — 해당 행렬 학습 파라미터 0.39% (1/256)** | **32장** ★ |
| **22.5** | **양자화 [-127, -48, 0, 40, 111]** | **33장** |
| **23.3** | **DPO 손실 0.644** | **34장** ★ |
| 24.4 | 영상 토큰 94,080 | 36장 |

---

## 문제가 생기면

| 증상 | 해결 |
|---|---|
| `python` 명령을 찾을 수 없음 (또는 Microsoft Store 가 열림) | PATH 미등록 — 실습 1권 1장 참조. Store 바로가기는 설정 → 앱 → 고급 앱 설정 → 앱 실행 별칭에서 끈다 |
| `torch.cuda.is_available()` False | CPU 버전 설치됨 — 실습 1권 1장 |
| `ModuleNotFoundError` | `pip install -r requirements.txt` |
| VS Code 에서 import 실패 | 인터프리터를 venv 로 지정 |
| 그래프 한글이 네모 (□□□) | 실습 1권 3장 1절 — 폰트 설치 → Matplotlib 캐시 삭제 → 커널 재시작 |
| `Font 'default' does not have a glyph for '\u2212'` 경고 | 로그축 눈금의 마이너스 — 이 저장소의 노트북은 폰트를 `["DejaVu Sans", 한글폰트]` 순서로 지정해 해결했다 (3장 1절). 직접 만든 노트북이면 같은 순서로 지정 |
| API 호출이 `404` (`no longer available` 등) | 모델 종료·변경 — `.env` 에 `LLM_MODEL=<현재 모델 이름>` (25번 노트북 2절 끝 "모델이 사라졌을 때") |
| API 호출이 `429` (한도 초과) | 분당/일일 한도 구분 (실습 1권 25장 8절), `.env` 의 `LLM_CALL_INTERVAL` (25번 노트북 2절), 다른 제공처·로컬 서버 |
| 40번 5절에서 `WinError 10022`, 또는 셀을 다시 실행하면 `[Errno 10048] error while attempting to bind on address` | 책에 실린 코드(고정 포트 8765, 서버를 내리지 않음)를 실행한 경우다 — 저장소의 40번 노트북으로 실행한다 ([정오표](docs/errata.md)). 이미 띄운 서버는 커널을 다시 시작하면 내려간다 |
| 09번을 실행한 커널을 끝낼 때 터미널에 `resource_tracker` … `KeyError` | 실습 결과와 무관한 정리 단계의 메시지다 — 저장소의 09번 노트북(`n_jobs=1`)에서는 나오지 않는다 ([정오표](docs/errata.md)) |
| 터미널 한글이 뒤섞임 (`源吏꾩삤`) | 실습 1권 1장 1-7절 — PowerShell UTF-8 설정 |
| `CUDA out of memory` | 배치 축소 — 실습 2권 7장 |
| `torch.__version__` 이 책·검증 기록과 다름 | 정상 — 설치 명령의 색인에 따라 받는 버전이 다르다 (2026-12 기준 cu128 → 2.11.0, cu130 → 2.14.1, cpu → 2.15.0). 세 버전 모두 44개 실행을 확인했다 ([`verification/pytorch_versions.md`](verification/pytorch_versions.md)) |
| Hugging Face 오류 `429 Too Many Requests` 또는 `could not verify publisher trust status` (모델을 불러오거나 학습할 때) | Hugging Face 허브의 익명 호출 한도(5분에 500회)에 걸린 것이다 — 몇 분 기다렸다 그 셀부터 다시 실행한다. 최신 transformers 는 GPU 에서 허브의 커널(`kernels-community/…`)을 확인하느라 허브를 더 자주 부른다. 자주 걸리면 Hugging Face 무료 계정을 만들어 터미널에서 `hf auth login` 으로 로그인한다 (한도가 커진다 — 노트북을 다시 열 필요 없음) |

자세한 내용은 `setup_check.ipynb` 를 실행하거나 실습 1권 1장을 참조하세요.

---

## 출판 검증 (2026-12-08)

| 항목 | 내용 |
|---|---|
| 검증한 코드 | 이 저장소의 노트북 45개 — 2026-12-08 에 전체를 검증했고, 그 뒤 바뀐 코드(09·40번 등)는 2026-12-21 에 다섯 환경에서 45개 전체를 다시 실행했다 — [`verification/addendum_20261221.md`](verification/addendum_20261221.md) |
| 검증 환경 | Windows 11 · Python 3.13.17·3.14.0 · PyTorch 2.14.1(cu130)·2.11.0(cu128)·2.15.0(CPU) · NVIDIA RTX 4070 Laptop 8GB |
| 실행 방법 | 노트북마다 새 Jupyter 커널로 첫 셀부터 마지막 셀까지 (저장된 출력 없이 새로 실행, assert 를 실제로 실행해 셈) |
| 실행 조합 | Python 3.13 + GPU · 같은 환경에서 GPU 를 숨긴 CPU 실행(노트북마다 새 사본) · Python 3.14 + GPU · 새 clone 에서 `setup.sh` 로 설치한 환경 — GPU PC(PyTorch 2.11.0 cu128)와 GPU 없는 PC(2.15.0 CPU), 최신 패키지 |
| 결과 | 다섯 조합 모두 45개(실습 44 + `setup_check`) 끝까지 실행, 실행된 assert 전부 통과 |
| 실제 외부 API | OpenAI 로 8개 API 노트북 실제 호출 — 기본 모델 `gpt-6-luna`, `.env` 로 지정한 `gpt-4o-mini` 모두 정상 (응답·JSON·스트리밍·도구 호출·RAG·평가) |
| 확인하지 않은 것 | Groq·Google 의 실제 호출(키 없음 — 공식 문서로 모델 상태만 확인), Docker 이미지 빌드·실행(Docker 파일 생성만 확인), macOS·Linux |
| 자세한 기록 | [`verification/`](verification/README.md) — 노트북별 결과, 이론편 대조 검산표, 환경, 재현 스크립트 |
