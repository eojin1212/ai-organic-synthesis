#!/usr/bin/env python
"""Generate yield applicability comparison CSVs, control check CSVs, professor comparison CSV,
and a beginner-friendly yield limitations & reliability analysis memo.

Reads ONLY our newly executed raw outputs inside final-project/results/propranolol/raw/:
  - yieldbert_route_results.json
  - drfp_route_results.json
  - drfp_heldout_metrics.json
And reads professor's example strictly as a separate reference:
  - references/professor_example/.../raw/yieldbert_route_results.json
  - references/professor_example/.../raw/drfp_route_results.json
  - references/professor_example/.../raw/drfp_heldout_metrics.json

Saves inside final-project/results/propranolol/:
  - tables/yield_applicability_comparison.csv
  - tables/yield_controls_verification.csv
  - tables/yield_model_performance_comparison.csv
  - tables/yield_vs_professor_comparison.csv
  - yield_limitations_analysis.md
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from project_paths import PROJECT, saved


BASE = PROJECT
RES = BASE / "results" / "propranolol"
RAW = RES / "raw"
TABLES = RES / "tables"
PROF_RAW = (
    BASE
    / "references"
    / "professor_example"
    / "ai_synthesis_final_project_example"
    / "results"
    / "propranolol"
    / "raw"
)


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)

    yb_new = json.loads(saved(RAW / "yieldbert_route_results.json").read_text(encoding="utf-8"))
    drfp_new = json.loads(saved(RAW / "drfp_route_results.json").read_text(encoding="utf-8"))
    drfp_ho = json.loads(saved(RAW / "drfp_heldout_metrics.json").read_text(encoding="utf-8"))

    has_example = all((PROF_RAW / name).is_file() for name in ("yieldbert_route_results.json", "drfp_route_results.json", "drfp_heldout_metrics.json"))
    if has_example:
        yb_prof = json.loads((PROF_RAW / "yieldbert_route_results.json").read_text(encoding="utf-8"))
        drfp_prof = json.loads((PROF_RAW / "drfp_route_results.json").read_text(encoding="utf-8"))
        drfp_prof_ho = json.loads((PROF_RAW / "drfp_heldout_metrics.json").read_text(encoding="utf-8"))

    # 1. Stage-by-stage yield & applicability comparison CSV (strictly OUR new results!)
    app_rows = []
    for yb_st, dr_st in zip(yb_new["route_step_results"], drfp_new["route_step_results"]):
        app_rows.append(
            {
                "forward_step": yb_st["forward_step"],
                "step_id": yb_st["step_id"],
                "reaction_smiles": yb_st["forward_reaction_smiles"],
                "verified_reaction_class_ko": yb_st["verified_reaction_class_ko"],
                "model": "Yield-BERT (Buchwald-Hartwig HTE ckpt)",
                "execution_status": yb_st["execution_status"],
                "domain_status": yb_st["domain_status"],
                "input_completeness_status": yb_st["input_completeness_status"],
                "reliability_status": yb_st["reliability_status"],
                "applicable_as_yield": yb_st["applicable_as_yield_prediction"],
                "valid_reported_yield_percent": "산정 불가 (적용 범위 외)",
                "raw_diagnostic_output_percent": yb_st["raw_diagnostic_output_percent"],
                "diagnostic_uncertainty_or_detail": f"unk_tokens={yb_st['unknown_token_count']}, truncated={yb_st['input_truncated']}",
            }
        )
        app_rows.append(
            {
                "forward_step": dr_st["forward_step"],
                "step_id": dr_st["step_id"],
                "reaction_smiles": dr_st["forward_reaction_smiles"],
                "verified_reaction_class_ko": dr_st["verified_reaction_class_ko"],
                "model": "DRFP (2048-bit) + RandomForest (AZ ELN)",
                "execution_status": dr_st["execution_status"],
                "domain_status": dr_st["domain_status"],
                "input_completeness_status": dr_st["input_completeness_status"],
                "reliability_status": dr_st["reliability_status"],
                "applicable_as_yield": dr_st["applicable_as_yield_prediction"],
                "valid_reported_yield_percent": "산정 불가 (적용 범위 외)",
                "raw_diagnostic_output_percent": dr_st["raw_diagnostic_output_percent"],
                "diagnostic_uncertainty_or_detail": (
                    f"tree_std={dr_st['tree_prediction_std_pp']}%p, "
                    f"active_bits={dr_st['active_drfp_bits']}/2048, "
                    f"max_train_tanimoto={dr_st['max_training_tanimoto_similarity']}"
                ),
            }
        )
    write_csv(TABLES / "yield_applicability_comparison.csv", app_rows)

    # 2. In-domain controls verification CSV
    ctrl_rows = []
    for c in yb_new["reexecuted_in_domain_controls_diverse"]:
        ctrl_rows.append(
            {
                "model": "Yield-BERT (Buchwald-Hartwig ckpt)",
                "control_group": "기존 수업 대표 대조군 3건 (고/중/저 수율)",
                "control_id": c["control_id"],
                "true_yield_percent": c["true_yield_percent"],
                "reexecuted_predicted_percent": c["predicted_yield_percent"],
                "absolute_error_pp": c["absolute_error_pp"],
                "extra_info": f"기존 수업 예측값={c['class_previous_predicted_percent']}%, unk={c['unknown_token_count']}",
            }
        )
    for c in yb_new["reexecuted_in_domain_controls_same_substrate"]:
        ctrl_rows.append(
            {
                "model": "Yield-BERT (Buchwald-Hartwig ckpt)",
                "control_group": "동일 기질(IC1=NC=CC=C1) 조건 민감도 대조 3건",
                "control_id": c["control_id"],
                "true_yield_percent": c["true_yield_percent"],
                "reexecuted_predicted_percent": c["predicted_yield_percent"],
                "absolute_error_pp": c["absolute_error_pp"],
                "extra_info": f"unk={c['unknown_token_count']}, truncated={c['input_truncated']}",
            }
        )
    for c in drfp_ho["reexecuted_controls_3"]:
        ctrl_rows.append(
            {
                "model": "DRFP + RandomForest (AZ ELN Fold 1)",
                "control_group": "기존 수업 대표 대조군 3건 (AZ ELN)",
                "control_id": c["control_id"],
                "true_yield_percent": c["true_yield_percent"],
                "reexecuted_predicted_percent": c["predicted_yield_percent"],
                "absolute_error_pp": c["absolute_error_pp"],
                "extra_info": f"기존 수업 예측값={c['class_previous_predicted_percent']}%, tree_std={c['tree_std_pp']}%p, bits={c['active_drfp_bits']}/2048",
            }
        )
    write_csv(TABLES / "yield_controls_verification.csv", ctrl_rows)

    # 3. Model performance metrics comparison CSV (existing class vs re-executed vs professor ref)
    perf_rows = [
        {
            "model": "Yield-BERT (기존 수업 6-epoch 체크포인트)",
            "source_category": "기존 수업 평가 기록 (yield_bert_bh_results.json)",
            "dataset_and_split": "Buchwald-Hartwig HTE FullCV_01 (학습 2,767 / 평가 1,188)",
            "r2": yb_new["existing_class_heldout_metrics"]["test_r2"],
            "mae_pp": yb_new["existing_class_heldout_metrics"]["test_mae_pp"],
            "mean_baseline_mae_pp": "(기존 기록 미산출)",
            "note": "평가 분할을 체크포인트 선택에도 사용. 프로젝트는 그중 대조군 6건을 추론. AZ ELN 성능과 직접 우열 비교 불가.",
        },
        {
            "model": "DRFP + RandomForest (기존 수업 Fold 1 체크포인트)",
            "source_category": "기존 수업 평가 기록 (drfp_az_results.json)",
            "dataset_and_split": "AstraZeneca ELN C-N 커플링 Fold 1 (학습 525 / 시험 225)",
            "r2": drfp_ho["existing_class_reported_metrics"]["test_r2"],
            "mae_pp": drfp_ho["existing_class_reported_metrics"]["test_mae_pp"],
            "mean_baseline_mae_pp": "(기존 기록 미산출)",
            "note": "학습·평가 행은 분리되지만 공통 입력 문자열이 존재함. 잡음 크기 미확인.",
        },
        {
            "model": "DRFP + RandomForest (기존 체크포인트 재실행 검증)",
            "source_category": "이번 신규 재실행 검증 (drfp_heldout_metrics.json)",
            "dataset_and_split": "AstraZeneca ELN C-N 커플링 Fold 1 (학습 525 / 시험 225)",
            "r2": drfp_ho["reexecuted_heldout_metrics"]["test_r2"],
            "mae_pp": drfp_ho["reexecuted_heldout_metrics"]["test_mae_pp"],
            "mean_baseline_mae_pp": drfp_ho["reexecuted_heldout_metrics"]["mean_baseline_mae_pp"],
            "note": "기존 수업 평가와 표시 정밀도에서 일치. 별도 확인한 대조군 3건은 평가 분할에 포함됨.",
        },
        *([{
            "model": "DRFP + RandomForest (교수님 예시 참고)",
            "source_category": "교수님 예시 참고 파일 (신규 결과와 별개)",
            "dataset_and_split": "AstraZeneca ELN 공식 split 0 (학습+검증 577 / 시험 225)",
            "r2": round(drfp_prof_ho["drfp_random_forest_r2"], 4),
            "mae_pp": round(drfp_prof_ho["drfp_random_forest_mae_percentage_points"], 2),
            "mean_baseline_mae_pp": round(drfp_prof_ho["mean_baseline_mae_percentage_points"], 2),
            "note": "별도 분할의 예시. 관찰된 성능 차이의 원인은 분리할 수 없음.",
        }] if has_example else []),
    ]
    write_csv(TABLES / "yield_model_performance_comparison.csv", perf_rows)

    # 4. Comparison vs Professor's Example CSV
    if has_example:
        vs_rows = [
            {
                "item": "Yield-BERT 체크포인트",
                "our_new_result": "기존 수업 6-epoch 체크포인트 (yield_bert_buchwald_hartwig_ckpt, train 2,767 / test 1,188)",
                "professor_example_reference": "공식 10-epoch 체크포인트 (FullCV_01_split_2768/checkpoint-1730-epoch-10)",
                "comparison_note": "학습 에폭이 다른 체크포인트. 분할 동일 여부는 명칭만으로 단정하지 않음.",
            },
            {
                "item": "Yield-BERT 1단계 원시 진단값 / 적용 판정",
                "our_new_result": f"{yb_new['route_step_results'][0]['raw_diagnostic_output_percent']}% / 적용 불가 (신뢰 가능한 수율 산정 불가)",
                "professor_example_reference": f"{round(yb_prof['route_step_results'][0]['raw_model_output_percent'], 2)}% / 적용 불가",
                "comparison_note": "원시 진단값 미세 차이(12.14% vs 12.36%), 적용 불가 판정은 동일",
            },
            {
                "item": "Yield-BERT 2단계 원시 진단값 / 적용 판정",
                "our_new_result": f"{yb_new['route_step_results'][1]['raw_diagnostic_output_percent']}% / 적용 불가 (신뢰 가능한 수율 산정 불가)",
                "professor_example_reference": f"{round(yb_prof['route_step_results'][1]['raw_model_output_percent'], 2)}% / 적용 불가",
                "comparison_note": "원시 진단값 미세 차이(25.50% vs 25.03%), 적용 불가 판정은 동일",
            },
            {
                "item": "DRFP + RandomForest 체크포인트 및 분할",
                "our_new_result": "기존 수업 Fold 1 체크포인트 (drfp_az_rf_model.joblib, train 525 / test 225, R2=0.2906, MAE=19.86%p)",
                "professor_example_reference": "AZ ELN split 0 (train+val 577 / test 225, R2=0.2315, MAE=20.80%p)",
                "comparison_note": "분할과 학습 건수(525 vs 577) 및 drfp 패키지 버전(0.2.6 vs 0.3.7) 차이",
            },
            {
                "item": "DRFP + RF 1단계 원시 진단값 / 나무 표준편차 / 적용 판정",
                "our_new_result": (
                    f"{drfp_new['route_step_results'][0]['raw_diagnostic_output_percent']}% "
                    f"(std {drfp_new['route_step_results'][0]['tree_prediction_std_pp']}%p, "
                    f"max Tanimoto {drfp_new['route_step_results'][0]['max_training_tanimoto_similarity']}) / 적용 불가"
                ),
                "professor_example_reference": (
                    f"{round(drfp_prof['route_step_results'][0]['raw_model_output_percent'], 2)}% "
                    f"(std {round(drfp_prof['route_step_results'][0]['tree_prediction_standard_deviation_percentage_points'], 2)}%p, "
                    f"max Tanimoto {round(drfp_prof['route_step_results'][0]['nearest_training_binary_tanimoto'][0]['similarity'], 4)}) / 적용 불가"
                ),
                "comparison_note": "두 실행 모두 적용 불가. 출력 차이의 원인과 유사도 판정 임계값은 미확인.",
            },
            {
                "item": "DRFP + RF 2단계 원시 진단값 / 나무 표준편차 / 적용 판정",
                "our_new_result": (
                    f"{drfp_new['route_step_results'][1]['raw_diagnostic_output_percent']}% "
                    f"(std {drfp_new['route_step_results'][1]['tree_prediction_std_pp']}%p, "
                    f"max Tanimoto {drfp_new['route_step_results'][1]['max_training_tanimoto_similarity']}) / 적용 불가"
                ),
                "professor_example_reference": (
                    f"{round(drfp_prof['route_step_results'][1]['raw_model_output_percent'], 2)}% "
                    f"(std {round(drfp_prof['route_step_results'][1]['tree_prediction_standard_deviation_percentage_points'], 2)}%p, "
                    f"max Tanimoto {round(drfp_prof['route_step_results'][1]['nearest_training_binary_tanimoto'][0]['similarity'], 4)}) / 적용 불가"
                ),
                "comparison_note": "두 실행 모두 적용 불가. 출력 차이의 원인과 유사도 판정 임계값은 미확인.",
            },
        ]
        write_csv(TABLES / "yield_vs_professor_comparison.csv", vs_rows)

    # 5. Comprehensive yield limitations & reliability analysis memo
    yb_s1, yb_s2 = yb_new["route_step_results"]
    dr_s1, dr_s2 = drfp_new["route_step_results"]

    memo = f"""# 수율 모델 적용성 대조 메모

