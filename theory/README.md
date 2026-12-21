# 이론으로 배우는 인공지능 — 역사부터 에이전트까지, 손으로 계산하며 읽는 원리

이론편의 차례다. 본문은 책에 있고 이 저장소에는 싣지 않는다.
실습 노트북(`part1`~`part8`)이 「이론편 N.M절」로 가리키는 절을 여기서 찾을 수 있다.

## 차례

- 프롤로그

### 제1장. 서론: 인공지능이란 무엇인가

- 1.1 인공지능의 정의와 범위
- 1.2 인공지능·머신러닝·딥러닝의 관계
- 1.3 AI를 이루는 학문적 기반
- 1.4 지능형 에이전트 관점: 지각-사고-행동의 틀
- 1.5 AI가 다루는 문제 영역의 지도
- 1.6 AI를 둘러싼 흔한 오해

### 제2장. AI의 역사 I — 태동기부터 1차 AI Winter까지

- 2.1 계산 기계와 튜링의 질문(Turing Test)
- 2.2 다트머스 회의(1956)와 ‘Artificial Intelligence’ 용어의 등장
- 2.3 초기 신경망 연구와 Perceptron
- 2.4 Perceptron의 한계 — Minsky·Papert의 비판과 XOR 문제
- 2.5 1차 AI Winter: 원인과 결과

### 제3장. AI의 역사 II — 지식 기반 시대부터 현대 AI까지

- 3.1 Expert System의 부상과 지식공학
- 3.2 2차 AI Winter: Expert System의 한계
- 3.3 연결주의의 재부상 — Backpropagation의 재발견
- 3.4 Deep Learning 부흥의 세 조건: 데이터·연산력·알고리즘
- 3.5 2010년대 이후 흐름 개관: Deep Learning에서 생성형 AI, Agent까지

### 제4장. AI를 위한 수학 I — 선형대수

- 4.1 벡터·행렬: AI가 데이터를 표현하는 언어
- 4.2 행렬 연산의 기하학적 의미
- 4.3 고유값ㆍ고유 벡터와 ‘방향’의 의미
- 4.4 SVD와 차원 축소의 수학적 배경
- 4.5 선형대수가 신경망 연산에 쓰이는 방식

### 제5장. AI를 위한 수학 II — 미적분과 최적화

- 5.1 미분이 AI에서 갖는 의미: 변화율과 학습
- 5.2 편미분과 그래디언트(Gradient)
- 5.3 연쇄법칙(Chain Rule)과 역전파의 수학적 기초
- 5.4 경사하강법의 원리와 변형
- 5.5 볼록/비볼록 최적화와 국소해 문제

### 제6장. AI를 위한 수학 III — 확률·통계·정보이론

- 6.1 확률의 기본 개념과 조건부 확률
- 6.2 확률분포와 베이즈 정리
- 6.3 최대우도추정(MLE)과 손실함수의 관계
- 6.4 엔트로피와 정보이론 기초
- 6.5 KL Divergence · Cross Entropy — 생성 모델과 LLM 학습의 수학적 배경

### 제7장. Symbolic AI — 지식 표현과 추론

- 7.1 규칙·논리 기반 추론의 기본 개념
- 7.2 지식 표현 방식: Semantic Network, Frame, Ontology
- 7.3 Expert System의 구조: 지식베이스와 추론 엔진
- 7.4 Symbolic AI의 성과와 한계
- 7.5 Symbolic AI가 현대 AI(지식그래프·RAG·Agent)에 남긴 유산

### 제8장. Machine Learning 기초 — 지도학습과 비지도학습

- 8.1 Machine Learning의 정의와 Symbolic AI와의 차이
- 8.2 지도학습: 회귀와 분류
- 8.3 비지도학습: 군집화와 차원 축소
- 8.4 Bias-Variance Trade-off와 일반화
- 8.5 Overfitting/Underfitting과 정규화의 필요성

### 제9장. Machine Learning 심화 — 앙상블, 모델 평가와 검증

- 9.1 결정 트리와 앙상블 기법(Bagging/Boosting/Random Forest)
- 9.2 SVM과 커널 방법의 원리
- 9.3 모델 평가 지표: Accuracy, Precision/Recall, F1, ROC-AUC
- 9.4 교차검증과 하이퍼파라미터 튜닝
- 9.5 전통적 ML의 한계와 Deep Learning 등장 배경

### 제10장. Deep Learning 기초 — 퍼셉트론에서 역전파까지

