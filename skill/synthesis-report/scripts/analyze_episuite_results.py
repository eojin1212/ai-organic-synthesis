#!/usr/bin/env python
"""Extract, compare, and visualize verified EPI Suite Web BETA results for the 5 propranolol route molecules.

Reads:
  - final-project/results/propranolol/raw/episuite/episuite_verified_extracted.json (or evidence/raw/episuite/ fallback)
  - final-project/results/propranolol/tables/conditions_top3_comparison.csv

Writes:
  - final-project/results/propranolol/tables/episuite_property_comparison.csv
  - final-project/results/propranolol/tables/episuite_prediction_errors.csv
  - final-project/results/propranolol/tables/episuite_condition_comparison.csv
  - final-project/results/propranolol/raw/episuite/episuite_execution_record.json
  - final-project/results/propranolol/figures/episuite_mp_bp_comparison.{png,svg}
  - final-project/results/propranolol/figures/episuite_askcos_temp_comparison.{png,svg}
  - final-project/results/propranolol/figures/episuite_solubility_smiles_vs_cas.{png,svg}
  - final-project/report-assets/episuite/episuite_{mp_bp_comparison,askcos_temp_comparison,solubility_smiles_vs_cas}.{png,svg}
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import platform
import shlex
import sys
from pathlib import Path
from project_paths import PROJECT, saved, font_path
import epi_evidence

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np


FINAL = PROJECT
RES = FINAL / "results" / "propranolol"
RAW_EPI = RES / "raw" / "episuite"
TABLES = RES / "tables"
FIGURES = RES / "figures"
REPORT_ASSETS_EPI = FINAL / "report-assets" / "episuite"

# Font config for Korean on Windows (avoid Unicode minus glyph issues with Malgun Gothic)
from matplotlib import font_manager
font_manager.fontManager.addfont(str(font_path()))
plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font_path())).get_name()
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"

MOL_ORDER = [
    "1_naphthol",
    "epichlorohydrin",
    "1_naphthyl_glycidyl_ether",
    "isopropylamine",
    "propranolol",
]

SHORT_KO = {
    "1_naphthol": "1-나프톨",
    "epichlorohydrin": "에피클로로\n히드린",
    "1_naphthyl_glycidyl_ether": "1-나프틸\n글리시딜 에터",
    "isopropylamine": "이소프로필\n아민",
    "propranolol": "프로프라놀롤\n(자유염기)",
}

ONE_LINE_KO = {
    "1_naphthol": "1-나프톨",
    "epichlorohydrin": "에피클로로히드린",
    "1_naphthyl_glycidyl_ether": "1-나프틸 글리시딜 에터",
    "isopropylamine": "이소프로필아민",
    "propranolol": "프로프라놀롤 (자유염기)",
}


def fmt(val: float | None, decimals: int = 2) -> str:
    if val is None:
        return "N/A"
    return f"{val:.{decimals}f}"


def fmt_sci_or_dec(val: float | None) -> str:
    if val is None:
        return "N/A"
    if abs(val) < 0.01 and val != 0:
        return f"{val:.3e}"
    return f"{val:.2f}"


def classify_pure_state(t_low: float, t_high: float, mp: float | None, bp: float | None) -> str:
    if mp is None and bp is None:
        return "판정 불가 (자료 없음)"
    parts = []
    if mp is not None:
        if t_high < mp:
            parts.append(f"고체 (온도 < MP {mp:.2f} °C)")
        elif t_low < mp <= t_high:
            parts.append(f"고체~액체 전이 구간 (MP {mp:.2f} °C)")
        else:
            parts.append(f"MP 초과 (> {mp:.2f} °C)")
    if bp is not None:
        if t_low > bp:
            parts.append(f"기화/끓는점 초과 (전 온도 > BP {bp:.2f} °C)")
        elif t_low <= bp < t_high:
            parts.append(f"일부 조건 끓는점 초과 (BP {bp:.2f} °C)")
        elif mp is not None and t_low >= mp and t_high <= bp:
            return f"액체 (MP {mp:.2f} °C < 온도 < BP {bp:.2f} °C)"
        elif mp is None and t_high <= bp:
            parts.append(f"BP 미만 (< {bp:.2f} °C)")
    return " / ".join(parts)


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    REPORT_ASSETS_EPI.mkdir(parents=True, exist_ok=True)

    verified = json.loads(saved(RAW_EPI / "episuite_verified_extracted.json").read_text(encoding="utf-8"))
    by_mol: dict[str, dict[str, dict]] = {}
    for rec in verified["records"]:
        by_mol.setdefault(rec["mol_id"], {})[rec["query_mode"]] = rec

    # Read actual ASKCOS Step 1 & Step 2 temperatures from conditions_top3_comparison.csv
    askcos_temps: dict[str, list[float]] = {"S1": [], "S2": []}
    with (TABLES / "conditions_top3_comparison.csv").open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["model"].startswith("ASKCOS"):
                askcos_temps[row["step_id"]].append(float(row["temperature_C"]))

    s1_min, s1_max = min(askcos_temps["S1"]), max(askcos_temps["S1"])
    s2_min, s2_max = min(askcos_temps["S2"]), max(askcos_temps["S2"])
    print(f"[INFO] ASKCOS S1 temps: {askcos_temps['S1']} ({s1_min:.2f} ~ {s1_max:.2f} °C)")
    print(f"[INFO] ASKCOS S2 temps: {askcos_temps['S2']} ({s2_min:.2f} ~ {s2_max:.2f} °C)")

    # ------------------------------------------------------------------
    # 1. Build episuite_property_comparison.csv
    # ------------------------------------------------------------------
    comp_rows = []
    for mol_id in MOL_ORDER:
        s_rec = by_mol[mol_id]["smiles"]
        c_rec = by_mol[mol_id]["cas"]
        sp = s_rec["properties_csv"]
        cp = c_rec["properties_csv"]
        cid = c_rec["identity"]

        wsk_s = sp["Predicted Water Solubility, WSKow (mg/L)"]
        wsk_c = cp["Predicted Water Solubility, WSKow (mg/L)"]
        wsk_ratio = round(wsk_c / wsk_s, 4) if (wsk_s and wsk_c) else None

        has_any_db = any(
            cp[k] is not None
            for k in [
                "Experimental Log Kow",
                "Experimental Melting Point",
                "Experimental Boiling Point",
                "Experimental Vapor Pressure (mmHg at 25 °C)",
                "Experimental Water Solubility (mg/L)",
            ]
        )
        if not has_any_db:
            shift_reason = "CAS 내보내기의 비교 물성 DB 칸이 비어 있고 두 조회의 비교 물성 예측값이 표시 정밀도에서 일치함"
            db_cite_note = "데이터베이스 수록값 없음 (N/A)"
        else:
            changed_inputs = []
            if cp["Experimental Log Kow"] is not None:
                changed_inputs.append(f"DB Log Kow({cp['Experimental Log Kow']:.2f} vs 예측 {sp['Predicted Log Kow']:.2f})")
            if cp["Experimental Melting Point"] is not None:
                changed_inputs.append(f"DB MP({cp['Experimental Melting Point']:.2f} vs 예측 {sp['Predicted Melting Point']:.2f} °C)")
            if cp["Experimental Boiling Point"] is not None:
                changed_inputs.append(f"DB BP({cp['Experimental Boiling Point']:.2f} vs 예측 {sp['Predicted Boiling Point']:.2f} °C)")
            shift_reason = (
                "CAS 조회 시 " + ", ".join(changed_inputs)
                + " 수록. WSKow·VP 출력은 조회별 차이가 있으나 DB 입력 대체 여부와 항목별 기여는 미확인"
            )
            db_cite_note = "Experimental은 DB 수록값. 원문·측정 조건 미검증. MP 화면 기록: " + epi_evidence.MP_NOTES.get(mol_id,'미확인')

        comp_rows.append(
            {
                "mol_id": mol_id,
                "name_ko": ONE_LINE_KO[mol_id],
                "cas_norm": cid["cas_norm"],
                "episuite_name": cid["name"] or "N/A",
                "formula": cid["formula_norm"],
                "mw_g_mol": round(cid["mw_csv"], 3),
                "smiles_input": s_rec["identity"]["submitted_chemical"],
                "free_base_verified": cid["neutral_free_base_verified"],
                "mp_pred_smiles_C": fmt(sp["Predicted Melting Point"], 2),
                "mp_pred_cas_C": fmt(cp["Predicted Melting Point"], 2),
                "mp_db_exp_slot_C": fmt(cp["Experimental Melting Point"], 2),
                "bp_pred_smiles_C": fmt(sp["Predicted Boiling Point"], 2),
                "bp_pred_cas_C": fmt(cp["Predicted Boiling Point"], 2),
                "bp_db_exp_slot_C": fmt(cp["Experimental Boiling Point"], 2),
                "logkow_pred_smiles": fmt(sp["Predicted Log Kow"], 4),
                "logkow_pred_cas": fmt(cp["Predicted Log Kow"], 4),
                "logkow_db_exp_slot": fmt(cp["Experimental Log Kow"], 2),
                "wskow_pred_smiles_mg_L": fmt(wsk_s, 2),
                "wskow_pred_cas_mg_L": fmt(wsk_c, 2),
                "wskow_cas_over_smiles_ratio": wsk_ratio if wsk_ratio is not None else "N/A",
                "waternt_pred_smiles_mg_L": fmt(sp["Predicted Water Solubility, WaterNT (mg/L)"], 2),
                "waternt_pred_cas_mg_L": fmt(cp["Predicted Water Solubility, WaterNT (mg/L)"], 2),
                "watersol_db_exp_slot_mg_L": fmt(cp["Experimental Water Solubility (mg/L)"], 2),
                "vp_pred_smiles_mmHg_25C": fmt_sci_or_dec(sp["Predicted Vapor Pressure (mmHg at 25 °C)"]),
                "vp_pred_cas_mmHg_25C": fmt_sci_or_dec(cp["Predicted Vapor Pressure (mmHg at 25 °C)"]),
                "vp_db_exp_slot_mmHg_25C": fmt_sci_or_dec(cp["Experimental Vapor Pressure (mmHg at 25 °C)"]),
                "db_citation_and_measurement_status": db_cite_note,
                "cas_vs_smiles_shift_reason": shift_reason,
            }
        )

    comp_csv = TABLES / "episuite_property_comparison.csv"
    with comp_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(comp_rows[0].keys()))
        w.writeheader()
        w.writerows(comp_rows)

    # ------------------------------------------------------------------
    # 2. Build episuite_prediction_errors.csv
    # ------------------------------------------------------------------
    err_rows = []
    prop_specs = [
        ("Melting Point (MP)", "°C", "MPBPWIN", "Predicted Melting Point", "Experimental Melting Point"),
        ("Boiling Point (BP)", "°C", "MPBPWIN", "Predicted Boiling Point", "Experimental Boiling Point"),
        ("Log Kow", "무차원", "KOWWIN", "Predicted Log Kow", "Experimental Log Kow"),
    ]
    for prop_label, unit, module, p_col, e_col in prop_specs:
        for mol_id in MOL_ORDER:
            cp = by_mol[mol_id]["cas"]["properties_csv"]
            pv = cp[p_col]
            ev = cp[e_col]
            if ev is not None and pv is not None:
                signed = round(pv - ev, 2 if unit == "°C" else 4)
                abse = round(abs(pv - ev), 2 if unit == "°C" else 4)
                comp_flag = True
                note = "예측−DB의 기술적 차이. 조건 동등성·독립 실험 정확도 미확인. UI 출처는 별도 기록 참조"
            else:
                signed = "N/A"
                abse = "N/A"
                comp_flag = False
                note = "데이터베이스 수록값 없음 (N/A) — 오차 산출 불가"
            err_rows.append(
                {
                    "mol_id": mol_id,
                    "name_ko": ONE_LINE_KO[mol_id],
                    "property": prop_label,
                    "unit": unit,
                    "module": module,
                    "predicted_value": fmt(pv, 2 if unit == "°C" else 4),
                    "db_exp_slot_value": fmt(ev, 2),
                    "signed_error_pred_minus_db": signed,
                    "abs_error": abse,
                    "comparable": comp_flag,
                    "direct_measurement_verified": (epi_evidence.MP_NOTES.get(mol_id,'미확인') if p_col=='Predicted Melting Point' else '미확인') if comp_flag else 'N/A',
                    "note": note,
                }
            )

    err_csv = TABLES / "episuite_prediction_errors.csv"
    with err_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(err_rows[0].keys()))
        w.writeheader()
        w.writerows(err_rows)

    # Print error summaries (only over comparable subset, explicitly small-n)
    for prop_label in ["Melting Point (MP)", "Boiling Point (BP)", "Log Kow"]:
        vals = [float(r["abs_error"]) for r in err_rows if r["property"] == prop_label and r["comparable"]]
        print(f"[ERR] {prop_label:20s}: n={len(vals)} comparable | mean_abs_err={sum(vals)/len(vals):.2f} | max_abs_err={max(vals):.2f}")

    # ------------------------------------------------------------------
    # 3. Build episuite_condition_comparison.csv
    # ------------------------------------------------------------------
    step_members = [
        ("S1", "1_naphthol", "1단계 출발물질 (친핵체)", askcos_temps["S1"]),
        ("S1", "epichlorohydrin", "1단계 출발물질 (친전자체)", askcos_temps["S1"]),
        ("S1", "1_naphthyl_glycidyl_ether", "1단계 생성물 (중간체)", askcos_temps["S1"]),
        ("S2", "1_naphthyl_glycidyl_ether", "2단계 출발물질 (기질)", askcos_temps["S2"]),
        ("S2", "isopropylamine", "2단계 출발물질 (친핵체)", askcos_temps["S2"]),
        ("S2", "propranolol", "2단계 생성물 (최종 목표, 자유염기)", askcos_temps["S2"]),
    ]
    cond_rows = []
    for step_id, mol_id, role, tlist in step_members:
        cp = by_mol[mol_id]["cas"]["properties_csv"]
        mp_p, mp_d = cp["Predicted Melting Point"], cp["Experimental Melting Point"]
        bp_p, bp_d = cp["Predicted Boiling Point"], cp["Experimental Boiling Point"]
        vp_p, vp_d = cp["Predicted Vapor Pressure (mmHg at 25 °C)"], cp["Experimental Vapor Pressure (mmHg at 25 °C)"]
        t_lo, t_hi = min(tlist), max(tlist)

        state_pred = classify_pure_state(t_lo, t_hi, mp_p, bp_p)
        state_db = classify_pure_state(t_lo, t_hi, mp_d, bp_d) if (mp_d is not None or bp_d is not None) else "DB 수록값 없음 (예측값만 참고)"

        if mol_id == "isopropylamine":
            vol_note = (
                "핵심 주의: DB 끓는점(31.76 °C)은 2단계 ASKCOS 전체 온도(45.73~56.75 °C)보다 13.97~24.99 °C 낮아 순물질 기준 휘발·기화 우려가 큼(DB VP 580 mmHg at 25 °C). "
                "2순위 반응 온도(45.73 °C)는 두 BP 사이에 있음. 혼합계의 상과 압력은 미확인."
            )
        elif mol_id == "1_naphthol":
            vol_note = "S1 온도는 순물질 MP 미만. 용해와 이온화 상태는 별도 검토 대상."
        elif mol_id == "epichlorohydrin":
            vol_note = "순물질 기준 액체(DB MP -57.20 °C [계산 유도], DB BP 116.11 °C)이나 25 °C 증기압(DB 16.40 mmHg)이 있어 상온~39 °C에서 일정 수준의 휘발성 검토 필요."
        elif mol_id == "1_naphthyl_glycidyl_ether":
            vol_note = (
                "CAS 출력의 MP·BP 수록값 없음(N/A). 예측 MP(87.04 °C) 기준 순물질 고체로 추정되나, "
                "실제 녹는점·용매 용해도·고온 열분해 여부는 미확인."
            )
        else:  # propranolol
            vol_note = (
                "순물질 자유염기 기준 고체(DB MP 96.00 °C > 45.73~56.75 °C), 극저휘발성(CAS 예측 VP 9.438e-8 mmHg). "
                "DB 끓는점 미수록(예측 BP 386.48 °C는 고온 열분해 가능성 주의)."
            )

        cond_rows.append(
            {
                "step_id": step_id,
                "mol_id": mol_id,
                "name_ko": ONE_LINE_KO[mol_id],
                "role_in_step": role,
                "askcos_temp_range_C": f"{t_lo:.2f} ~ {t_hi:.2f}",
                "askcos_rank1_C": f"{tlist[0]:.2f}",
                "askcos_rank2_C": f"{tlist[1]:.2f}",
                "askcos_rank3_C": f"{tlist[2]:.2f}",
                "parrot_temp_status": "미예측 (이번 실행 설정)",
                "mp_pred_C": fmt(mp_p, 2),
                "mp_db_C": fmt(mp_d, 2),
                "bp_pred_C": fmt(bp_p, 2),
                "bp_db_C": fmt(bp_d, 2),
                "vp_db_or_pred_mmHg_25C": f"DB {fmt_sci_or_dec(vp_d)} / CAS예측 {fmt_sci_or_dec(vp_p)}",
                "pure_state_by_predicted": state_pred,
                "pure_state_by_db": state_db,
                "volatility_and_condition_note": vol_note,
                "solution_and_safety_caveat": "순물질 1기압 기준 참고 판단임. 용매에 녹은 혼합물 상태·실제 압력·밀폐 여부·용해도·열분해·실험 안전성 및 반응 성공은 미검증.",
            }
        )

    cond_csv = TABLES / "episuite_condition_comparison.csv"
    with cond_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(cond_rows[0].keys()))
        w.writeheader()
        w.writerows(cond_rows)

    # ------------------------------------------------------------------
    # 4. Write episuite_execution_record.json
    # ------------------------------------------------------------------
    exec_rec = {
        "recorded_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "analysis_script_command": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_version": platform.python_version(),
        "official_web_url": "https://episuite.dev/EpiWebSuite/#/",
        "epa_overview_url": "https://www.epa.gov/tsca-screening-tools/epi-suitetm-estimation-program-interface",
        "web_version_string": "확인 불가 (원본 CSV/DOCX 내보내기 파일에 웹 베타 버전 문자열 미수록)",
        "user_execution_date_kst": "2026-12-18 (16:45 ~ 17:09 KST)",
        "division_of_work": {
            "user_manual_web_execution": "사용자가 공식 EPI Suite 웹 베타에서 5개 물질 × 2가지 조회 방식(SMILES, CAS) = 총 10회 수동 조회 후 각 결과를 CSV 및 DOCX로 저장(총 20개 파일).",
            "ai_post_processing_and_verification": "AI가 20개 원본 파일을 수정 없이 읽어 RDKit 구조 일치 검증, CSV-DOCX 정밀도 비교, 물성·오차·ASKCOS 연계표 생성 및 시각화(PNG/SVG)와 분석 메모를 작성함.",
        },
        "models_used_in_episuite": [
            "MPBPWIN (Melting Point, Boiling Point, Vapor Pressure)",
            "KOWWIN (Log Kow)",
            "WSKOWWIN (Water Solubility from Log Kow + MP)",
            "WaterNT (Fragment-based Water Solubility)",
        ],
        "manual_query_procedure": [
            "1. 브라우저에서 https://episuite.dev/EpiWebSuite/#/ 접속",
            "2. 각 물질에 대해 SMILES 입력 조회 후 CSV 및 DOCX 다운로드 (5물질 × 2형식 = 10파일)",
            "3. 각 물질에 대해 중성 기준 CAS 번호 입력 조회 후 CSV 및 DOCX 다운로드 (5물질 × 2형식 = 10파일)",
            "4. 총 20개 원본 파일을 final-project/results/propranolol/raw/episuite/에 저장 (원본 미수정)",
        ],
        "input_molecules": [
            {
                "mol_id": m,
                "name_ko": ONE_LINE_KO[m],
                "smiles_submitted": by_mol[m]["smiles"]["identity"]["submitted_chemical"],
                "cas_submitted": by_mol[m]["cas"]["identity"]["submitted_chemical"],
                "cas_norm": by_mol[m]["cas"]["identity"]["cas_norm"],
                "free_base_verified": by_mol[m]["cas"]["identity"]["neutral_free_base_verified"],
            }
            for m in MOL_ORDER
        ],
        "double_extension_files_noted_unmodified": [
            "propranolol_smiles.csv.csv",
            "propranolol_smiles.docx.docx",
        ],
        "database_citation_limitation": "원본 CSV/DOCX 요약 출력에는 개별 문헌 출처(Reference)와 analogy/calculated 표기 열이 포함되지 않아, EXPERIMENTAL 칸 수록값의 직접 측정 여부를 파일만으로 확정할 수 없음.",
        "generated_outputs": {
            "file_verification_csv": "results/propranolol/tables/episuite_file_verification.csv",
            "property_comparison_csv": "results/propranolol/tables/episuite_property_comparison.csv",
            "prediction_errors_csv": "results/propranolol/tables/episuite_prediction_errors.csv",
            "condition_comparison_csv": "results/propranolol/tables/episuite_condition_comparison.csv",
            "environment_outputs_csv": "validation/episuite_environment_outputs.csv",
            "ui_reference_notes_md": "validation/episuite_ui_reference_notes.md",
            "analysis_memo_md": "results/propranolol/notes/episuite_property_analysis.md",
            "figures": [
                "report-assets/episuite/episuite_mp_bp_comparison.png",
                "report-assets/episuite/episuite_mp_bp_comparison.svg",
                "report-assets/episuite/episuite_askcos_temp_comparison.png",
                "report-assets/episuite/episuite_askcos_temp_comparison.svg",
                "report-assets/episuite/episuite_solubility_smiles_vs_cas.png",
                "report-assets/episuite/episuite_solubility_smiles_vs_cas.svg",
            ],
            "legacy_figure_copies": [
                "results/propranolol/figures/episuite_mp_bp_comparison.png",
                "results/propranolol/figures/episuite_mp_bp_comparison.svg",
                "results/propranolol/figures/episuite_askcos_temp_comparison.png",
                "results/propranolol/figures/episuite_askcos_temp_comparison.svg",
                "results/propranolol/figures/episuite_solubility_smiles_vs_cas.png",
                "results/propranolol/figures/episuite_solubility_smiles_vs_cas.svg",
            ],
        },
    }
    exec_json = RAW_EPI / "episuite_execution_record.json"
    exec_json.write_text(json.dumps(exec_rec, indent=2, ensure_ascii=False), encoding="utf-8")

    # ------------------------------------------------------------------
    # 5. Figure 1: Melting Point & Boiling Point (Predicted vs DB Slot)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.8), dpi=300, facecolor="white")
    x = np.arange(len(MOL_ORDER))
    w_bar = 0.36
    labels = [SHORT_KO[m] for m in MOL_ORDER]

    # Left panel: Melting Point
    ax = axes[0]
    ax.set_facecolor("white")
    mp_pred = [by_mol[m]["cas"]["properties_csv"]["Predicted Melting Point"] for m in MOL_ORDER]
    mp_db = [by_mol[m]["cas"]["properties_csv"]["Experimental Melting Point"] for m in MOL_ORDER]

    b1 = ax.bar(x - w_bar / 2, mp_pred, width=w_bar, color="#2B6CB0", edgecolor="#1A365D", linewidth=0.8, label="MPBPWIN 예측값 (ESTIMATED)")
    mp_db_plot = [v if v is not None else 0.0 for v in mp_db]
    b2 = ax.bar(x + w_bar / 2, mp_db_plot, width=w_bar, color="#DD6B20", edgecolor="#7B341E", linewidth=0.8, label="DB 수록값 (EXPERIMENTAL 칸*)")
    for idx, v in enumerate(mp_db):
        if v is None:
            b2[idx].set_visible(False)
            ax.text(x[idx] + w_bar / 2, 12, "N/A\n(수록값 없음)", ha="center", va="bottom", fontsize=8.0, color="#718096", fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.22", facecolor="#EDF2F7", edgecolor="#CBD5E0", lw=0.7))
        else:
            offset = 5 if v >= 0 else -6
            va = "bottom" if v >= 0 else "top"
            ax.text(x[idx] + w_bar / 2, v + offset, f"{v:.1f}", ha="center", va=va, fontsize=8.5, color="#7B341E", fontweight="bold")
    for idx, v in enumerate(mp_pred):
        offset = 5 if v >= 0 else -6
        va = "bottom" if v >= 0 else "top"
        ax.text(x[idx] - w_bar / 2, v + offset, f"{v:.1f}", ha="center", va=va, fontsize=8.5, color="#1A365D", fontweight="bold")

    ax.axhline(0, color="#4A5568", linewidth=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.0)
    ax.set_ylabel("녹는점 (°C)", fontsize=10.5, fontweight="bold")
    ax.set_title("(A) 녹는점 (MP): 예측값 vs 데이터베이스 수록값", fontsize=11.5, fontweight="bold", pad=10)
    ax.set_ylim(-120, 170)
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E0")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", fontsize=8.5, frameon=True, facecolor="white", edgecolor="#CBD5E0")

    # Right panel: Boiling Point
    ax = axes[1]
    ax.set_facecolor("white")
    bp_pred = [by_mol[m]["cas"]["properties_csv"]["Predicted Boiling Point"] for m in MOL_ORDER]
    bp_db = [by_mol[m]["cas"]["properties_csv"]["Experimental Boiling Point"] for m in MOL_ORDER]

    b3 = ax.bar(x - w_bar / 2, bp_pred, width=w_bar, color="#2B6CB0", edgecolor="#1A365D", linewidth=0.8, label="MPBPWIN 예측값 (ESTIMATED)")
    bp_db_plot = [v if v is not None else 0.0 for v in bp_db]
    b4 = ax.bar(x + w_bar / 2, bp_db_plot, width=w_bar, color="#DD6B20", edgecolor="#7B341E", linewidth=0.8, label="DB 수록값 (EXPERIMENTAL 칸*)")
    for idx, v in enumerate(bp_db):
        if v is None:
            b4[idx].set_visible(False)
            ax.text(x[idx] + w_bar / 2, 16, "N/A\n(수록값 없음)", ha="center", va="bottom", fontsize=8.0, color="#718096", fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.22", facecolor="#EDF2F7", edgecolor="#CBD5E0", lw=0.7))
        else:
            ax.text(x[idx] + w_bar / 2, v + 8, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5, color="#7B341E", fontweight="bold")
    for idx, v in enumerate(bp_pred):
        ax.text(x[idx] - w_bar / 2, v + 8, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5, color="#1A365D", fontweight="bold")

    ax.axhline(0, color="#4A5568", linewidth=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.0)
    ax.set_ylabel("끓는점 (°C, 1기압 기준)", fontsize=10.5, fontweight="bold")
    ax.set_title("(B) 끓는점 (BP): 예측값 vs 데이터베이스 수록값", fontsize=11.5, fontweight="bold", pad=10)
    ax.set_ylim(0, 445)
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#CBD5E0")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", fontsize=8.5, frameon=True, facecolor="white", edgecolor="#CBD5E0")

    fig.suptitle("EPI Suite (MPBPWIN) 5개 물질 녹는점·끓는점 예측값 및 데이터베이스 수록값 비교", fontsize=13.0, fontweight="bold", y=0.97)
    fig.text(
        0.5, 0.015,
        "*주: 원본 CSV/DOCX 요약 출력에 문헌 출처(Reference)와 analogy/calculated 구분이 포함되지 않아, DB 수록값의 직접 실험 측정 여부는 미확인 상태입니다. "
        "SMILES 조회와 CAS 조회의 MP·BP 예측값은 5개 물질 모두 동일합니다.",
        ha="center", fontsize=8.3, color="#4A5568",
    )
    fig.subplots_adjust(left=0.06, right=0.98, top=0.86, bottom=0.17, wspace=0.20)
    for ext in ("png", "svg"):
        fig.savefig(FIGURES / f"episuite_mp_bp_comparison.{ext}", dpi=300, facecolor="white")
        fig.savefig(REPORT_ASSETS_EPI / f"episuite_mp_bp_comparison.{ext}", dpi=300, facecolor="white")
    plt.close(fig)

    # ------------------------------------------------------------------
    # 6. Figure 2: ASKCOS Reaction Temperature Bands vs Pure MP/BP
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(12.8, 6.2), dpi=300, facecolor="white")
    ax.set_facecolor("white")

    y_pos = np.arange(len(MOL_ORDER))[::-1]
    # Shaded ASKCOS Step 1 and Step 2 temperature bands
    ax.axvspan(s1_min, s1_max, color="#3182CE", alpha=0.18, zorder=1)
    ax.axvspan(s2_min, s2_max, color="#E53E3E", alpha=0.18, zorder=1)
    ax.axvline(s1_min, color="#2B6CB0", linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
    ax.axvline(s1_max, color="#2B6CB0", linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
    ax.axvline(s2_min, color="#C53030", linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)
    ax.axvline(s2_max, color="#C53030", linestyle="--", linewidth=1.0, alpha=0.75, zorder=2)

    # Band headers at top
    ax.text((s1_min + s1_max) / 2, 4.55, f"ASKCOS 1단계\n({s1_min:.1f}~{s1_max:.1f} °C)",
            ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#2B6CB0",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#EBF8FF", edgecolor="#90CDF4", lw=0.8))
    ax.text((s2_min + s2_max) / 2 + 24, 4.55, f"ASKCOS 2단계\n({s2_min:.1f}~{s2_max:.1f} °C)",
            ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#C53030",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFF5F5", edgecolor="#FEB2B2", lw=0.8))

    for i, mol_id in enumerate(MOL_ORDER):
        y = y_pos[i]
        cp = by_mol[mol_id]["cas"]["properties_csv"]
        mp_p, mp_d = cp["Predicted Melting Point"], cp["Experimental Melting Point"]
        bp_p, bp_d = cp["Predicted Boiling Point"], cp["Experimental Boiling Point"]

        # Predicted liquid range (upper thin bar)
        ax.plot([mp_p, bp_p], [y + 0.14, y + 0.14], color="#2B6CB0", linewidth=3.0, linestyle="--", zorder=3)
        ax.scatter([mp_p], [y + 0.14], color="#2B6CB0", marker="o", s=55, zorder=4)
        ax.scatter([bp_p], [y + 0.14], color="#2B6CB0", marker="s", s=55, zorder=4)

        # DB liquid range or markers (lower solid bar)
        if mp_d is not None and bp_d is not None:
            ax.plot([mp_d, bp_d], [y - 0.14, y - 0.14], color="#DD6B20", linewidth=4.5, solid_capstyle="round", zorder=3)
            ax.scatter([mp_d], [y - 0.14], color="#DD6B20", marker="o", s=65, zorder=4)
            ax.scatter([bp_d], [y - 0.14], color="#DD6B20", marker="s", s=65, zorder=4)
            ax.text(mp_d - 6, y - 0.14, f"{mp_d:.1f}", ha="right", va="center", fontsize=8.0, color="#9C4221", fontweight="bold",
                    bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.82))
            ax.text(bp_d + 6, y - 0.14, f"{bp_d:.1f}", ha="left", va="center", fontsize=8.0, color="#9C4221", fontweight="bold",
                    bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.82))
        elif mp_d is not None and bp_d is None:
            ax.scatter([mp_d], [y - 0.14], color="#DD6B20", marker="o", s=65, zorder=4)
            ax.text(mp_d + 7, y - 0.14, f"DB MP {mp_d:.1f} °C (DB BP 없음)", ha="left", va="center", fontsize=8.0, color="#9C4221", fontweight="bold")
        else:
            ax.text(100, y - 0.14, "DB MP·BP 수록값 없음 (N/A)", ha="left", va="center", fontsize=8.0, color="#718096", style="italic")

        # Label predicted points neatly with white background halo
        ax.text(mp_p - 6, y + 0.14, f"{mp_p:.1f}", ha="right", va="center", fontsize=8.0, color="#1A365D",
                bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.82))
        ax.text(bp_p + 6, y + 0.14, f"{bp_p:.1f}", ha="left", va="center", fontsize=8.0, color="#1A365D",
                bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.82))

    # Callout specifically highlighting Isopropylamine 15.51 C BP gap!
    y_iso = y_pos[MOL_ORDER.index("isopropylamine")]
    ax.annotate(
        "이소프로필아민 BP 차이 15.51 °C\nDB 31.76 °C < S2 2순위 45.73 °C < 예측 47.27 °C",
        xy=(45.0, y_iso - 0.05),
        xytext=(155, y_iso - 0.02),
        fontsize=8.5,
        fontweight="bold",
        color="#9B2C2C",
        va="center",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFF5F5", edgecolor="#FC8181", lw=1.0),
        arrowprops=dict(arrowstyle="->", color="#C53030", lw=1.3),
    )

    ax.set_yticks(y_pos)
    ax.set_yticklabels([ONE_LINE_KO[m] for m in MOL_ORDER], fontsize=9.8, fontweight="bold")
    ax.set_xlabel("온도 (°C, 순물질 1기압 기준)", fontsize=10.5, fontweight="bold")
    ax.set_xlim(-130, 445)
    ax.set_ylim(-0.60, 5.15)
    ax.grid(axis="x", linestyle="--", alpha=0.45, color="#CBD5E0")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    legend_handles = [
        plt.Line2D([0], [0], color="#2B6CB0", lw=2.5, ls="--", marker="o", markersize=6, label="예측 구간 (● 예측 MP ~ ■ 예측 BP, MPBPWIN)"),
        plt.Line2D([0], [0], color="#DD6B20", lw=3.5, ls="-", marker="o", markersize=6, label="DB 수록 구간 (● DB MP ~ ■ DB BP, EXPERIMENTAL 칸)"),
        mpatches.Patch(facecolor="#3182CE", alpha=0.22, edgecolor="#2B6CB0", label=f"ASKCOS 1단계 예측 온도 ({s1_min:.2f}~{s1_max:.2f} °C)"),
        mpatches.Patch(facecolor="#E53E3E", alpha=0.22, edgecolor="#C53030", label=f"ASKCOS 2단계 예측 온도 ({s2_min:.2f}~{s2_max:.2f} °C)"),
    ]
    ax.legend(
        handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, -0.13),
        ncol=2, fontsize=8.4, frameon=True, facecolor="white", edgecolor="#CBD5E0",
    )
    ax.set_title("ASKCOS 예측 반응 온도와 순물질 녹는점·끓는점 비교", fontsize=12.0, fontweight="bold", pad=12)
    fig.text(
        0.5, 0.012,
        "온도 띠는 단계별 세 예측값의 최솟값과 최댓값 사이입니다. 순물질 기준 비교로 실제 혼합물의 상이나 압력을 결정할 수 없습니다.",
        ha="center", fontsize=8.3, color="#4A5568",
    )
    fig.subplots_adjust(left=0.17, right=0.97, top=0.91, bottom=0.24)
    for ext in ("png", "svg"):
        fig.savefig(FIGURES / f"episuite_askcos_temp_comparison.{ext}", dpi=300, facecolor="white")
        fig.savefig(REPORT_ASSETS_EPI / f"episuite_askcos_temp_comparison.{ext}", dpi=300, facecolor="white")
    plt.close(fig)

    # ------------------------------------------------------------------
    # 7. Figure 3: Water Solubility — SMILES vs CAS (WSKOWWIN vs WaterNT vs DB)
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(12.8, 5.9), dpi=300, facecolor="white")
    ax.set_facecolor("white")

    x = np.arange(len(MOL_ORDER))
    bw = 0.19
    wsk_s_vals = [by_mol[m]["smiles"]["properties_csv"]["Predicted Water Solubility, WSKow (mg/L)"] for m in MOL_ORDER]
    wsk_c_vals = [by_mol[m]["cas"]["properties_csv"]["Predicted Water Solubility, WSKow (mg/L)"] for m in MOL_ORDER]
    wnt_vals = [by_mol[m]["cas"]["properties_csv"]["Predicted Water Solubility, WaterNT (mg/L)"] for m in MOL_ORDER]
    ws_db_vals = [by_mol[m]["cas"]["properties_csv"]["Experimental Water Solubility (mg/L)"] for m in MOL_ORDER]

    r1 = ax.bar(x - 1.5 * bw, wsk_s_vals, width=bw, color="#63B3ED", edgecolor="#2B6CB0", lw=0.8, label="WSKOWWIN (SMILES 조회)")
    r2 = ax.bar(x - 0.5 * bw, wsk_c_vals, width=bw, color="#2B6CB0", edgecolor="#1A365D", lw=0.8, label="WSKOWWIN (CAS 조회)")
    r3 = ax.bar(x + 0.5 * bw, wnt_vals, width=bw, color="#38A169", edgecolor="#22543D", lw=0.8, label="WaterNT (SMILES=CAS 동일, 구조 조각 모델)")
    r4 = ax.bar(x + 1.5 * bw, [v if v is not None else 1.0 for v in ws_db_vals], width=bw, color="#DD6B20", edgecolor="#7B341E", lw=0.8, label="DB 수록값 (EXPERIMENTAL 칸*)")

    ax.set_yscale("log")
    ax.set_ylim(10, 4.5e6)

    for idx in range(len(MOL_ORDER)):
        # Value labels rotated slightly or stacked neatly
        for xpos, val, col in [
            (x[idx] - 1.5 * bw, wsk_s_vals[idx], "#2B6CB0"),
            (x[idx] - 0.5 * bw, wsk_c_vals[idx], "#1A365D"),
            (x[idx] + 0.5 * bw, wnt_vals[idx], "#22543D"),
        ]:
            txt = f"{val:,.0f}" if val >= 100 else f"{val:.1f}"
            ax.text(xpos, val * 1.13, txt, ha="center", va="bottom", fontsize=7.5, color=col, fontweight="bold", rotation=35)
        if ws_db_vals[idx] is None:
            r4[idx].set_visible(False)
            ax.text(x[idx] + 1.5 * bw, 16, "N/A", ha="center", va="bottom", fontsize=7.5, color="#718096", fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.16", facecolor="#EDF2F7", edgecolor="#CBD5E0", lw=0.6))
        else:
            v = ws_db_vals[idx]
            txt = f"{v:,.0f}" if v >= 100 else f"{v:.1f}"
            ax.text(x[idx] + 1.5 * bw, v * 1.13, txt, ha="center", va="bottom", fontsize=7.5, color="#7B341E", fontweight="bold", rotation=35)

    # Highlight Propranolol 9.4x shift and 1-Naphthyl glycidyl ether identical case cleanly in open white space
    idx_prop = MOL_ORDER.index("propranolol")
    ax.annotate(
        "프로프라놀롤 WSKOWWIN\nSMILES 1,293 / CAS 137 mg/L\nDB 수록값 61.7 mg/L",
        xy=(x[idx_prop] - 0.5 * bw, wsk_c_vals[idx_prop] * 2.4),
        xytext=(x[idx_prop] - 0.15, 7.5e4),
        ha="center", fontsize=8.0, fontweight="bold", color="#1A365D",
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#EBF8FF", edgecolor="#63B3ED", lw=0.9),
        arrowprops=dict(arrowstyle="->", color="#2B6CB0", lw=1.2),
    )
    idx_nge = MOL_ORDER.index("1_naphthyl_glycidyl_ether")
    ax.annotate(
        "수용해도 DB 칸 공란, 두 조회의 예측값 일치\n(WSKow 181 mg/L, WaterNT 45.3 mg/L)",
        xy=(x[idx_nge] - 0.5 * bw, wsk_c_vals[idx_nge] * 2.5),
        xytext=(x[idx_nge], 1.2e4),
        ha="center", fontsize=7.8, color="#4A5568",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#F7FAFC", edgecolor="#CBD5E0", lw=0.8),
        arrowprops=dict(arrowstyle="->", color="#718096", lw=1.0),
    )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.2)
    ax.set_ylabel("수용해도 (mg/L, 로그 축)", fontsize=10.5, fontweight="bold")
    ax.set_title("SMILES vs CAS 조회 방식에 따른 물 용해도 예측값 변동 비교 (WSKOWWIN vs WaterNT vs DB 수록값)", fontsize=11.8, fontweight="bold", pad=12)
    ax.grid(axis="y", which="both", linestyle="--", alpha=0.40, color="#CBD5E0")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    sol_legend_handles = [
        mpatches.Patch(facecolor="#63B3ED", edgecolor="#2B6CB0", lw=0.8, label="WSKOWWIN (SMILES 조회)"),
        mpatches.Patch(facecolor="#2B6CB0", edgecolor="#1A365D", lw=0.8, label="WSKOWWIN (CAS 조회)"),
        mpatches.Patch(facecolor="#38A169", edgecolor="#22543D", lw=0.8, label="WaterNT (SMILES=CAS 동일, 구조 조각 모델)"),
        mpatches.Patch(facecolor="#DD6B20", edgecolor="#7B341E", lw=0.8, label="DB 수록값 (EXPERIMENTAL 칸*)"),
    ]
    ax.legend(handles=sol_legend_handles, loc="upper left", ncol=2, fontsize=8.2, frameon=True, facecolor="white", edgecolor="#CBD5E0")
    fig.text(
        0.5, 0.015,
        "DB 수록값의 직접 측정 여부와 pH·온도 일치 여부는 미확인입니다. 조회 간 차이만으로 내부 입력 대체를 확정할 수 없습니다.",
        ha="center", fontsize=8.3, color="#4A5568",
    )
    fig.subplots_adjust(left=0.08, right=0.98, top=0.89, bottom=0.16)
    for ext in ("png", "svg"):
        fig.savefig(FIGURES / f"episuite_solubility_smiles_vs_cas.{ext}", dpi=300, facecolor="white")
        fig.savefig(REPORT_ASSETS_EPI / f"episuite_solubility_smiles_vs_cas.{ext}", dpi=300, facecolor="white")
    plt.close(fig)

    print(f"[SAVED] {comp_csv}")
    print(f"[SAVED] {err_csv}")
    print(f"[SAVED] {cond_csv}")
    print(f"[SAVED] {exec_json}")
    print("[SAVED] 3 figure pairs (PNG + SVG = 6 files) in results/propranolol/figures/ and report-assets/episuite/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
