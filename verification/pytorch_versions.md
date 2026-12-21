# PyTorch 버전 — 설치 경로별 차이와 실행 결과

이 저장소는 PyTorch 를 `requirements.txt` 에 넣지 않고 CUDA 빌드를 골라 따로 설치한다(저장소 규칙). 그래서 설치 경로마다 받는 버전이 다르다.
아래는 2026-12-08 에 PyTorch 색인에서 실제로 받아지는 버전과, 그 환경에서 45개 노트북을 실행한 결과다. 버전을 하나로 맞추려고 올리거나 내리지 않았다 — 각 경로를 있는 그대로 검증했다.

## 설치 경로와 받는 버전

| 설치 경로 | 색인 | torch | torchvision | torchaudio | 이 버전으로 실행한 검증 |
|---|---|---|---|---|---|
| `setup.sh` — NVIDIA GPU 있음 (책·README 기본 경로) | `whl/cu128` | 2.11.0+cu128 | 0.26.0+cu128 | 2.11.0+cu128 | reader-setup |
| `setup.sh` — NVIDIA GPU 없음 | `whl/cpu` | 2.15.0+cpu | 0.29.2+cpu | 2.11.1+cpu | reader-cpu |
| 출판 검증 고정 환경 (`requirements-lock.txt` 와 함께) | `whl/cu130` | 2.14.1+cu130 | 0.29.1+cu130 | (설치 안 함) | final-gpu-seq · final-cpu-ind · final-314-seq |

색인 조회는 `pip install --dry-run --report` 로 했고(작업 폴더의 `logs/dryrun`), 실제 설치 결과는 아래 환경별 표와 같다.

## 환경별 실제 설치와 45개 노트북 실행

| 환경 | Python | torch | 설치 확인 | 45개 노트북 (최종 커밋) |
|---|---|---|---|---|
| final-gpu-seq (기본 GPU) | 3.13.17 | 2.14.1+cu130 | pip 설치 로그·freeze | 45/45 완료 · 코드 셀 712/712 · assert 229/229 |
| final-cpu-ind (기본 CPU, GPU 숨김) | 3.13.17 | 2.14.1+cu130 | 같은 환경 | 45/45 완료 · 코드 셀 712/712 · assert 229/229 |
| final-314-seq (Python 3.14) | 3.14.0 | 2.14.1+cu130 | pip 설치 로그·freeze | 45/45 완료 · 코드 셀 712/712 · assert 229/229 |
| reader-setup (setup.sh, GPU PC) | 3.13.17 | 2.11.0+cu128 | pass1 → 0, pass2 → 0, pass3 (rerun) → 0 · import 24/24 | 45/45 완료 · 코드 셀 712/712 · assert 229/229 |
| reader-cpu (setup.sh, GPU 없는 PC) | 3.13.17 | 2.15.0+cpu | pass1 → 0, pass2 → 0, pass3 (rerun) → 0 · import 24/24 | 45/45 완료 · 코드 셀 712/712 · assert 229/229 |

## 주요 패키지 버전 비교

| 패키지 | 고정 환경 (3.13) | 고정 환경 (3.14) | setup.sh GPU | setup.sh CPU |
|---|---|---|---|---|
| torch | 2.14.1+cu130 | 2.14.1+cu130 | 2.11.0+cu128 | 2.15.0+cpu |
| torchvision | 0.29.1+cu130 | 0.29.1+cu130 | 0.26.0+cu128 | 0.29.2+cpu |
| torchaudio | — | — | 2.11.0+cu128 | 2.11.1+cpu |
| transformers | 5.19.0 | 5.19.0 | 5.27.0 | 5.27.0 |
| sentence-transformers | 6.1.0 | 6.1.0 | 6.3.0 | 6.3.0 |
| peft | 0.21.2 | 0.21.2 | 0.22.0 | 0.22.0 |
| accelerate | 1.15.0 | 1.15.0 | 1.16.0 | 1.16.0 |
| numpy | 2.5.3 | 2.5.3 | 2.5.4 | 2.5.4 |
| pandas | 3.0.5 | 3.0.5 | 3.1.2 | 3.1.2 |
| scipy | 1.18.1 | 1.18.1 | 1.18.1 | 1.18.1 |
| matplotlib | 3.11.2 | 3.11.2 | 3.11.2 | 3.11.2 |
| openai | 3.31.0 | 3.31.0 | 3.66.0 | 3.66.0 |
| fastapi | 0.143.1 | 0.143.1 | 0.165.2 | 0.165.2 |
| uvicorn | 0.53.0 | 0.53.0 | 0.56.0 | 0.56.0 |
| pydantic | 2.13.5 | 2.13.5 | 2.14.4 | 2.14.4 |

고정 환경은 `requirements-lock.txt` 의 버전, setup.sh 환경은 `requirements.txt` 를 그날 최신으로 설치한 버전이다.

## 판단

- 세 PyTorch 버전 모두 설치할 수 있고, 각 버전 환경에서 45개 노트북이 끝까지 실행되며 assert 가 모두 통과했다(위 표).
- 주요 라이브러리의 PyTorch 요구 범위(accelerate ≥ 2.6, transformers 의 torch 선택 설치 ≥ 2.6, sentence-transformers ≥ 2.2, peft ≥ 1.13)를 세 버전 모두 만족한다. torchvision 은 짝이 되는 torch 버전을 고정하므로 같은 색인에서 함께 설치해야 한다.
- 손계산과 대조하는 결정론 값은 버전과 장치에 관계없이 같았다. 학습 결과는 버전·장치에 따라 소수점 아래에서 조금씩 달라진다 ([`key_metrics.tsv`](key_metrics.tsv)) — 책은 학습 결과를 고정 수치로 쓰지 않도록 고쳤다.
- 따라서 `setup.sh` 의 cu128 명령(2.11.0)을 출판 검증 버전(2.14.1)으로 바꿀 필요는 없다. cu128 은 cu130 보다 오래된 드라이버도 지원하므로 책의 기본 명령으로 더 넓은 독자 PC 에서 설치된다. 출판 검증과 똑같은 버전을 원하면 `requirements-lock.txt` 머리말의 cu130 명령을 쓴다.
- 색인의 최신 버전은 시간이 지나면 바뀐다(이 문서는 2026-12-08 기준). 바뀐 버전에서 문제가 생기면 이 표의 버전을 지정해 설치한다 (예: `pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128`).