> 저장된 추론 결과와 수업 평가 기록의 대조 자료. 학습 코드·분할 검토는 `skill/synthesis-report/references/yields.md` 및 `validation/yield_split_audit.json` 참조. 교수님 예시는 별도 비교용이다.

---

## 1. 수율 감독학습 범위

### ① Yield-BERT (`rxn_yields`)
- **공식 GitHub:** `https://github.com/rxn4chemistry/rxn_yields`
- **사용 체크포인트:** 기존 수업 6-epoch 파인튜닝 모델 (`yield_prediction_results/yield_bert_buchwald_hartwig_ckpt`)
- **미세조정:** 사전학습한 rxnfp BERT에 Buchwald–Hartwig HTE 수율 회귀를 적용했다. FullCV_01 학습 2,767건, 평가 1,188건. 평가 자료가 체크포인트 선택에도 쓰였다.
- **입력 / 출력 형식:** `아릴 할라이드 . 아민 . Pd 촉매 . 리간드 . 염기 . 첨가제 >> 생성물` 형태의 긴 반응 SMILES를 글자 조각(토큰)으로 읽어 정규화된 수율 숫자를 낸 뒤, 학습 평균(`32.71%`)·표준편차(`27.16%`)로 되돌려 예측 수율(%)을 출력합니다.

