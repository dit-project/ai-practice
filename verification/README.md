# 검증 기록

『실습으로 배우는 인공지능』 1·2권 실습 코드(이 저장소)가 실제로 끝까지 실행되는지 확인한 기록이다.
노트북에 저장된 출력은 쓰지 않았다 — 노트북마다 새 Jupyter 커널을 띄워 첫 셀부터 마지막 셀까지 실행하고, 실행된 `assert` 를 세었다.

## 무엇을 확인했나

| 항목 | 내용 |
|---|---|
| 대상 | 실습 44개 + `setup_check.ipynb` = 노트북 45개 (코드 셀 712개) |
| 검증 PC | Windows 11 · Intel Core Ultra 9 185H · RAM 64GB · NVIDIA RTX 4070 Laptop 8GB |
| 실행 조합 (5) | Python 3.13 + GPU · 같은 환경에서 GPU 를 숨긴 CPU 실행(노트북마다 새 사본) · Python 3.14 + GPU · 새로 받은 사본에서 `setup.sh` 로 설치한 환경(GPU) · 같은 방법의 CPU 환경 |
| 처음 검증한 날 | 2026-12-08 — 다섯 조합 모두 45개 실행 |
| 마지막으로 다시 실행한 날 | 2026-12-21 — 09·40번 코드 수정 뒤 다섯 조합 모두 45개 다시 실행 ([`addendum_20261221.md`](addendum_20261221.md)) |
| 실제 외부 API | OpenAI 로 API 노트북 8개를 실제 호출해 확인 (2026-12-08) — [`api_model_survey.md`](api_model_survey.md) |

## 결과 (2026-12-21 재실행)

| 실행환경 | 조건 | 완료 | 코드 셀 | assert (실행 = 통과) | 그림 | 시간 |
|---|---|---|---|---|---|---|
| 기본 GPU | Python 3.13.17 · PyTorch 2.14.1+cu130 · GPU · 순차 | 45/45 | 712/712 | 229 = 229 | 150 | 1517초 |
| 기본 CPU | Python 3.13.17 · PyTorch 2.14.1+cu130 · GPU 숨김 · 노트북마다 새 사본 | 45/45 | 712/712 | 229 = 229 | 150 | 1972초 |
| Python 3.14 | Python 3.14.0 · PyTorch 2.14.1+cu130 · GPU · 순차 | 45/45 | 712/712 | 229 = 229 | 150 | 1586초 |
| setup.sh GPU (독자 설치) | PyTorch 2.11.0+cu128 · 2026-12-08 설치 당시 최신 패키지 · GPU · 순차 | 45/45 (다시 실행 1건 포함) | 712/712 | 229 = 229 | 150 | 1152초 |
| setup.sh CPU (독자 설치) | PyTorch 2.15.0+cpu · 2026-12-08 설치 당시 최신 패키지 · 순차 | 45/45 | 712/712 | 229 = 229 | 150 | 1852초 |
| **합계** | 다섯 환경 | **225/225** | **3,560/3,560** | **1,145 = 1,145** | 750 | |

- 노트북별 수치: [`results/addendum_20261221/summary.tsv`](results/addendum_20261221/summary.tsv)
- 이론편 손계산 값과의 대조: [`numerical_verification.tsv`](numerical_verification.tsv), 환경별 주요 값: [`results/addendum_20261221/key_metrics.tsv`](results/addendum_20261221/key_metrics.tsv)
- 학습 결과(정확도·손실)와 시간 값은 환경과 실행마다 조금씩 다르다. 손계산과 대조하는 결정론 값은 모든 환경에서 같다.

## 확인하지 않은 것

- Groq·Google 의 실제 API 호출 (키 없음 — 공식 문서로 모델 상태만 확인)
- Docker 이미지 빌드·실행 (40번이 만드는 Docker 파일의 생성과 내용만 확인)
- Linux·macOS 에서의 전체 실행, Python 3.10~3.12

## 파일 안내

| 파일 | 내용 |
|---|---|
| [`addendum_20261221.md`](addendum_20261221.md) | 09·40번 수정의 원인·수정 전후 비교·집중 시험, 2026-12-21 전체 재실행 |
| [`notebook_execution_results.tsv`](notebook_execution_results.tsv) · `.json` | 2026-12-08 검증의 노트북별·환경별 실행 결과 |
| [`numerical_verification.tsv`](numerical_verification.tsv) | 이론편 값·개념과 실행 출력의 대조표 |
| [`theory_reference_map.tsv`](theory_reference_map.tsv) | 노트북이 가리키는 이론편 절과 이론편 차례의 대응 |
| [`key_metrics.tsv`](key_metrics.tsv) · [`regression_comparison.tsv`](regression_comparison.tsv) · [`assertion_validation.json`](assertion_validation.json) · [`warnings_summary.tsv`](warnings_summary.tsv) | 2026-12-08 검증의 주요 값, 수정 전후 비교, assert 집계, 경고 요약 |
| [`optional_feature_results.tsv`](optional_feature_results.tsv) | 선택 기능(실제 4비트 QLoRA 학습, 실제 API, 40번 서버 등)의 확인 결과 |
| [`api_model_survey.md`](api_model_survey.md) | 외부 API 모델의 상태 조사와 실제 호출 결과 |
| [`environment_manifest.json`](environment_manifest.json) · [`package_versions.txt`](package_versions.txt) · [`pytorch_versions.md`](pytorch_versions.md) | 검증 환경, 패키지 버전, PyTorch 버전별 확인 |
| [`checksums.sha256`](checksums.sha256) | 검증한 소스 파일과 이 폴더 기록의 SHA-256 |
| `results/` | 날짜별 실행 결과 원본 (`addendum_20261211` 은 Linux·CPU 한 곳에서의 재실행, `addendum_20261214`·`addendum_20261221` 은 Windows 재실행) |
| `scripts/` | 실행기(`run_notebooks.py`)와 검사 도구 |

결과 파일에 나오는 커밋 ID 는 공개 전 작업 저장소의 것이며 이 저장소의 이력에는 없다. 파일이 같다는 것은 `checksums.sha256` 의 해시로 확인한다.
`scripts/` 의 실행 스크립트 가운데 일부는 공개본에 없는 도구(책 원문과 대조하는 시험 등)를 부르는 줄이 남아 있다 — 기록으로 둔 것이며, 아래 재현 방법에는 필요하지 않다.

## 다시 실행해 보려면

```bash
pip install -r requirements.txt nbclient          # PyTorch 는 먼저 따로 설치 (최상위 README)
python verification/scripts/run_notebooks.py --repo . --out _verify_out --mode gpu --label my-run --source-sha local
```

- `--mode cpu` 는 GPU 없이 실행한 것으로 기록만 한다. GPU 를 숨기려면 환경 변수 `CUDA_VISIBLE_DEVICES=-1` 을 준다.
- `--only 09,40` 처럼 번호를 주면 그 노트북만 실행한다 (`00` 은 `setup_check`).
- 01번과 42번은 `utils/` 의 파일을 다시 쓴다. 저장소 사본을 따로 만들어 실행하는 편이 안전하다.
