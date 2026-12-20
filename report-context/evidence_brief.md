# 저장 실행과 비교 자료
출처: validation/model_execution_summary.csv. raw_evidence_paths는 실행별 근거 경로다.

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

## 반응별 근거
Unrecognized는 미분류다. 결합 변화와 반응명은 구조 기반 해석이다.
조건 추천과 수율 추론의 공통 입력은 정방향 반응식이다. 수율 입력에는 추천 조건이 없다.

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

## results/propranolol/tables/synthex_routes_summary.csv
strategy_index | strategic_steps | stitched_total_steps_zinc | review_status | analyst_verdict
1 | 2 | 3 | ok | excellent
2 | 1 | 3 | review_failed | infeasible

## results/propranolol/tables/conditions_top3_comparison.csv
step_id | model | rank | added_components_ko | temperature_C
S1 | ASKCOS v2 FP | 1 | DMF (N,N-디메틸포름아마이드) + 물 (H2O) + 수소화나트륨 (NaH) | 17.4
S1 | ASKCOS v2 FP | 2 | DMF (N,N-디메틸포름아마이드) + 수소화나트륨 (NaH) | 18.13
S1 | ASKCOS v2 FP | 3 | 물 (H2O) + 수산화나트륨 (NaOH) | 38.92
S1 | Parrot (USPTO-Condition) | 1 | 물 (H2O) | 미예측
S1 | Parrot (USPTO-Condition) | 2 | 아세톤 | 미예측
S1 | Parrot (USPTO-Condition) | 3 | DMF (N,N-디메틸포름아마이드) | 미예측
S2 | ASKCOS v2 FP | 1 | 이소프로판올 (IPA) | 56.46
S2 | ASKCOS v2 FP | 2 | 메탄올 (MeOH) | 45.73
S2 | ASKCOS v2 FP | 3 | 에탄올 (EtOH) | 56.75
S2 | Parrot (USPTO-Condition) | 1 | 이소프로판올 (IPA) | 미예측
S2 | Parrot (USPTO-Condition) | 2 | 메탄올 (MeOH) | 미예측
S2 | Parrot (USPTO-Condition) | 3 | tert-뷰탄올 (t-BuOH) | 미예측

## results/propranolol/tables/episuite_property_comparison.csv
name_ko | mp_pred_cas_C | mp_db_exp_slot_C | bp_pred_cas_C | bp_db_exp_slot_C
1-나프톨 | 67.72 | 95.00 | 282.86 | 288.00
에피클로로히드린 | -58.39 | -57.20 | 123.37 | 116.11
1-나프틸 글리시딜 에터 | 87.04 | N/A | 318.99 | N/A
이소프로필아민 | -83.69 | -95.13 | 47.27 | 31.76
프로프라놀롤 (자유염기) | 132.76 | 96.00 | 386.48 | N/A

## 기하 최적화와 원자 대응
다섯 물질 모두 SCF 수렴·정상 종료. 네 물질은 Eigenvector Following(EF), 프로프라놀롤은 L-BFGS Herbert 기준을 충족했다. 기존 파서가 후자의 종료 문구를 누락했다.
출처: results/propranolol/raw/mopac/propranolol.out, results/propranolol/tables/ds_reaction_centers.csv. 시각화와 전자 특성은 같은 PM7 좌표에 근거한다.
