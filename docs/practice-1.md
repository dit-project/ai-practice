# 실습으로 배우는 인공지능 1 — 소스코드 안내

**손으로 만드는 딥러닝, NumPy에서 Transformer까지** · 1~25장 → 파일 01~25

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

실습 1권은 **책의 장 번호와 파일 번호가 같다** (3장 → `03_…`).
노트북 이름을 누르면 GitHub 에서 바로 열린다. 실행하려면 저장소를 받아 Jupyter 나 VS Code 로 연다.

### 제1부 — 환경과 기초 도구

| 장 | 실습 제목 | 노트북 (파일 번호 = 장 번호) |
|---:|---|---|
| 1장 | 개발 환경 구축과 검증 | [`part1/01_setup_environment.ipynb`](../part1/01_setup_environment.ipynb) |
| 2장 | NumPy 기초 — 벡터와 행렬을 코드로 | [`part1/02_numpy_basics.ipynb`](../part1/02_numpy_basics.ipynb) |
| 3장 | 데이터 시각화 — Matplotlib | [`part1/03_matplotlib_visualization.ipynb`](../part1/03_matplotlib_visualization.ipynb) |
| 4장 | 선형회귀 직접 구현 — NumPy만으로 | [`part1/04_linear_regression_numpy.ipynb`](../part1/04_linear_regression_numpy.ipynb) |
| 5장 | Claude Code 연동 — AI와 함께 코딩하기 | [`part1/05_claude_code_vibe_coding.ipynb`](../part1/05_claude_code_vibe_coding.ipynb) |
| 6장 | 데이터 전처리와 탐색 | [`part1/06_data_preprocessing.ipynb`](../part1/06_data_preprocessing.ipynb) |

### 제2부 — 머신러닝과 신경망

| 장 | 실습 제목 | 노트북 (파일 번호 = 장 번호) |
|---:|---|---|
| 7장 | scikit-learn 지도학습 | [`part2/07_sklearn_supervised.ipynb`](../part2/07_sklearn_supervised.ipynb) |
| 8장 | 비지도학습과 모델 평가 | [`part2/08_sklearn_unsupervised_eval.ipynb`](../part2/08_sklearn_unsupervised_eval.ipynb) |
| 9장 | 결정트리와 앙상블 | [`part2/09_tree_ensemble.ipynb`](../part2/09_tree_ensemble.ipynb) |
| 10장 | 퍼셉트론과 MLP — 직접 만들어 보는 신경망 | [`part2/10_perceptron_mlp_numpy.ipynb`](../part2/10_perceptron_mlp_numpy.ipynb) |
| 11장 | 역전파 직접 구현 | [`part2/11_backprop_numpy.ipynb`](../part2/11_backprop_numpy.ipynb) |

### 제3부 — 딥러닝 학습 기법

| 장 | 실습 제목 | 노트북 (파일 번호 = 장 번호) |
|---:|---|---|
| 12장 | PyTorch 입문 — 텐서와 자동미분 | [`part3/12_pytorch_basics.ipynb`](../part3/12_pytorch_basics.ipynb) |
| 13장 | 최적화 알고리즘 — SGD에서 Adam까지 | [`part3/13_optimizers.ipynb`](../part3/13_optimizers.ipynb) |
| 14장 | 정규화 기법 — 과대적합과 싸우기 | [`part3/14_regularization.ipynb`](../part3/14_regularization.ipynb) |
| 15장 | CNN 실습 — 이미지 분류 | [`part3/15_cnn_practice.ipynb`](../part3/15_cnn_practice.ipynb) |

### 제4부 — 딥러닝 아키텍처

| 장 | 실습 제목 | 노트북 (파일 번호 = 장 번호) |
|---:|---|---|
| 16장 | RNN/LSTM 실습 — 순서가 있는 데이터 | [`part4/16_rnn_lstm_practice.ipynb`](../part4/16_rnn_lstm_practice.ipynb) |
| 17장 | 강화학습 실습 — Q-Learning부터 DQN까지 | [`part4/17_reinforcement_learning.ipynb`](../part4/17_reinforcement_learning.ipynb) |
| 18장 | Autoencoder와 VAE — 생성 모델의 시작 | [`part4/18_autoencoder_vae.ipynb`](../part4/18_autoencoder_vae.ipynb) |
| 19장 | GAN과 Diffusion — 흐릿함을 넘어서 | [`part4/19_gan_diffusion.ipynb`](../part4/19_gan_diffusion.ipynb) |

### 제5부 — Transformer와 LLM

| 장 | 실습 제목 | 노트북 (파일 번호 = 장 번호) |
|---:|---|---|
| 20장 | Attention 직접 구현 | [`part5/20_attention_from_scratch.ipynb`](../part5/20_attention_from_scratch.ipynb) |
| 21장 | Transformer Encoder 직접 구현 | [`part5/21_transformer_encoder.ipynb`](../part5/21_transformer_encoder.ipynb) |
| 22장 | Transformer Decoder와 전체 모델 | [`part5/22_transformer_decoder.ipynb`](../part5/22_transformer_decoder.ipynb) |
| 23장 | Hugging Face 기초 — 사전학습 모델 다루기 | [`part5/23_huggingface_basics.ipynb`](../part5/23_huggingface_basics.ipynb) |
| 24장 | 생성 파라미터와 대화 형식 | [`part5/24_generation_and_chatml.ipynb`](../part5/24_generation_and_chatml.ipynb) |
| 25장 | API로 LLM 사용하기 · API 키 선택 | [`part5/25_llm_api.ipynb`](../part5/25_llm_api.ipynb) |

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

다른 권: [실습 2권 안내 페이지](practice-2.md) — 1~19장, 파일 26~44 · 저장소 전체 안내: [README](../README.md)
