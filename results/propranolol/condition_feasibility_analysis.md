# 반응 조건 예측 비교 · 저장 자료 해석 범위

- 입력: `raw/route_reactions.json`의 S1과 S2 각각의 정방향 반응 SMILES. `raw/askcos_raw.json` 요청 및 `raw/parrot_input.txt`와 대조한다. S1의 H·Cl 조성 차이가 실제 HCl 방출을 입증하지는 않는다.
- 순위·성분·반응 온도·점수: `tables/conditions_top3_comparison.csv`. ASKCOS의 추가 성분은 역할 미구분이며, 성분 선택과 종료의 확률 곱은 조합 길이에도 영향을 받는다. 온도는 별도 회귀 결과다. Parrot 점수는 슬롯별 확률 곱의 자연로그이며 이번 실행에서 온도는 미예측이다.
- S1: ASKCOS 첫 후보는 물–NaH 접촉 시 발열·수소 발생, 첫 두 후보는 DMF–NaH 자체의 열적 위험이 있다. 물–NaOH 조합도 안전성·선택성은 미검증이다. Parrot 상위 세 후보에는 염기가 없어 나프톡사이드 형성에 필요한 조건이 충분한지 불명이다. 하위에는 염기가 있다. 원본의 [EOS]는 조건 성분에서 제외했으며 염기 부재 원인은 미확인이다.
- S2: 두 모델에서 IPA와 MeOH가 각각 첫째와 둘째다. 셋째는 에탄올과 tert-뷰탄올로 다르다. 반응 온도 비교에는 이소프로필아민 순물질의 DB 수록값과 추정값을 구별한다. 혼합계의 기화·압력·안전성을 이 값으로 확정할 수 없다.
- 근거: `raw/parrot_raw.csv`, `condition_analysis_addendum.md`, 프로젝트 루트의 `skill/synthesis-report/references/conditions.md`. 이번 대조는 저장 결과에 대한 사후 해석이며 수율·반응속도·공정 안전성을 검증한 실험이 아니다.
