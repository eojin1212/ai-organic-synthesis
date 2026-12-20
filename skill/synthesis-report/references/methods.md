# 연구 방법 · Solar Pro 4 작성용 근거

01의 ‘연구 방법’ 전용. 아래는 본문·표·캡션으로 복사할 문안이 아니다. 같은 목표 물질과 선정 경로를 기준으로 각 분석이 어떤 질문에 답하는지, 무엇을 어떻게 처리해 어디에 활용했는지 연결한다. 도구별 사양과 결과 수치를 요약표나 결과 절과 중복하지 않는다.

## 분석별 입력과 쓰임

근거 경로의 기준은 `final-project/`. 아래 `raw/`, `tables/`는 `results/propranolol/` 아래, `evidence/`는 루트 아래다. 환경과 실행 범위는 `validation/model_execution_summary.csv`의 해당 도구 행과 대조한다.

| 목적 | 실제 입력과 분석 방법 | 비교·활용 범위 | 확인 위치 |
|---|---|---|---|
| 역합성 경로 탐색·비교 | 자유염기 분자 SMILES를 AiZynthFinder의 템플릿 기반 트리 탐색과 SynthEx의 다중 에이전트 전략 설계에 각각 사용 | 출발물질·중간체·핵심 결합 변화 비교. 후속 분석 기준은 AiZynthFinder 선정 경로의 정방향 S1·S2 | `evidence/raw/aizynth_execution_metadata.json`, `evidence/raw/synthex_run/manifest.json`, `raw/synthex_rdkit_verification.json`, `raw/route_reactions.json` |
| 단계별 조건 검토 | S1·S2 반응 SMILES를 ASKCOS 요청의 `smiles`(추가 시약 목록은 비어 있음)와 Parrot 입력 파일의 각 행으로 제공 | 성분 조합·온도와 촉매·용매·시약 슬롯을 구분해 공통 성분과 누락·충돌을 검토. Parrot 온도는 이번 설정에서 미예측. [점수·한계](conditions.md) | `raw/askcos_raw.json`, `raw/parrot_input.txt`, `raw/parrot_raw.csv`, `tables/conditions_top3_comparison.csv` |
| 수율 모델 적용성 | 조건 성분 없는 단계별 반응 SMILES를 Yield-BERT에 입력하고, DRFP로 반응 지문을 만들어 RF 회귀에 사용 | 학습 반응군·조건 정보·대조군을 기준으로 적용성 평가. OOD 진단값과 유효 수율 구별. 조건 예측 결과가 수율 모델에 전달된 것으로 설명하지 않는다 | `evidence/raw/yieldbert_route_results.json`, `evidence/raw/drfp_route_results.json`의 `route_step_results`, `tables/yield_controls_verification.csv` |
| 전자적 특성 | 경로 물질별 분자 SMILES에서 RDKit ETKDGv3로 생성한 후보 중 MMFF94 에너지가 가장 낮은 초기 3차원 좌표를 MOPAC PM7의 기상 중성 단일항 계산에 사용 | 부분 전하·궤도 에너지·쌍극자를 비교해 전자적 특성 해석을 보완. 단일 배좌의 한계와 기하 최적화 판정 구분 | `evidence/raw/mopac/mopac_summary.json`의 `rdkit_3d_init`, `raw/mopac/*.mop`, `tables/mopac_quantum_summary.csv` |
| 구조·입체 접근성 | PM7 계산 결과 좌표에 RDKit 결합 정보를 보존한 SDF/MOL 구조를 Discovery Studio Visualizer에서 관찰 | 입체 모형과 표면에서 반응 부위의 노출·가림을 정성 비교. 정량적 접근각·선택성 측정과 구분 | `raw/discovery_studio/ds_execution_record.json`, `tables/ds_structure_verification.csv`, `tables/ds_reaction_centers.csv` |
| 물성·조건 대조 | EPI Suite Web에서 물질별 중성 분자 SMILES와 CAS 번호로 각각 조회. 예측값과 DB 수록값 구별 | 순물질 녹는점·끓는점과 ASKCOS 제안 온도를 대조하고 휘발성 등 해석상의 제약 검토. 혼합물 상태나 안전성 확정 금지 | `evidence/raw/episuite/episuite_execution_record.json`, `tables/episuite_file_verification.csv`, `tables/episuite_condition_comparison.csv` |
| 통합 평가 | 경로 단계와 물질을 기준으로 위 결과를 대응 | 경로 일치, 조건 간 충돌, 수율 모델 한계, 전자·입체·물성 정보가 서로 보완하는 지점과 미확인 사항을 구분. 일치만으로 실험 성공·안전성 입증 불가 | `validation/cross_model_consistency.csv`, `validation/integrated_analysis.md` |

## 의존성과 재현성

- 실행 환경: 여러 모델이 `synth_env`를 공유했다. ASKCOS의 로컬 컨테이너, SynthEx의 외부 모델 호출, GUI·웹 수동 조회 등 실행 방식의 차이를 알고리즘의 독립성으로 해석하지 않는다.
- SynthEx 전략층과 미재고 물질의 확장을 분리한다. 전략 1에서 에피클로로히드린의 추가 경로를 내장 AiZynthFinder가 연결했다(`raw/synthex_run/stitched_routes.json`의 `completions[].result.backend`). 핵심 전략 비교와 전체 확장 경로의 독립 검증은 다르다.
- 계산 재현성: 원본 모델·입력·설정·환경을 맞춰 다시 실행하고 결과를 대조한 범위만 인정한다. 일부 대조군 추론·시험셋 재평가·파일 검사는 전체 모델 재실행의 증거가 아니다.
- 보고서 재현성: 고정된 저장 결과·분석 자료와 스킬로 같은 근거를 추적해 보고서를 다시 구성하는 범위다. 실제 수행한 생성·검증과 가능한 절차를 구분한다. 동일 문장·파일의 보장, 계산 재현성 확보, 채점 방식에 관한 설명을 본문에 넣지 않는다.

## 참조와 흐름 점검

- `TAB-*`, `FIG-*`, `SUP-F*`는 등록 자산 구문에서만 사용한다. 본문 참조는 최종 원고에서 표와 그림을 각각 등장 순서로 세고 변환 후 캡션과 대조한다. 선택 자산을 제외했다면 관련 참조를 재확인한다. 필요시 실제 부록명 또는 인용 가능한 저장소 자료명으로 출처를 밝히고 파일 관리 절차는 쓰지 않는다.
- 아래는 개념 관계를 확인하는 내부 도식이다. 가지의 배열은 실행 시각이나 병렬 실행을 의미하지 않는다. 본문에 삽입하지 않는다.

```text
목표 물질 선정 → 역합성 탐색·비교 → 선정 경로
  ├ 단계별 반응 → 조건 예측·비교(ASKCOS·Parrot)
  ├ 단계별 반응 → 수율 모델 적용성 평가(Yield-BERT·DRFP+RF)
  ├ 경로 물질 → MOPAC PM7 계산 → 전자 특성 분석
  │                          └ 결과 좌표 → 입체 검토(Discovery Studio)
  └ 경로 물질 → EPI Suite 물성 조회 → ASKCOS 온도와 대조
각 분석의 근거와 한계 → 통합 평가
```
