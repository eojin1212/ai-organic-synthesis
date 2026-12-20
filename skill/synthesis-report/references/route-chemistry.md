# 선정 경로의 반응 해석과 검산 기준

Solar가 01을 작성하고 04의 한계와 대조할 때 사용하는 근거다. 아래 계산과 내부 식별자는 본문 문안이 아니다. `raw/`와 `tables/`는 `results/propranolol/` 아래 경로다.

## 경로를 읽는 순서

- `raw/route_reactions.json`의 `steps[].reaction_smiles`는 정방향이다. `raw/aizynth_selected_route.json`의 `metadata.mapped_reaction_smiles`는 **역방향**이다. 목표에서 첫 분해가 S2, 그 아래 중간체 분해가 S1이다. 다음 번호는 후자의 원자 매핑 번호이며 DS·MOPAC 원자 번호와 무관하다.
- 역합성 분석의 선정 경로 설명 직후 `FIG-2`(`report-assets/structures/candidate_1_epichlorohydrin_2step.png`)를 한 번 배치한다. 캡션에는 내부 제목 대신 정방향 단계와 중간체의 관계를 짧게 설명한다. 완전한 실험 반응식이 아니다. 후속 결합 변화 설명을 이어서 배치하며 다음 모델 그림과 연속 배치하지 않는다. 목표 SMILES는 입력 설명의 `{{target.smiles}}`에 유지하고, 재현에는 정방향 JSON을 참조한다. 조건 모델의 필수 입력·출력 표식은 유지한다.
- **단계별 필수 서술 구조:** 본문에서 선정 경로의 두 단계를 설명할 때는 반드시 **단계 기호(S1/S2) → 반응물 두 종 → 형성·소실 결합 → 생성물** 순으로 빠짐없이 연결한다(예: S1은 반응물인 에피클로로히드린과 1-나프톨을 명시하지 않고 생성물만 설명하는 누락 금지).
- **S1**: 에피클로로히드린과 1-나프톨의 반응으로, 에피클로로히드린의 염소가 붙은 메틸렌 탄소와 1-나프톨의 페놀성 산소 사이에 C–O 결합 형성(C8–O9), C8–Cl20 결합 소실, 페놀성 O–H 소실. 생성물은 에폭사이드 고리를 갖는 1-나프틸 글리시딜 에터다. 페놀성 산소의 O-알킬화에 따른 아릴 에터 형성으로 해석한다. 양쪽에 에폭사이드가 있다는 사실은 반응 도중 고리의 개폐 여부나 직접 치환 경로를 확정하지 않는다.
- **S2**: 1-나프틸 글리시딜 에터와 이소프로필아민의 반응으로, 중간체의 말단 에폭사이드 탄소와 이소프로필아민 질소 사이에 C5–N4 결합 형성, 고리의 C5–O7 결합 소실. 이웃 탄소에 남은 산소는 알코올의 OH, 질소는 이차 아민의 NH에 해당한다. 프로프라놀롤 자유염기의 β-아미노 알코올 구조는 아민의 친핵성 에폭사이드 개환과 부합한다. 결합의 순변화로부터 해석하되 실제 공격 순서·양성자 이동 경로·위치선택성은 실험에서 확인한 바 없다.

## 원자수지와 이론적 원자 경제성

