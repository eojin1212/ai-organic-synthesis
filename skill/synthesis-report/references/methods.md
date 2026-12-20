# 분석 설계와 다중 도구 연계 흐름

본 연구는 프로프라놀롤 자유염기 단일 표적에 필수 AI 모델 여섯 종과 계산화학·구조·물성 도구 세 종을 6단계 순차·교차 검증 흐름으로 결합하였다. `## 연구 방법`에서는 각 도구의 작동 원리와 분석 목적을 간결히 설명하고, 상세 수치와 결과 해석은 각 결과 절에 맡긴다.

1. **역합성 경로 탐색 (AiZynthFinder, SynthEx)**: 템플릿 기반 MCTS(USPTO 확장·필터 정책, ZINC 재고)와 다중 에이전트 LLM 전략 설계를 병행해 결합 절단 순서를 비교한다. 선정 경로의 정방향 두 단계가 S1(글리시딜 에터 형성)과 S2(에폭사이드 아민 개환)다.
2. **반응 조건 추천 (ASKCOS v2 FP, Parrot)**: S1·S2 정방향 반응 SMILES를 입력해 ASKCOS(Morgan 지문 기반 빔 탐색·별도 온도 회귀)와 Parrot(BERT 인코더–Transformer 디코더 고정 5슬롯 예측, 이번 실행 `use_temperature=false`)의 조건을 대조한다.
3. **수율 모델 적용성 평가 (Yield-BERT, DRFP+RF)**: 조건 성분이 빠진 S1·S2 반응 SMILES를 서로 다른 C–N 커플링 학습군 모델에 입력해 적용 범위(OOD)와 모델 개선 방향을 진단한다.
4. **전자적 특성 계산 (MOPAC 23.2.5 PM7)**: 다섯 중성 물질(RDKit ETKDGv3 20배좌 중 MMFF94 최저 구조)을 기상 중성 단일항 PM7으로 최적화해 생성열·프론티어 궤도·쌍극자·부분 전하를 산출한다.
5. **입체 접근성 시각화 (BIOVIA Discovery Studio Visualizer 2025)**: PM7 최적화 좌표에 RDKit 결합을 보존한 다섯 구조의 공·막대, CPK, 반투명 Solvent Surface 화면을 정성적으로 관찰한다.
6. **물성 및 조건 대조 (US EPA EPI Suite Web BETA)**: 다섯 물질의 중성 SMILES·CAS 조회로 순물질 물성·환경거동 지표를 확보하고 ASKCOS 온도와 사후 대조한다.

## 의존성과 평가 한계의 구분

- **도구 간 의존성**: SynthEx 말단 확장은 내장 AiZynthFinder를 호출하고, Discovery Studio는 PM7 기상 단일 배좌 좌표를 공유하며, 조건 추천 결과는 수율 모델 입력에 병합되지 않았다.
- **개별 평가 데이터 한계**: Yield-BERT 평가 분할의 체크포인트 선택 겸용과 DRFP+RF 학습·평가 간 고유 문자열 `{{drfp.shared}}`종 중복은 개별 벤치마크 분할 한계이며 두 수율 모델 간 독립성 문제와 구별된다.

근거: validation/model_execution_summary.csv, validation/harness_environment_survey.md, results/propranolol/raw/route_reactions.json.
