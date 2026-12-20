# 연구 방법의 표 1 · Solar Pro 4 작성 기준과 근거 색인

## 구성과 분량

- `validation/model_execution_summary.csv`를 근거로 등록 자산 `TAB-8`을 첫 표에 한 번 사용한다. 자동 번호는 표 1이다. 캡션은 ‘AI 모델 및 추가 분석 도구의 주요 결과와 한계’처럼 간결하게 쓴다. 내부 ID와 번호는 캡션 문구에 넣지 않는다. 본문의 표 1 소개 문장은 특정 도구 하나(예: AiZynthFinder)가 아니라 **분석에 사용한 아홉 도구 전체의 목적·주요 결과·한계를 정리한 표**로 정확히 서술한다.
- 열 순서: **분석 도구 | 분석 목적 | 주요 결과 | 주요 한계**. 아래 순서대로 필수 모델 여섯 행과 보완 도구 세 행을 둔다. 소계·그룹 제목 행 없이 도구마다 한 행을 쓴다. 같은 목적은 같은 용어로 표시한다.
- 목적은 짧은 명사구, 결과는 대표 관찰이나 판정 하나, 한계는 해석을 바꾸는 핵심 제약 위주로 쓴다. 다음 색인은 검토 기준으로만 사용하고 원본 CSV나 색인을 셀에 복사하지 않는다. 실행 성공만을 연구 결과로 쓰지 않는다. 특히 부분 실패와 적용 불가 판정은 요약에서도 드러나야 한다.
- 단계별 수치·평가 근거는 해당 상세 분석에, 버전·커밋·체크포인트·환경·호출 횟수·설정은 재현성 근거나 저장소 실행 기록에 둔다. 요약표에서 수치를 생략해도 전체 필수 표식은 유지한다. 숫자가 꼭 필요하면 등록 키만 사용한다.
- 변환 전 첫 표 여부, 네 열과 아홉 데이터 행, 누락·중복을 확인한다. 변환 후 23쪽 상한 안에서 머리행 반복과 행 단위 쪽 넘김을 확인한다. 9pt 표 글자를 더 줄이기보다 중복·나열을 정리한다.
- 표 아래의 도구명·개수 재나열은 생략한다. 연결이 필요한 경우에만 다음 분석의 비교 기준을 한 문장으로 소개한다.

## 전문용어와 과학적 표현 · 표 1과 상세 분석 공통

- 표 1에서는 `S1`, `S2`, `Top-3` 대신 원고에 각각 ‘첫 단계 반응’, ‘두 번째 단계 반응’, ‘상위 세 개 예측 결과’를 쓴다. 변환기는 이 표에서만 ‘1단계 반응’, ‘2단계 반응’, ‘상위 3개 예측 결과’로 숫자 표기를 통일한다. 단계는 `raw/route_reactions.json`의 `forward_step`, 후보 수는 `tables/conditions_top3_comparison.csv`의 단계·모델별 `rank`로 확인한다. 표식 키 안의 단계 코드는 그대로 둔다.
- 표는 관찰과 해석 범위를 짧게, 본문은 해당 용어가 처음 나올 때 한국어 뜻과 해석 기준을 설명한다. 표가 먼저라면 셀에도 풀어 쓴다. HTTP 응답·`amt`·설정 변수는 해석에 필요한 경우에만 상세 분석이나 실행 기록에 남긴다. 내부 이미지 번호·파일명·오류 방지 메모는 표시하지 않고 물질명, 관찰 방향, 실제 그림 번호로 구별한다.
- **학습 분포 밖(OOD)**: 학습한 반응군과 목표 반응의 차이를 명시한다. **결정계수(R²)**는 평균 예측을 기준으로 한 제곱오차 감소 정도, **평균 절대 오차(MAE)**는 예측과 기준값의 절대 차이 평균이다. 수율 오차는 퍼센트포인트(%p)로 표시한다. **Tanimoto 유사도**는 여기서 이진 반응 지문에서 켜진 비트의 합집합 대비 교집합 비율이다. 어떤 지문과 자료를 대조했는지 명시하며, 최댓값보다 작다는 이유만으로 유사도가 낮다고 하지 않는다.
- **자기일관장(SCF)**은 전자 상태와 그로부터 얻는 유효장이 일관되도록 반복하는 계산이다. 전자 상태의 수렴, 원자 좌표의 최적화 판정, 프로그램의 정상 종료를 각각 확인한다.
- **녹는점(MP), 끓는점(BP), 옥탄올/물 분배계수의 상용로그(Log Kow), 증기압(VP)**: 약어를 처음 사용할 때 한국어 명칭을 함께 쓴다. 물 용해도 예측은 Log Kow 등을 사용하는 WSKOWWIN과 분자 구조 조각에 기반한 WaterNT를 구분한다. 두 모델의 예측값과 데이터베이스(DB) 수록값은 출처별로 표시한다. 근거: `notes/episuite_property_analysis.md`, `tables/episuite_property_comparison.csv`의 `wskow_*`, `waternt_*`, `watersol_db_*`.