- 수치 근거: `raw/step_verification.json`의 반응물·생성물 `formula`, `mw`, `atom_balance_product_minus_reactants`와 `tables/episuite_input_molecules.csv`의 `smiles_input`, `formula`, `mw_g_mol`. 몰질량은 저장된 RDKit 값(g/mol)으로 통일한다. 차이의 부호는 **목표 생성물 − 기재 반응물 합계**다. 본문 산문에서 원자수지 화학식을 적을 때는 유니코드 아래첨자(`C₃H₅ClO`, `C₁₀H₈O`, `C₁₃H₁₃ClO₂`, `C₁₃H₁₂O₂`, `C₃H₉N`, `C₁₆H₂₁NO₂`)로 통일한다(단, `{{target.formula}}` 치환값과 SMILES는 등록 키 원형 유지).
- S1: C₃H₅ClO + C₁₀H₈O의 합 C₁₃H₁₃ClO₂에 비해 목표 C₁₃H₁₂O₂에 H와 Cl이 각각 하나씩 적다. 원자수지상 HCl에 상당하는 차이이며, 형식상 이 조성으로 수지를 맞출 수 있다. 염기와 다른 시약의 종류·소비량이 확정되지 않았으므로 HCl의 실제 생성·방출이나 특정 염 생성을 단정하지 않는다.
- S2: C₁₃H₁₂O₂ + C₃H₉N의 합이 C₁₆H₂₁NO₂와 일치한다. 잔차가 없다는 것은 이 형식식의 원소별 수지가 맞는다는 뜻이다.
- 원자 경제성(AE): 균형식 기준 `100 × ν목표 M목표 / Σ(ν반응물 M반응물)`(%). ν는 화학양론 계수, M은 몰질량이다. 실제 소비되는 화학양론적 시약은 원칙적으로 분모에 포함한다. 여기서는 각 단계에 기록된 주요 반응물 두 종과 목표 생성물 각각 1 mol 기준이며, 미확정 추가 시약은 제외했다. S1에서 남는 H·Cl 조성은 반응물에 이미 포함되므로 분모에 다시 더하지 않는다.
- 내부 검산: S1 `100 × 200.237 / (92.525 + 144.173) = 84.595983…` → `{{ae.S1}}`. S2 `100 × 259.349 / (200.237 + 59.112) = 100` → `{{ae.S2}}`. 두 값을 함께 쓸 때 주요 반응물 기준의 **단계별 이론값**임을 밝힌다. ‘완전 원자 경제성’ 대신 계산 범위와 수치로 표현한다. 실험 수율·선택성·폐기물량·공정 친환경성은 이 지표로 판정할 수 없다.
- 정의·계산 근거 및 본문 인용 연결: 원자 경제성 개념을 본문에 서술할 때 `(Trost, 1991)`을 직접 인용하고 참고문헌에 평문(별표 `*` 금지)으로 연결한다: B. M. Trost, The Atom Economy—A Search for Synthetic Efficiency, Science (1991), https://doi.org/10.1126/science.1962206. 정의·계산 참고 자료인 AQA Chemistry 8462(https://www.aqa.org.uk/subjects/chemistry/gcse/chemistry-8462/specification/subject-content/quantitative-chemistry)와 AQA Chemistry 7405(https://www.aqa.org.uk/subjects/chemistry/a-level/chemistry-7405/specification/subject-content/physical-chemistry)는 **본문에서 실제로 인용한 경우에만** 참고문헌에 수록하고, 본문에서 인용하지 않았으면 참고문헌에 나열하지 않는다.

## 실행 결과와 해석의 경계

- 선정 트리 `metadata.classification`과 `raw/step_verification.json`의 `aizynth_original_label` 모두 S1(39137)·S2(11284)에 `0.0 Unrecognized`가 저장되어 있다. 결측이 아닌 미분류 값이다. 본문에서는 `Unrecognized`의 의미만 설명한다.
- 8-1차 출처 정정: 과거 고정 설명이 선정 트리와 달라 `validation/model_execution_summary.csv`의 AiZynthFinder 한계·근거 경로, `validation/integrated_analysis.md`, `tables/aizynth_vs_synthex_comparison.csv`의 분류 설명을 위 두 원본 라벨에 맞췄다. `scripts/route_labels.py`가 정방향 단계와 템플릿 코드를 대조한다. 요약표는 별도 분류 결과가 아니다. 과거 비교 출력·교수 예시의 라벨은 사용하지 않는다.
- `scripts/verify_route_steps.py`와 `raw/step_verification.json` 대조: RDKit 2023.09.6으로 SMILES 파싱, 정규 SMILES 변환, 분자식·분자량 계산, 수소 추가 후 원소별 차이 계산, 미지정 키랄 중심 확인, SMARTS 작용기 대조를 수행했다. S1에서는 반응물 페놀성 OH·알킬 염화물 및 생성물 아릴 에터·에폭사이드, S2에서는 반응물 에폭사이드·일차 아민 및 생성물 이차 아민·β-아미노 알코올과 에폭사이드 부재를 확인했다. `continuity`의 두 참값은 S1 생성물과 S2 반응물 중 하나의 일치, S2 생성물과 목표 구조의 일치다.
- `verified_reaction_class_ko`와 `bond_change_summary_ko`는 코드에서 `forward_step`에 따라 지정한 설명이다. RDKit이 결합 차이를 자동 추출하거나 반응을 독립적으로 분류한 결과가 아니다. 설명 중 HCl 방출 단정은 위 원자수지 근거로 바로잡는다. 구조 대조는 합성 가능성·실험 성공·메커니즘·수율 검증이 아니다.
- `run_yield_bert_propranolol.py`·`run_drfp_propranolol.py`의 `step_classes`도 사전 작성 설명이다. `analyze_yields.py`가 `tables/yield_applicability_comparison.csv`에 옮긴 `verified_reaction_class_ko`는 수율 모델의 예측이나 추가 검증이 아니다.