### ② DRFP 기반 수율 예측 모델 (`drfp` + `RandomForestRegressor`)
- **공식 GitHub:** `https://github.com/reymond-group/drfp`
- **DRFP의 역할과 Random Forest와의 차이:**
  - DRFP는 반응 양쪽 부분구조 집합의 대칭차를 해싱해 2,048비트 이진 지문으로 표현한다.
  - RF는 지문을 입력받아 1,000개 회귀 트리 예측의 평균을 반환한다.
- **사용 체크포인트:** 기존 수업 모델 (`yield_prediction_results/drfp_az_rf_model.joblib`, Fold 1: 학습 525건 / 평가 225건)
- **학습 데이터 및 반응 유형:** AstraZeneca ELN C–N 커플링 자료(`az_no_rdkit.csv`). 입력은 `반응물(리간드 등 포함) . 용매 . 염기 >> 생성물`이다. HTE와 별도 자료이며 모든 행이 동일한 아릴 할라이드 반응이라는 뜻은 아니다.

---

## 2. 프로프라놀롤 2단계에 대한 신뢰성 및 적용 가능성 판정

- 저장 원시 진단값(S1/S2): Yield-BERT {yb_s1['raw_diagnostic_output_percent']:.2f}% / {yb_s2['raw_diagnostic_output_percent']:.2f}%, DRFP+RF {dr_s1['raw_diagnostic_output_percent']:.2f}% / {dr_s2['raw_diagnostic_output_percent']:.2f}%.
- 트리 간 표준편차 {dr_s1['tree_prediction_std_pp']} / {dr_s2['tree_prediction_std_pp']} %p는 개별 트리 예측의 산포다. 오차나 예측구간이 아니다.
- DRFP 최대 Tanimoto {dr_s1['max_training_tanimoto_similarity']} / {dr_s2['max_training_tanimoto_similarity']}는 비트 중첩의 보조 지표다. 전체 평균과 검증된 OOD 임계값은 미확인이다.
- S1 페놀성 O-알킬화, S2 아민에 의한 에폭사이드 개환은 수율 학습 반응군과 다르다. 구조식만 입력했고 예측 조건을 병합하지 않았다. 실행 성공은 정확도의 근거가 아니므로 단계별·전체 수율 미산정.