## 도구별 대조 항목 · 본문용 문안 아님

각 항목의 공통 근거는 원본 CSV의 `model_name` 해당 행이다. 아래 경로에서 `raw/`, `tables/`, `notes/`는 `results/propranolol/` 아래, `evidence/`와 `validation/`은 프로젝트 루트 아래다. 요약과 원자료가 다르면 원자료의 판정 범위를 우선한다.

1. **AiZynthFinder** — 역합성 탐색. `raw/route_reactions.json`에서 에피클로로히드린 경유 선정 경로 확인. 경로 점수를 수율·실험 성공 확률과 구별한다. `evidence/raw/aizynth_execution_metadata.json`의 `settings_comparison`에서 반복 한도와 재고를 동시에 변경했으므로 효과를 따로 귀속할 수 없다. 구매 가능성에 관한 한계는 재고 정의에서 한 번만 설명한다.
2. **SynthEx** — 역합성 전략 비교. `raw/synthex_rdkit_verification.json`의 전략 1 핵심 경로 일치와 전략 2 검토 실패를 모두 반영한다. `raw/synthex_run/stitched_routes.json`의 `completions[].result.backend`는 내장 AiZynthFinder다. 확장 결과를 완전히 독립적인 검증으로 평가하지 않는다.
3. **ASKCOS** — 단계별 조건 추천. `raw/askcos_raw.json`과 `tables/conditions_top3_comparison.csv`의 S1 첫 후보에서 물과 수소화나트륨이 함께 추천된 충돌을 확인한다. 성분·온도 추천을 검증된 실험 절차로 해석하지 않는다.
4. **Parrot** — 단계별 조건 추천. `raw/parrot_raw.csv`와 비교표에서 S1 상위 세 후보의 염기 부재 확인. 이번 실행에서 온도 미예측. 조건 조합과 고정 슬롯 시퀀스의 [점수 정의](conditions.md)를 구별한다.
5. **Yield-BERT** — 수율 모델 적용성. `evidence/raw/yieldbert_route_results.json`의 `route_step_results`에서 목표 양 단계의 학습 범위 이탈과 조건 정보 부재 확인. 추론은 실행됐지만 출력은 OOD 진단 전용이며 유효 수율 적용 불가임을 명시한다.
6. **DRFP+RF** — 수율 모델 적용성. `evidence/raw/drfp_route_results.json`의 같은 필드와 `tables/yield_applicability_comparison.csv` 대조. DRFP는 반응 지문, RF는 회귀 모델이다. 양 단계 모두 OOD 진단 전용·유효 수율 적용 불가이며 나무 간 편차와 진단값을 구별한다. 두 모델 모두 전체 수율 산출에 사용하지 않는다.
7. **MOPAC PM7** — 전자 특성. `tables/mopac_atomic_charges.csv`의 나프톨 산소·이소프로필아민 질소 부분 전하 등 대표 관찰을 택한다. 요약표에서는 다섯 물질의 개별 수치를 임의로 `~`로 연결해 범위를 만들지 말고 정성 요약(상세 수치는 표 4 위임)하며, 범위가 꼭 필요한 경우에만 저장 근거 5종 전체의 실제 최솟값~최댓값(생성열 `pm.propranolol.hof`~`pm.1_naphthol.hof`, HOMO `pm.epichlorohydrin.homo`~`pm.propranolol.homo`, LUMO `pm.1_naphthol.lumo`~`pm.isopropylamine.lumo`, 간격 `pm.propranolol.gap`~`pm.isopropylamine.gap`, 쌍극자 `pm.epichlorohydrin.dipole`~`pm.propranolol.dipole`)만 사용한다. 단일 기상 배좌의 정적 계산은 활성화에너지나 반응 속도를 입증하지 않는다. `evidence/raw/mopac/mopac_summary.json`에서 목표 물질의 `converged_geometry`는 거짓이다. SCF 수렴·정상 종료를 전 분자의 기하 수렴으로 확대하지 않는다.
8. **Discovery Studio** — 입체 접근성. `notes/discovery_studio_analysis_addendum.md`의 중간체 내부 탄소 가림을 해당 관찰 방향에 한정한다. `raw/discovery_studio/ds_execution_record.json`의 `quantitative_metrics_computed`와 대조해 정성적 관찰과 각도·면적의 정량 측정을 구별한다.
9. **EPI Suite** — 물성 비교. `tables/episuite_property_comparison.csv`에서 이소프로필아민 끓는점의 예측값과 DB 수록값 차이 등 대표 비교를 택한다. `validation/episuite_ui_reference_notes.md`에 유추·계산 기반 녹는점도 있어 DB 수록값 전체를 직접 측정값으로 표시하지 않는다.