- 10.1 인공 뉴런과 퍼셉트론의 구조
- 10.2 다층 퍼셉트론(MLP)과 비선형성의 필요성
- 10.3 활성화 함수: Sigmoid에서 ReLU까지
- 10.4 역전파(Backpropagation) 알고리즘의 원리
- 10.5 신경망의 표현력과 깊이의 역할
- 10.6 손실함수 설계와 전체 학습 흐름

### 제11장. Deep Learning 심화 — 최적화와 정규화 기법

- 11.1 경사하강법의 변형: SGD, Momentum, Adam
- 11.2 Vanishing/Exploding Gradient 문제
- 11.3 정규화 기법: Dropout, Batch Normalization, Weight Decay
- 11.4 가중치 초기화 전략과 학습 안정성
- 11.5 학습률 스케줄링 — 시간에 따라 달라지는 보폭
- 11.6 학습을 실제로 돌리는 단위 — 에폭·배치·데이터 분할
- 11.7 Deep Learning이 CNN/RNN으로 분화하는 배경

### 제12장. CNN — 합성곱 신경망과 컴퓨터 비전

- 12.1 완전연결 신경망의 이미지 처리 한계
- 12.2 합성곱(Convolution) 연산의 원리와 의미
- 12.3 Pooling과 계층적 특징 추출
- 12.4 대표 아키텍처의 발전: LeNet → AlexNet → VGG → ResNet
- 12.5 전이학습 — 남의 모델을 내 것으로
- 12.6 분류를 넘어서 — 객체 검출과 분할
- 12.7 CNN의 성과와 한계 — 왜 시퀀스 데이터엔 부적합한가

### 제13장. RNN/LSTM — 순차 데이터 모델링

- 13.1 순차 데이터와 시간적 의존성 문제
- 13.2 RNN의 구조와 순환 연산
- 13.3 Vanishing Gradient와 장기 의존성의 어려움
- 13.4 LSTM/GRU — 게이트 메커니즘을 통한 해결
- 13.5 Seq2Seq의 응용과 생성 전략 — Beam Search
- 13.6 RNN 계열의 한계: 병렬화 불가능성과 Attention의 필요성

### 제14장. 강화학습 (Reinforcement Learning)

- 14.1 강화학습의 기본 틀: 에이전트·환경·보상
- 14.2 마르코프 결정 과정(MDP)
- 14.3 가치 기반 방법: Q-Learning과 Value Function
- 14.4 정책 기반 방법: Policy Gradient
- 14.5 AlphaGo와 AlphaZero — 탐색과 학습의 결합
- 14.6 Deep RL에서 RLHF로 이어지는 흐름

### 제15장. 생성 모델 I — Autoencoder와 VAE

- 15.1 생성 모델이란 무엇인가: 판별 모델과의 차이
- 15.2 Autoencoder의 구조와 표현 학습
- 15.3 잠재 공간(Latent Space)의 개념
- 15.4 VAE: 확률적 잠재변수와 변분추론
- 15.5 Autoencoder의 변형들 — 무엇을 더 요구할 것인가
- 15.6 VAE의 한계와 GAN 등장 배경

### 제16장. 생성 모델 II — GAN과 Diffusion Model

- 16.1 GAN의 구조: 생성자 · 판별자의 적대적 학습
- 16.2 GAN 학습의 불안정성과 개선 기법
- 16.3 Diffusion Model의 원리: Noising과 역과정
- 16.4 GAN과 Diffusion 비교
- 16.5 조건부 생성 — 원하는 것을 만들게 하려면
- 16.6 생성 모델에서 LLM 기반 생성으로의 연결고리

### 제17장. Attention Mechanism

- 17.1 RNN 기반 Seq2Seq와 정보 병목 문제
- 17.2 Attention 등장 배경과 기본 아이디어
- 17.3 Query, Key, Value 개념과 연산 과정
- 17.4 Attention Score와 가중합의 의미
- 17.5 Self-Attention으로의 확장

### 제18장. Transformer 아키텍처

- 18.1 RNN을 배제한 아키텍처의 필요성 — 병렬화 문제
- 18.2 Transformer 전체 구조 개관 (Encoder-Decoder)
- 18.3 Scaled Dot-Product Attention
- 18.4 Multi-Head Attention의 원리
- 18.5 마스킹과 Positional Encoding
- 18.6 Feed-Forward, Residual Connection, Layer Normalization
- 18.7 Transformer 이후의 효율화 시도
- 18.8 Transformer가 이후 AI 발전에 미친 영향

