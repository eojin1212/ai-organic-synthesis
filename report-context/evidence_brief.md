# 실행 자료 색인 · 인용 전 조회 유형과 단계 확인
validation/model_execution_summary.csv · model_name 및 아래 원래 열 이름 기준. raw_evidence_paths는 저장된 실행 근거.
원자료/비식별 실행 사본 > 정제표 > 설명 메모. 표식 값은 required_facts.json 기준. 미등록 수치 직접 입력 금지.

## AiZynthFinder
- tool_group: 필수 AI 모델 (1/6)
- model_name: AiZynthFinder
- version_or_commit: v4.4.1 (RDKit 2023.09.6, ONNXRuntime 1.31.1)
- official_repo_or_url: https://github.com/MolecularAI/aizynthfinder
- runtime_env_and_checkpoint: synth_env (Python 3.12.10 CPU) | USPTO 확장·필터 ONNX 정책 + ZINC 재고(17,422,831종) + Run2 문서화 카탈로그 1종(에피클로로히드린)
- training_data_and_scope: USPTO 특허 반응 템플릿 기반 MCTS 역합성 탐색
- input_data: 프로프라놀롤 SMILES (CC(C)NCC(O)COc1cccc2ccccc12, 입체 미지정)
- actually_executed: 예 (신규 실행 2회: Run 1 기본, Run 2 카탈로그 보충+300회)
- elapsed_time: Run 1: 13.11s / Run 2: 35.82s
- key_outputs: Run 1: 총 107경로(해결 36), Run 2: 총 305경로(해결 76); Run 2 후보 1(Route #3) 에피클로로히드린 2단계 경로 채택(점수 0.9940)
- success_and_failure_record: Run 1·2 모두 성공. 단, Run 1 기본 ZINC에는 에피클로로히드린이 누락되어 해당 2단계 경로가 미해결이었음
- performance_metrics: 경로 점수(Run 2 후보 1: 0.9940, 최상위 1단계: 0.9976), 정책 확률(S1: 0.8419, S2: 0.3531) — 수율·실험 성공확률 아님
- key_limitations: 경로 점수≠실험 성공확률; 선정 경로 S1·S2 템플릿: 0.0 Unrecognized(미분류); Run 1→2 반복횟수·재고 동시 변경으로 개별 효과 미분리; 재고 기록≠실시간 구매 가능
- raw_evidence_paths: evidence/raw/aizynth_execution_metadata.json; results/propranolol/raw/aizynth_extended_summary.json; results/propranolol/raw/route_reactions.json; results/propranolol/raw/aizynth_selected_route.json; results/propranolol/raw/step_verification.json

## SynthEx
- tool_group: 필수 AI 모델 (2/6)
- model_name: SynthEx
- version_or_commit: v0.1.0 (e4ff392ef0e9bdd58799922444901d6e76e5e6fd+dirty)
- official_repo_or_url: https://github.com/schwallergroup/synthex/tree/e4ff392ef0e9bdd58799922444901d6e76e5e6fd
- runtime_env_and_checkpoint: synth_env (Python 3.12.10) | AIMy/FactChat Gateway API + gemini-3.1-pro-preview + 내장 AiZynthFinder
- training_data_and_scope: 전략 생성·경로 구성, 조건부 검토·수정, LLM 평가 및 별도 말단 경로 확장
- input_data: 프로프라놀롤 SMILES (CC(C)NCC(O)COc1cccc2ccccc12), strategy_count=2, max_llm_calls=20
- actually_executed: 실행 완료(live_execute); 별도 사전 점검 제외
- elapsed_time: 286.09s (LLM 호출 시도 12회, 응답 성공 11회, 상한 20회)
- key_outputs: Analyst 타당성 등급: 전략 1: excellent; 전략 2: infeasible
- success_and_failure_record: 전체 5단계 완료; 전략 2 검토 중 10번째 호출 HTTP 400(review_failed), 최초 경로 유지
- performance_metrics: Analyst 종합·타당성·친환경성 순(각 10점 만점, 개별 출력): 전략 1: 9·10·8; 전략 2: 2·1·4
- key_limitations: 정성 평가로 실험 수율·성공 확률·환경영향 측정값과 다름; 내장 AiZynthFinder 확장의 비독립성
- raw_evidence_paths: evidence/raw/synthex_execution_metadata.json; evidence/raw/synthex_run/manifest.json; results/propranolol/raw/synthex_rdkit_verification.json; results/propranolol/raw/synthex_run/strategies.json; results/propranolol/raw/synthex_run/routes.json; results/propranolol/raw/synthex_run/reviewed_routes.json; results/propranolol/raw/synthex_run/analyses.json; results/propranolol/raw/synthex_run/stitched_routes.json

## ASKCOS
- tool_group: 필수 AI 모델 (3/6)
- model_name: ASKCOS context_recommender v2 FP
- version_or_commit: Docker image registry.gitlab.com/mlpds_mit/askcosv2/askcos2_core/context_recommender:1.0-cpu (Docker Docker version 29.7.2, build a7dcaa6)
- official_repo_or_url: https://gitlab.com/mlpds_mit/askcosv2/context_recommender
- runtime_env_and_checkpoint: 로컬 Docker 컨테이너 context_recommender (127.0.0.1:9901, CPU) | 내장 FP 체크포인트
- training_data_and_scope: 반응물·생성물 Morgan 지문 기반 성분 조합 추천 및 별도 온도 회귀; 실행 이미지의 학습 자료 구성 미확인
- input_data: 선정 2단계 반응 SMILES (S1, S2), reagents=[], n_conditions=3
- actually_executed: 예 (실제 로컬 API 추론 실행 완료)
- elapsed_time: 30.79s (S1: 30.56s, S2: 0.23s)
- key_outputs: S1 Top-3: DMF+H2O+NaH(17.40°C, 0.0120), DMF+NaH(18.13°C, 0.0116), H2O+NaOH(38.92°C, 0.0093) | S2 Top-3: IPA(56.46°C, 0.1838), MeOH(45.73°C, 0.1772), EtOH(56.75°C, 0.0908)
- success_and_failure_record: S1·S2 모두 HTTP 200 성공 (실패 없음)
- performance_metrics: 조건 성분 선택 및 종료의 조건부 확률 곱; 조합 길이의 영향 가능, 온도 정확도·실험 성공률과 구별
- key_limitations: S1 물–NaH 발열·수소 및 DMF–NaH 열위험; 추가 성분 역할·amt의 실험 단위 미확인
- raw_evidence_paths: results/propranolol/raw/askcos_raw.json; evidence/raw/askcos_execution_metadata.json; results/propranolol/tables/conditions_top3_comparison.csv

## Parrot
- tool_group: 필수 AI 모델 (4/6)
- model_name: Parrot (USPTO-Condition)
- version_or_commit: commit 0fb2325567e2 (torch 2.15.0, transformers 4.49.0)
- official_repo_or_url: https://github.com/wangxr0526/Parrot
- runtime_env_and_checkpoint: synth_env (CPU) | Parrot/outputs/Parrot_train_in_USPTO_Condition_enhance (config_inference_use_uspto.yaml)
- training_data_and_scope: USPTO-Condition 체크포인트; BERT 인코더와 Transformer 디코더로 조건 슬롯 예측
- input_data: 선정 2단계 반응 SMILES (S1, S2) 텍스트 파일 (parrot_input.txt)
- actually_executed: 예 (실제 로컬 추론 실행 완료)
- elapsed_time: 39.28s
- key_outputs: S1 상위 세 후보: 물·아세톤·DMF 각각 단독; S2: IPA·MeOH·t-BuOH 순
- success_and_failure_record: 추론 완료; 고정 길이 출력의 [EOS]는 성분 집계에서 제외
- performance_metrics: 다섯 출력 위치의 누적 확률에 대한 자연로그; 동일 입력 내 후보 순위용
- key_limitations: 이번 실행 온도 미예측(use_temperature=false); S1 상위 세 후보에 염기 없음, 원인 미확인
- raw_evidence_paths: results/propranolol/raw/parrot_raw.csv; evidence/raw/parrot_execution_metadata.json; results/propranolol/condition_analysis_addendum.md

## Yield-BERT
- tool_group: 필수 AI 모델 (5/6)
- model_name: Yield-BERT (rxn_yields)
- version_or_commit: rxn_yields v0.0.1 (commit d9e6b87ce1b8, rxnfp 0.0.7)
- official_repo_or_url: https://github.com/rxn4chemistry/rxn_yields
- runtime_env_and_checkpoint: synth_env (CPU) | yield_prediction_results/yield_bert_buchwald_hartwig_ckpt (재학습 없음)
- training_data_and_scope: rxnfp 사전학습 후 Buchwald–Hartwig HTE FullCV_01 수율 회귀 미세조정: 학습 2,767건·평가 1,188건
- input_data: 프로프라놀롤 S1·S2 반응 SMILES (조건 성분 미포함) + 학습 범위 내 Buchwald-Hartwig 대조군 6건
- actually_executed: 예 (기존 체크포인트로 대조군 6건 및 S1·S2 실제 추론 완료)
- elapsed_time: 1.79s
- key_outputs: S1·S2 모두 OOD 진단 전용. 유효 수율 적용 불가, 전체 수율 미산정
- success_and_failure_record: 실행 성공. 학습 범위 외 반응으로 신뢰 가능한 수율 산정 불가 판정
- performance_metrics: 기존 수업 평가 R²=0.8821, MAE=6.68%p. 평가 분할을 체크포인트 선택에도 사용. 프로젝트에서는 그중 6건 추론 확인
- key_limitations: 별도 독립 검증 분할 미확인. S1·S2는 미세조정 반응군 밖이며 조건 성분 미포함
- raw_evidence_paths: evidence/raw/yieldbert_route_results.json; evidence/raw/yieldbert_execution_metadata.json; results/propranolol/tables/yield_applicability_comparison.csv

## DRFP
- tool_group: 필수 AI 모델 (6/6)
- model_name: DRFP + Random Forest
- version_or_commit: drfp v0.2.6 (scikit-learn 1.9.1)
- official_repo_or_url: https://github.com/reymond-group/drfp
- runtime_env_and_checkpoint: synth_env (CPU) | yield_prediction_results/drfp_az_rf_model.joblib (1000 trees, 재학습 없음)
- training_data_and_scope: AstraZeneca ELN C–N 커플링 (Fold 1: 학습 525 / 평가 225). HTE와 별도 자료. DRFP 2048비트 지문으로 RF 회귀
- input_data: 조건 성분 없는 S1·S2 및 AZ ELN 평가 분할 225건(대표 대조 3건 포함)
- actually_executed: 예 (저장 RF로 225건 재평가, 그중 3건 별도 점검 및 S1·S2 추론)
- elapsed_time: 30.51s
- key_outputs: 두 단계 모두 OOD 진단 전용. 최대 Tanimoto는 표현 의존적 보조 자료이며 판정 임계값은 미확인
- success_and_failure_record: 실행 성공. 학습 범위 외 반응으로 신뢰 가능한 수율 산정 불가 판정
- performance_metrics: 저장 RF로 AZ ELN Fold 1 평가 분할 전체 재평가: R²=0.2906, MAE=19.86%p. 기존 기록과 표시 정밀도에서 일치
- key_limitations: 분할 간 같은 입력 문자열 존재. 트리 간 표준편차는 산포이며 보정된 예측구간이 아님. 단계별·전체 수율 미산정
- raw_evidence_paths: evidence/raw/drfp_route_results.json; evidence/raw/drfp_heldout_metrics.json; results/propranolol/yield_analysis_addendum.md

## MOPAC
- tool_group: 추가 분석 도구 (1/3)
- model_name: MOPAC (PM7 양자화학)
- version_or_commit: MOPAC version 23.2.5 (License: Apache-2.0)
- official_repo_or_url: https://github.com/openmopac/mopac
- runtime_env_and_checkpoint: synth_env Python·RDKit 2023.09.6 → 로컬 mopac.CMD | PM7 PRECISE CHARGE=0 SINGLET GRAPHF (기상 중성 단일항)
- training_data_and_scope: 반경험적 양자화학(PM7) 기상 구조 최적화 및 전자적 특성 계산
- input_data: 5개 물질 RDKit ETKDGv3(20 conformers, seed=42)→MMFF94 최저 에너지 초기 3D 구조
- actually_executed: 예 (5종 각각 MMFF94 후보 중 선택한 구조 하나로 실행)
- elapsed_time: 총 27.04s (프로프라놀롤 22.84s 등)
- key_outputs: 5종 생성열(-61.31 ~ -5.28 kcal/mol), HOMO(-10.81 ~ -8.51 eV), LUMO(-0.47 ~ +3.59 eV), 간격(8.14 ~ 12.88 eV), 쌍극자(0.51 ~ 2.07 D), 원자별 부분전하 및 3D 최적화 좌표
- success_and_failure_record: 5종 SCF 수렴·정상 종료. 4종 EF 기준 충족. 프로프라놀롤 L-BFGS Herbert 판정 충족(기존 기하 파서 플래그는 거짓)
- performance_metrics: 원본 출력과 5종 요약·109개 전하 대조. 실험 정확도 평가가 아님
- key_limitations: 분자별 기상 단일 배좌, 입체 미지정 중 세 키랄 구조만 R. 진동수·전이상태 미계산. 생성열·궤도 간격·부분 전하만으로 안정성 순위·속도·선택성·수율 확정 불가
- raw_evidence_paths: evidence/raw/mopac/mopac_summary.json; results/propranolol/raw/mopac/*.out; results/propranolol/tables/mopac_quantum_summary.csv; results/propranolol/mopac_analysis_addendum.md

## Discovery Studio
- tool_group: 추가 분석 도구 (2/3)
- model_name: BIOVIA Discovery Studio Visualizer 2025
- version_or_commit: Client v25.1.0 (build 518165 20241010 2048, 무료 Visualizer 모드)
- official_repo_or_url: https://discover.3ds.com/discovery-studio-visualizer-download
- runtime_env_and_checkpoint: Windows 로컬 GUI 무료 클라이언트 (유료 Server/CHARMm/Simulation 미사용)
- training_data_and_scope: 공·막대 결합 배치, CPK 투영 가림, 반투명 Solvent Surface 외형(기록된 탐침 1.4 Å)
- input_data: MOPAC PM7 최적화 좌표 + 기존 RDKit 결합 보존 5개 물질 SDF/MOL (6항목 변환 검증 통과)
- actually_executed: 사용자가 Windows GUI에서 12장 저장. 파일 기술 검사와 화면 판독은 별도 수행
- elapsed_time: GUI 소요 시간 미기록 (완료 기록일 2026-12-18 UTC)
- key_outputs: 5개 물질 12장 고해상도 이미지(Ball and Stick, CPK, 반투명 Solvent Surface); 글리시딜에터 말단 C8 vs 내부 C7 및 에피클로로히드린 C1 vs C3 정성적 접근성 비교
- success_and_failure_record: 12/12 PNG 무결성·육안 확인 통과 (DS02·DS10 파일명 cpk vs 실제 Ball+Surface 차이, 10→12장 확장 기록)
- performance_metrics: 정성적 시각화 전용 (정량 SASA·접근 각도·입체장애 에너지·활성화에너지 미계산)
- key_limitations: PM7과 같은 기상 단일 배좌. 분자별 관찰 방향과 색상은 측정값이 아니며, 독립 실험·선택성 검증이 아님
- raw_evidence_paths: results/propranolol/raw/discovery_studio/ds_execution_record.json; evidence/raw/discovery_studio/ds_structure_conversion_verification.json; validation/ds_visual_audit.json

## EPI Suite
- tool_group: 추가 분석 도구 (3/3)
- model_name: US EPA EPI Suite Web BETA
- version_or_commit: 웹 베타 (버전 문자열 원본 CSV/DOCX 미수록으로 확인 불가)
- official_repo_or_url: https://episuite.dev/EpiWebSuite/#/
- runtime_env_and_checkpoint: 사용자 웹 브라우저 수동 조회. 로컬 설치판과 구별. 개별 모듈 버전 미수록
- training_data_and_scope: 기존 분석: MPBPWIN·KOWWIN·WSKOWWIN·WaterNT. 내보내기에서 추가 대조: HLC·BCF·BAF·BioWin 및 환경거동 지표
- input_data: 5개 물질 중성 SMILES 및 CAS 번호 (525-66-6 자유염기, 90-15-3, 106-89-8, 2461-42-9, 75-31-0)
- actually_executed: 예 (사용자 공식 웹 베타 10회 수동 조회 → 20개 CSV/DOCX 저장 + AI 검증·분석 완료)
- elapsed_time: 사용자 웹 수동 조회 (2026-12-18 16:45~17:09 KST)
- key_outputs: 이소프로필아민 BP 예측 47.27 °C, DB 31.76 °C. 자유염기 WSKow SMILES 1293.10 / CAS 136.94 mg/L. 조회별 입력 대체 과정 미확인
- success_and_failure_record: 20/20 파일 정상(CSV/DOCX 수치 모순 0건; propranolol_smiles 이중 확장자 원본 유지 기록; 내보내기 파일에 Reference 열 미수록 확인)
- performance_metrics: DB 대비 평균 절대차: MP 4종 19.17 °C, BP 3종 9.30 °C, Log Kow 4종 0.31. 독립 실험 성능이 아님
- key_limitations: DB에 유추·계산값 포함. 수용해도 pH·제형 미확인. 이온화·혼합계·환경 노출 조건에 따라 해석 제한
- raw_evidence_paths: evidence/raw/episuite/episuite_execution_record.json; results/propranolol/tables/episuite_file_verification.csv; validation/episuite_ui_reference_notes.md; validation/episuite_environment_outputs.csv

## 원본 우선 · 메모와 대조할 항목
- 선정 트리의 metadata.classification은 아래 aizynth_original_label과 대조한다. Unrecognized는 미분류 값이다. RDKit 자동 검사는 구조·조성·작용기·연속성·입체 중심에 한정한다.
- verified_reaction_class_ko·bond_change_summary_ko는 사전 작성 해설이며 독립 자동 판정이 아니다. 수율 자료의 동명 필드도 같다. 해석은 skill/synthesis-report/references/route-chemistry.md를 참조하고 HCl 방출은 단정하지 않는다.
- SynthEx: skill/synthesis-report/references/synthex.md. 검토 실패는 통신 오류 기록, infeasible은 유지된 최초 경로에 대한 별도 LLM 평가다. 평가와 재고 확장 모두 검토 단계의 경로를 사용했다. 종합은 별도 출력이며 친환경성은 정성 평가다.
- 전략 비교·그림 3: skill/synthesis-report/references/synthex-chemistry.md. 전략 2의 아미노클로로히드린 생성은 내부 확장이다. Analyst의 aziridine 언급과 달리 염소 결합 탄소에 대한 질소의 직접 폐환은 아제티딘 골격에 해당한다(구조 검산).
- 조건·표 2: skill/synthesis-report/references/conditions.md. ASKCOS는 조합별 반응 온도, Parrot은 이번 설정에서 미예측. [EOS]는 물질이 아니며 S1 상위 세 후보의 염기 부재 원인은 미확인. 물–NaH 및 DMF–NaH 위험을 구별한다.
- 수율·표 3: skill/synthesis-report/references/yields.md 및 validation/yield_split_audit.json. HTE 평가 자료는 체크포인트 선택에 쓰였고 AZ 평가 자료는 학습과 같은 입력 문자열이 일부 있다. 적용성 판단은 반응군·조건 정보 중심이며 최대 유사도는 보조 근거다.

## 교차 검증 이력 · validation/cross_model_consistency.csv (C04 과거 고정 판정)
- check_id: C01 | domain: 물질 정합성 | check_item: 5개 물질 SMILES·분자식·분자량·CAS·자유염기 교차 일치 | status: PASS | details: MOPAC·Discovery Studio(SDF/MOL)·EPI Suite(CAS/SMILES) 5종 100% 일치; 프로프라놀롤 중성 자유염기(CAS 525-66-6, C16H21NO2) 확정: propranolol(C16H21NO2, CAS 525-66-6), 1_naphthol(C10H8O, CAS 90-15-3), epichlorohydrin(C3H5ClO, CAS 106-89-8), 1_naphthyl_glycidyl_ether(C13H12O2, CAS 2461-42-9), isopropylamine(C3H9N, CAS 75-31-0) | evidence_files: evidence/raw/mopac/mopac_summary.json; evidence/raw/discovery_studio/ds_structure_conversion_verification.json; evidence/raw/episuite/episuite_verified_extracted.json | scope: 이전 통합 검증 기록 (C04 당시 고정 판정, 현행 확인 범위는 portability_check.md)
- check_id: C02 | domain: 합성 경로 일관성 | check_item: 선정 2단계 경로의 조건·수율 모델 입력 일치 | status: PASS | details: route_reactions.json 2단계(S1, S2)와 입력 일치 여부: ASKCOS=True, Parrot=True, Yield-BERT=True, DRFP=True | evidence_files: results/propranolol/raw/route_reactions.json; results/propranolol/raw/askcos_raw.json; results/propranolol/raw/parrot_input.txt; evidence/raw/yieldbert_route_results.json; evidence/raw/drfp_route_results.json | scope: 이전 통합 검증 기록 (C04 당시 고정 판정, 현행 확인 범위는 portability_check.md)
- check_id: C03 | domain: 역합성 교차 비교 | check_item: AiZynthFinder 선정 2단계 vs SynthEx 전략 1·2 일치 및 차이 | status: PASS | details: 전략 1(excellent 9/10, review=ok)은 AiZynthFinder 2단계 경로와 반응물·중간체·생성물 100% 일치. 단, SynthEx 내부 확장(3단계)은 내장 AiZynthFinder를 호출해 완전 독립 검증이 아니며, 전략 2는 review_failed(HTTP 400)·infeasible(2/10) 기록 유지. | evidence_files: results/propranolol/raw/synthex_rdkit_verification.json; results/propranolol/tables/aizynth_vs_synthex_comparison.csv; results/propranolol/synthex_analysis_addendum.md | scope: 이전 통합 검증 기록 (C04 당시 고정 판정, 현행 확인 범위는 portability_check.md)
- check_id: C04 | domain: 입체화학·원자번호 구분 | check_item: 입체 미지정 SMILES vs MOPAC/DS 단일 R형 입체배좌 및 프로그램별 원자번호 체계 | status: PASS | details: 입력 SMILES(AiZynthFinder·SynthEx·조건·수율·EPI Suite)는 입체 미지정. MOPAC/Discovery Studio 3D 구조는 RDKit ETKDGv3+MMFF94 최저 conformer인 단일 R형(프로프라놀롤 #6 C5(R), 에피클로로히드린 #3 C2(R), 글리시딜에터 #8 C7(R))이며, RDKit(0-based)·MOPAC(1-based)·DS(원소순) 번호 차이를 결합 구조 기준으로 대조 매핑함. | evidence_files: results/propranolol/mopac_analysis_addendum.md; results/propranolol/tables/ds_structure_verification.csv; results/propranolol/tables/ds_reaction_centers.csv | scope: 이전 통합 검증 기록 (C04 당시 고정 판정, 현행 확인 범위는 portability_check.md)
- check_id: C05 | domain: MOPAC 원본 대조 | check_item: MOPAC 5종 .out 원본 출력과 요약 CSV 수치 일치 검증 | status: PASS | details: 5개 물질 .out 원본에서 생성열·HOMO·LUMO·간격·쌍극자·SCF 수렴·정상종료 재파싱 결과 CSV와 불일치 0건 ([]). 프로프라놀롤은 L-BFGS Herbert test 수렴(grad 0.19758), 나머지 4종은 EF <0.05 수렴. | evidence_files: results/propranolol/raw/mopac/*.out; results/propranolol/tables/mopac_quantum_summary.csv; results/propranolol/mopac_analysis_addendum.md | scope: 이전 통합 검증 기록 (C04 당시 고정 판정, 현행 확인 범위는 portability_check.md)
- check_id: C06 | domain: 수율 적용 범위 판정 | check_item: Yield-BERT 및 DRFP+RF OOD 판정·전체 수율 미산출 준수 여부 | status: PASS | details: yield_applicability_comparison.csv 4개 행 모두 applicable_as_yield=False (OOD/입력 정보 부족) 판정 유지; 원시 진단값만 분리 기록하고 신뢰 수율·전체 수율 미산출 준수. | evidence_files: results/propranolol/tables/yield_applicability_comparison.csv; results/propranolol/yield_limitations_analysis.md; results/propranolol/yield_analysis_addendum.md | scope: 이전 통합 검증 기록 (C04 당시 고정 판정, 현행 확인 범위는 portability_check.md)
- check_id: C07 | domain: Discovery Studio 검증 | check_item: 사용자 직접 생성 12장 PNG 무결성·해상도·표시방식 구분 | status: PASS | details: 12장 모두 2000x1801 RGB 정상 확인. DS02·DS10 파일명(cpk)과 실제 표시(Ball and Stick + 반투명 Solvent Surface 1.4 A) 차이, 사용자 지정 색상≠전하, 정량 SASA 미측정 명시 완료. | evidence_files: results/propranolol/tables/ds_image_verification.csv; results/propranolol/notes/discovery_studio_accessibility_analysis.md; results/propranolol/notes/discovery_studio_analysis_addendum.md | scope: 이전 통합 검증 기록 (C04 당시 고정 판정, 현행 확인 범위는 portability_check.md)
- check_id: C08 | domain: EPI Suite 검증 | check_item: 사용자 직접 저장 20개 원본 파일 무결성·자유염기·CSV/DOCX 일관성 | status: PASS | details: 20/20 정상 통과(수치 불일치 0건, propranolol_smiles 이중 확장자 원본 유지 기록). 프로프라놀롤 자유염기(525-66-6) 확정. 원본 CSV/DOCX에 Reference 열 누락 확인 → 사용자 웹 화면 확인 출처 별도 메모 기록. | evidence_files: results/propranolol/tables/episuite_file_verification.csv; results/propranolol/notes/episuite_property_analysis.md; validation/episuite_ui_reference_notes.md | scope: 이전 통합 검증 기록 (C04 당시 고정 판정, 현행 확인 범위는 portability_check.md)

## results/propranolol/raw/step_verification.json#steps
id | reaction_smiles | atom_balance_product_minus_reactants | aizynth_original_label | functional_group_checks
S1 | ClCC1CO1.Oc1cccc2ccccc12>>c1ccc2c(OCC3CO3)cccc2c1 | {'Cl': -1, 'H': -1} | 0.0 Unrecognized | {'reactants_has_phenol_OH': True, 'reactants_has_epoxide': True, 'reactants_has_alkyl_Cl': True, 'reactants_has_primary_amine': False, 'product_has_epoxide': True, 'product_has_aryl_ether': True, 'product_has_secondary_amine': False, 'product_has_beta_amino_alcohol': False}
S2 | CC(C)N.c1ccc2c(OCC3CO3)cccc2c1>>CC(C)NCC(O)COc1cccc2ccccc12 | {} | 0.0 Unrecognized | {'reactants_has_phenol_OH': False, 'reactants_has_epoxide': True, 'reactants_has_alkyl_Cl': False, 'reactants_has_primary_amine': True, 'product_has_epoxide': False, 'product_has_aryl_ether': True, 'product_has_secondary_amine': True, 'product_has_beta_amino_alcohol': True}

## results/propranolol/tables/yield_applicability_comparison.csv
step_id | model | raw_diagnostic_output_percent | applicable_as_yield
S1 | Yield-BERT (Buchwald-Hartwig HTE ckpt) | 12.14 | False
S1 | DRFP (2048-bit) + RandomForest (AZ ELN) | 26.03 | False
S2 | Yield-BERT (Buchwald-Hartwig HTE ckpt) | 25.5 | False
S2 | DRFP (2048-bit) + RandomForest (AZ ELN) | 21.27 | False

## results/propranolol/tables/aizynth_multistep_candidates.csv
candidate_id | source_run | route_rank_in_run | num_steps | state_score
후보 1 (추천) | 신규 Run 2 (확장+카탈로그) | 3 | 2 | 0.99404
후보 2 | 신규 Run 1 (순수 ZINC 기본) | 2 | 2 | 0.99404
후보 3 | 신규 Run 1 (순수 ZINC 기본) | 3 | 2 | 0.99404
후보 4 | 신규 Run 2 (확장 탐색, 출발물질은 순수 ZINC) | 4 | 2 | 0.99404
후보 5 | 신규 Run 2 (확장+카탈로그) | 7 | 2 | 0.99404
후보 6 | 신규 Run 1 (순수 ZINC 기본, 3단계) | 7 | 3 | 0.986553

## results/propranolol/tables/ds_reaction_centers.csv
mol_id | rdkit_index_0based | atom_label_file_order | ds_element_label
propranolol | 3 | N4 | N1
propranolol | 6 | O7 | O1
propranolol | 5 | C6 | C5
propranolol | 8 | O9 | O2
1_naphthol | 0 | O1 | O1
1_naphthol | 1 | C2 | C1
1_naphthol | 11 | H12 | H1
epichlorohydrin | 1 | C2 | C1
epichlorohydrin | 0 | Cl1 | Cl1
epichlorohydrin | 3 | C4 | C3
epichlorohydrin | 2 | C3 | C2
epichlorohydrin | 4 | O5 | O1
1_naphthyl_glycidyl_ether | 8 | C9 | C8
1_naphthyl_glycidyl_ether | 7 | C8 | C7
1_naphthyl_glycidyl_ether | 9 | O10 | O2
1_naphthyl_glycidyl_ether | 5 | O6 | O1
isopropylamine | 3 | N4 | N1
isopropylamine | 1 | C2 | C2

## results/propranolol/tables/episuite_property_comparison.csv
mol_id | vp_pred_smiles_mmHg_25C | vp_pred_cas_mmHg_25C | vp_db_exp_slot_mmHg_25C
1_naphthol | 6.933e-04 | 2.735e-04 | 2.740e-04
epichlorohydrin | 13.47 | 18.58 | 16.40
1_naphthyl_glycidyl_ether | 1.796e-04 | 1.796e-04 | N/A
isopropylamine | 325.77 | 590.44 | 580.00
propranolol | 3.820e-08 | 9.438e-08 | N/A

## evidence/raw/mopac/mopac_summary.json#molecules[].results
propranolol converged_geometry=False converged_scf=True job_ended_normally=True gradient_norm=0.19758 charge_sum=-0.000004
1_naphthol converged_geometry=True converged_scf=True job_ended_normally=True gradient_norm=0.03094 charge_sum=0.000001
epichlorohydrin converged_geometry=True converged_scf=True job_ended_normally=True gradient_norm=0.03448 charge_sum=0.000002
1_naphthyl_glycidyl_ether converged_geometry=True converged_scf=True job_ended_normally=True gradient_norm=0.02494 charge_sum=-0.000002
isopropylamine converged_geometry=True converged_scf=True job_ended_normally=True gradient_norm=0.0476 charge_sum=-0.000002
- skill/synthesis-report/references/mopac.md: 기하 플래그는 기존 파서 결과. 목표는 원본 L-BFGS Herbert 충족, 나머지는 EF 충족. 중간체 MOPAC O6은 에터, O10은 에폭사이드 산소.
- results/propranolol/raw/mopac/propranolol.out#HERBERTS TEST; results/propranolol/mopac_analysis_addendum.md#수렴
- skill/synthesis-report/references/discovery-studio.md 및 validation/ds_visual_audit.json: 단계별 두 그림은 서로 다른 6개 시점. 전체 구조 비교와 12장 원본은 보충용. 같은 PM7 배좌의 화면상 가림이며 정량 접근성이나 독립 검증이 아님.
- results/propranolol/figures/ds_composite_captions.md#구성 패널; validation/episuite_ui_reference_notes.md
- skill/synthesis-report/references/episuite.md, results/propranolol/notes/episuite_property_analysis.md, validation/episuite_environment_outputs.csv: 예측값·DB 수록값(유추/계산 포함)·직접 실측 미확인·계산값 구분. 보고서 그림 공식 경로는 report-assets/episuite/. FIG-8 녹는점 출처는 UI 출처 기록·차이표·분석 메모와 함께 참조.
- 통합·결론: skill/synthesis-report/references/integrated-conclusion.md, validation/integrated_analysis.md. 아홉 도구 일치·충돌·비독립성 3쌍·이질적 지표 비비교·실험 검증 부재·학술적 의의 및 남은 연구 과제 연결.
- 재현: skill/synthesis-report/scripts/run_*.py (실행 금지), validation/evidence_map.csv#public_copy, validation/harness_environment_survey.md