## 해석에 필요한 근거와 한계

- **조건 후보:** `raw/askcos_raw.json`의 정상 응답은 요청 처리의 기록이다. 첫 단계 최상위 후보의 물과 수소화나트륨(NaH)은 격렬하게 반응해 가연성 수소를 발생시키며 반응열에 의한 발화 위험이 있다. 다음 후보에는 물이 없지만 N,N-디메틸포름아마이드(DMF)와 NaH의 조합 자체에 열분해·가스 발생 및 열폭주 위험이 보고되었다. 두 위험을 구별하고, 제안 온도에서 사고가 발생했다고 단정하지 않는다. `tables/conditions_top3_comparison.csv`의 성분 열과 `results/propranolol/condition_analysis_addendum.md`를 대조한다. 위험을 언급할 때 다음 출처명을 해당 주장과 연결하고 서지·평문 URL을 참고문헌에 반영한다.
  - NOAA CAMEO Chemicals, Sodium Hydride, Air & Water Reactions 및 Reactivity Profile: https://cameochemicals.noaa.gov/chemical/1489 (참고문헌 수록 시 별표 `*` 없이 평문 기재)
  - Q. Yang 외, Explosion Hazards of Sodium Hydride in Dimethyl Sulfoxide, N,N-Dimethylformamide, and N,N-Dimethylacetamide, Organic Process Research & Development (2019), 초록: https://doi.org/10.1021/acs.oprd.9b00276 (참고문헌 수록 시 별표 `*` 없이 평문 기재)