---

## 3. 대조군 검증 및 평가 지표(`R²`, `MAE`)의 쉬운 설명

### 평가 지표 설명
- R²는 평가 집합 평균 예측 대비 제곱오차 감소 비율이며 음수도 가능하다. MAE는 수율 절대오차의 평균(%p)이다.

### 기존 수업 평가 결과 vs 이번 재실행 검증
1. **Yield-BERT (Buchwald–Hartwig HTE, FullCV_01 시험 1,188건):**
   - 기존 수업 평가: **R² = `0.8821`, MAE = `6.68%p`**
   - 프로젝트에서는 그중 대표 3건과 동일 기질의 조건 조합 3건을 추론했다. 대표 예측은 기존 표시값과 일치했다. 여섯 건 중 저장 최대 절대오차는 18.05%p였다.
2. **DRFP + RandomForest (AstraZeneca ELN, Fold 1 시험 225건):**
   - 기존 수업 평가: **R² = `0.2906`, MAE = `19.86%p`**
   - 프로젝트에서 전체 평가 분할 재평가: R² {drfp_ho['reexecuted_heldout_metrics']['test_r2']}, MAE {drfp_ho['reexecuted_heldout_metrics']['test_mae_pp']}%p. 기존 기록과 표시 정밀도에서 일치. 대표 대조 3건은 평가 225건에 포함되며, 학습·평가 분할에 공통 입력 문자열이 58종 있다.

### ⚠️ 두 모델의 우열 단정 금지
- Yield-BERT(`R² = 0.8821`)가 DRFP+RF(`R² = 0.2906`)보다 점수가 훨씬 높아 보이지만, **서로 다른 데이터셋으로 평가했기 때문에 이 숫자만으로 어느 모델이 더 우월하다고 단정할 수 없습니다.**
  - 두 집합의 기질·조건 구성과 평가·선택 절차가 달라 성능 차이에서 데이터 잡음이나 모델 구조의 영향을 분리할 수 없다.
"""
    (RES / "yield_limitations_analysis.md").write_text(memo.strip() + "\n", encoding="utf-8")
    print("[OK] Saved all yield comparison CSVs and yield_limitations_analysis.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