### 제19장. Foundation Model과 LLM의 등장

- 19.1 Pretraining-Finetuning 패러다임의 등장
- 19.2 BERT와 GPT — Encoder 중심/Decoder 중심 접근의 분화
- 19.3 Foundation Model 개념과 등장 배경
- 19.4 Scaling Law — 모델 크기 · 데이터 · 연산량의 관계
- 19.5 사전학습 데이터 — 무엇을 얼마나 먹일 것인가
- 19.6 Emergent Ability 논의와 그 한계

### 제20장. LLM 아키텍처, 스케일링, Embedding

- 20.1 GPT 계열 아키텍처의 세부 구조
- 20.2 Tokenization — 텍스트를 다루는 단위의 문제
- 20.3 Embedding의 개념과 의미 공간
- 20.4 Context Window와 긴 시퀀스 처리의 어려움
- 20.5 디코딩 전략 — 다음 토큰을 어떻게 고를 것인가
- 20.6 대화 형식과 역할 구분
- 20.7 대표 LLM 발전 흐름 개관(공식 자료 기준)

### 제21장. RAG — 검색 증강 생성 (Retrieval-Augmented Generation)

- 21.1 LLM의 한계 — Hallucination과 지식의 최신성 문제
- 21.2 RAG의 기본 구조: Retriever와 Generator
- 21.3 벡터 검색과 유사도 기반 검색의 원리
- 21.4 RAG 파이프라인 설계 이슈 (Chunking, Reranking)
- 21.5 RAG의 평가 — 무엇이 잘못됐는지 어떻게 아는가
- 21.6 RAG의 한계와 발전 방향

### 제22장. Fine-Tuning / Post-Training — SFT, LoRA, QLoRA

- 22.1 Pretraining만으로 부족한 이유 — Instruction Following의 필요성
- 22.2 SFT(Supervised Fine-Tuning)의 원리
- 22.3 전체 파인튜닝의 비용 문제와 PEFT의 등장
- 22.4 LoRA — 저차원 행렬을 통한 효율적 학습
- 22.5 QLoRA — 양자화와 결합한 메모리 효율화
- 22.6 PEFT의 다른 갈래들 — 프롬프트를 학습시키기

### 제23장. 정렬과 추론 — RLHF, DPO, GRPO, Reasoning

- 23.1 정렬(Alignment)의 필요성 — 유용성과 안전성
- 23.2 RLHF — 인간 피드백 기반 강화학습의 구조
- 23.3 DPO — RL 없이 선호도를 학습하는 접근
- 23.4 GRPO와 최신 정렬 기법의 흐름
- 23.5 정렬의 안전성 측면 — 무해성을 어떻게 가르칠 것인가
- 23.6 Reasoning 모델 — Chain-of-Thought와 추론 능력 강화

### 제24장. Multimodal AI

- 24.1 Multimodal의 개념과 왜 필요한가
- 24.2 Vision-Language 모델의 구조 (ViT, CLIP)
- 24.3 이미지-텍스트 정렬(Alignment)의 원리
- 24.4 오디오 · 비디오로의 확장
- 24.5 Multimodal LLM의 현재와 과제

### 제25장. AI Agent, MCP, Multi-Agent — 그리고 미래 AI

- 25.1 AI Agent란 무엇인가 — LLM에서 Agent로
- 25.2 Tool Use와 함수 호출의 원리
- 25.3 MCP — 표준화된 도구 연결
- 25.4 Multi-Agent 시스템의 구조와 협업
- 25.5 AI Agent의 평가와 한계
- 25.6 LLM Serving과 운영 — 만든 것을 서비스로

- 에필로그

## 실습서와의 대응

- 실습 노트북 머리말의 「이론편 대응」과 본문의 「이론편 N.M절」은 위 차례의 절 번호를 가리킨다.
- 『실습으로 배우는 인공지능 1』 1~25장은 저장소 파일 `01`~`25`, 『실습으로 배우는 인공지능 2』 N장은 파일 `N+25`다 (예: 실습 2권 7장 = `part6/32_lora_qlora.ipynb`).
- 장별 이론편 대응 절은 저장소 [README](../README.md)의 「전체 목차」 표에 정리했다.
- 인쇄 쪽수는 최종 조판 뒤에 정해지므로 이 차례에는 싣지 않는다.