- **Parrot:** 첫 단계 상위 후보에 염기가 없다는 관찰만 표에 반영한다. 호환성 패치가 원인이라는 가설은 대조 실험이 없으므로 표에서 제외한다. 상세 분석에서도 필요한 경우에만 미검증 가설로 한정한다. 근거: `raw/parrot_raw.csv`, 위 보완 메모 §2.
- **수율:** ‘완전 OOD’ 대신 학습 대상인 Pd 촉매 Buchwald–Hartwig C–N 결합 반응과 목표인 페놀성 O-알킬화·에폭사이드의 아민 개환을 구별한다. 양 모델 모두 조건 성분이 빠진 입력으로 추론은 실행됐지만 유효 수율을 뒷받침하지 못한다. DRFP는 지문 생성법이고 Random Forest는 수율 회귀 모델이다. 개별 트리의 예측 표준편차는 나무 간 산포로, 검증된 신뢰구간이 아니다. 두 모델의 `training_reaction_class`, `route_step_results`와 RF의 `tree_prediction_std_pp` 대조.
- **평가 지표:** `{{drfp.r2}}`(0.2906), `{{drfp.mae}}`(19.86 %p)는 `evidence/raw/drfp_heldout_metrics.json`의 `reexecuted_heldout_metrics`에서 확인한 AstraZeneca ELN C–N 커플링 시험셋(Fold 1, 225건) 재평가 결과다. 목표 반응의 예측 정확도로 설명하지 않는다. 수치는 상세 분석에서 등록 키로 제시한다.
- **구조와 수렴:** `evidence/raw/mopac/mopac_summary.json`의 `rdkit_3d_init.selected_3d_chiral_centers`, `results`, `raw/mopac/`의 입력 좌표·출력 및 `tables/ds_structure_verification.csv`를 대조한다. 프로프라놀롤·에피클로로히드린·1-나프틸 글리시딜 에터는 선택한 계산 구조의 입체중심이 R 배치이고, 1-나프톨·이소프로필아민은 비카이랄이다. 물질별 단일 배좌를 썼다는 사실과 R 배치 여부를 구분한다. 전 물질에서 SCF 수렴 및 정상 종료가 확인되나 기하 수렴 플래그는 프로프라놀롤만 거짓이다. `raw/mopac/propranolol.out`의 BFGS Herbert 판정과 함께 해석한다. 입체 모형에서 보이는 노출·가림은 관찰 방향에 따른 정성 정보이며 접근각이나 에너지를 측정한 결과가 아니다.
- **물성 비교:** `tables/episuite_condition_comparison.csv`에서 순물질 끓는점과 예측 온도의 대조는 휘발성 등 추가 검토가 필요한 이유로만 활용한다. 조성·용매·압력이 다른 혼합 반응계의 상태, 반응 가능성 또는 안전성을 끓는점만으로 확정하지 않는다.

## 용어와 실행 기록 확인

- 경로 수: `raw/aizynth_plain_summary.json`과 `raw/aizynth_extended_summary.json`의 `statistics.number_of_routes`는 전체 탐색 경로 수(107, 305), `number_of_solved_routes`는 설정한 재고 기준을 충족한 경로 수(36, 76)다. `exported_route_count`는 각 실행에서 파일로 저장한 경로 수(각 25)다. `raw/aizynth_plain_routes.json`과 `raw/aizynth_extended_routes.json`의 항목 수에 대응한다. ‘송출 25/25’나 성공률로 표기하지 않는다.
- 전략 평가: `raw/synthex_rdkit_verification.json`의 `analyst_rating`, `analyst_scores.overall`, `review_status`는 각각 평가 등급·종합 점수·검토 상태다. 전략 1은 검토 완료, 전략 2는 검토 중 HTTP 오류로 실패했다. `evidence/raw/synthex_execution_metadata.json`의 전체 실행 완료 및 호출 시도 12회와 `raw/synthex_run/reviewed_routes.json`의 검토 실패를 구별한다. 원문 라벨은 상세 분석에서 필요한 경우 한국어 설명 뒤 괄호 안에 등록 표식으로만 병기한다.
- 버전 출처: `evidence/raw/`의 `aizynth_execution_metadata.json`(4.4.1), `synthex_execution_metadata.json`(0.1.0, `synthex_git_commit`), `askcos_execution_metadata.json`(context_recommender v2 FP, 이미지 태그 `1.0-cpu`), `parrot_execution_metadata.json`(`parrot_git_commit`, `checkpoint_dir`), `yieldbert_execution_metadata.json`(rxn_yields 0.0.1), `drfp_execution_metadata.json`(DRFP 0.2.6). 수율 모델 커밋은 각 `*_route_results.json`의 `rxn_yields_local_commit`, `drfp_local_commit`을 사용한다. 버전을 주 버전만으로 축약하거나 패키지 버전과 이미지 태그를 혼동하지 않는다.
- 보완 도구 버전: 위 MOPAC 요약의 `mopac_version`(23.2.5), Discovery Studio 기록의 `software`(Visualizer 2025 Client 25.1.0), `evidence/raw/episuite/episuite_execution_record.json`의 `web_version_string`(Web BETA 내보내기 파일에 세부 버전 미수록). 미확인 버전을 추정하지 않는다.
