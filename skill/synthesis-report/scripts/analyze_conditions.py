#!/usr/bin/env python
"""Compare real ASKCOS v2 FP and Parrot condition predictions for Propranolol 2-step route.

Reads ONLY our newly executed raw outputs inside final-project/results/propranolol/raw/:
  - route_reactions.json
  - askcos_raw.json
  - parrot_raw.csv
And reads professor's example strictly as a separate reference:
  - references/professor_example/.../raw/askcos_raw.json
  - references/professor_example/.../raw/parrot_raw.csv

Saves inside final-project/results/propranolol/:
  - tables/conditions_top3_comparison.csv
  - tables/conditions_vs_professor_comparison.csv
  - condition_feasibility_analysis.md
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from project_paths import PROJECT, saved
from condition_evidence import annotations
from rdkit import Chem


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

CHEM_DICT = {
    "CN(C)C=O": ("DMF (N,N-디메틸포름아마이드)", "극성 비양성자성 용매 (반응물 용해 및 SN2 반응 촉진)"),
    "O": ("물 (H2O)", "극성 양성자성 용매 (무기 염기 용해, 단 NaH와 격렬히 반응·에폭사이드 가수분해 주의)"),
    "[NaH]": ("수소화나트륨 (NaH)", "강염기 (1-나프톨의 -OH에서 H+를 떼어 친핵성 나프톡사이드 형성; 물과 충돌)"),
    "[H-].[Na+]": ("수소화나트륨 (NaH)", "강염기 (1-나프톨 탈양성자화; 물과 격렬히 반응)"),
    "O[Na]": ("수산화나트륨 (NaOH)", "강염기 (1-나프톨 탈양성자화 및 생성 HCl 중화)"),
    "[Na+].[OH-]": ("수산화나트륨 (NaOH)", "강염기 (1-나프톨 탈양성자화 및 생성 HCl 중화)"),
    "CC(C)=O": ("아세톤", "극성 비양성자성 용매 (탄산칼륨 등 염기와 함께 페놀 알킬화에 자주 사용)"),
    "CCC(C)=O": ("2-뷰타논 (MEK)", "극성 비양성자성 용매 (아세톤과 유사한 케톤 용매)"),
    "O=C([O-])[O-].[K+].[K+]": ("탄산칼륨 (K2CO3)", "약염기/중간 염기 (페놀 탈양성자화 및 HCl 중화)"),
    "CC(C)O": ("이소프로판올 (IPA)", "극성 양성자성 알코올 용매 (수소결합으로 에폭사이드 활성화 + 기질 용해)"),
    "CO": ("메탄올 (MeOH)", "극성 양성자성 알코올 용매 (에폭사이드 개환 촉진 + 높은 용해력)"),
    "CCO": ("에탄올 (EtOH)", "극성 양성자성 알코올 용매 (에폭사이드 개환 촉진 + 범용 용매)"),
    "CC(C)(C)O": ("tert-뷰탄올 (t-BuOH)", "입체 장애가 큰 알코올 용매 (용매 자체의 친핵성 부반응이 상대적으로 적음)"),
    "C1CCNCC1": ("피페리딘", "유기 아민 촉매/염기 (친핵성 아민으로 에피클로로히드린과 부반응 가능)"),
}


def canon(smi: str) -> str:
    if not smi or smi == "[EOS]":
        return smi
    m = Chem.MolFromSmiles(smi)
    return Chem.MolToSmiles(m, canonical=True) if m else smi


CANON_CHEM = {canon(k): v for k, v in CHEM_DICT.items()}


def chem_name(smi: str) -> str:
    if not smi or smi == "[EOS]":
        return ""
    c = canon(smi)
    return CANON_CHEM.get(c, (smi, "미분류"))[0]


def parse_parrot_csv(csv_path: Path) -> list[dict]:
    """Parse Parrot CSV into list of step groups (each with reaction SMILES and rows)."""
    groups = []
    cur = None
    with csv_path.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rxn = (row.get("rxn_smiles") or "").strip()
            if rxn:
                cur = {"rxn_smiles": rxn, "rows": []}
                groups.append(cur)
            if cur is not None:
                cur["rows"].append(row)
    return groups


def clean_slot(val: str) -> str:
    v = (val or "").strip()
    if not v or v == "[EOS]":
        return ""
    return v


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)

    route = json.loads(saved(RAW / "route_reactions.json").read_text(encoding="utf-8"))
    askcos_new = json.loads(saved(RAW / "askcos_raw.json").read_text(encoding="utf-8"))
    parrot_new = parse_parrot_csv(RAW / "parrot_raw.csv")

    has_example = all((PROF_RAW / name).is_file() for name in ("askcos_raw.json", "parrot_raw.csv"))
    if has_example:
        askcos_prof = json.loads((PROF_RAW / "askcos_raw.json").read_text(encoding="utf-8"))
        parrot_prof = parse_parrot_csv(PROF_RAW / "parrot_raw.csv")

    # ------------------------------------------------------------------
    # 1. Stage-by-stage Top-3 comparison CSV (strictly OUR new results!)
    # ------------------------------------------------------------------
    top3_rows = []
    for idx, st in enumerate(route["steps"]):
        step_no = st["forward_step"]
        step_id = st["id"]
        rxn_smi = st["reaction_smiles"]

        # ASKCOS top 3
        a_step = askcos_new[idx]
        for rank, cand in enumerate(a_step["response"][:3], 1):
            added = [ag for ag in cand["agents"] if ag.get("role") != "REACTANT"]
            added_smis = [ag["smi_or_name"] for ag in added]
            added_names = [chem_name(s) for s in added_smis]
            temp_k = cand.get("temperature")
            temp_c = round(temp_k - 273.15, 2) if isinstance(temp_k, (int, float)) else ""

            top3_rows.append(
                {
                    "forward_step": step_no,
                    "step_id": step_id,
                    "reaction_smiles": rxn_smi,
                    "model": "ASKCOS v2 FP",
                    "rank": rank,
                    "catalyst_model_output": "모델 미제공 (역할 미구분)",
                    "solvent_model_output": "모델 미제공 (역할 미구분)",
                    "reagent_model_output": "모델 미제공 (역할 미구분)",
                    "added_components_raw_smiles": " + ".join(added_smis) if added_smis else "(없음)",
                    "added_components_ko": " + ".join(added_names) if added_names else "(없음)",
                    "temperature_K": round(temp_k, 2) if isinstance(temp_k, (int, float)) else "미제공",
                    "temperature_C": temp_c if temp_c != "" else "미제공",
                    "model_score": round(cand["score"], 6),
                }
            )

        # Parrot top 3
        p_step = parrot_new[idx]
        for rank, prow in enumerate(p_step["rows"][:3], 1):
            c1 = clean_slot(prow.get("catalyst1", ""))
            s1 = clean_slot(prow.get("solvent1", ""))
            s2 = clean_slot(prow.get("solvent2", ""))
            r1 = clean_slot(prow.get("reagent1", ""))
            r2 = clean_slot(prow.get("reagent2", ""))

            solvs = [x for x in (s1, s2) if x]
            reags = [x for x in (r1, r2) if x]
            all_smis = ([c1] if c1 else []) + solvs + reags
            all_names = [chem_name(s) for s in all_smis]

            top3_rows.append(
                {
                    "forward_step": step_no,
                    "step_id": step_id,
                    "reaction_smiles": rxn_smi,
                    "model": "Parrot (USPTO-Condition)",
                    "rank": rank,
                    "catalyst_model_output": f"{chem_name(c1)} ({c1})" if c1 else "(없음)",
                    "solvent_model_output": " + ".join(f"{chem_name(x)} ({x})" for x in solvs) if solvs else "(없음)",
                    "reagent_model_output": " + ".join(f"{chem_name(x)} ({x})" for x in reags) if reags else "(없음)",
                    "added_components_raw_smiles": " + ".join(all_smis) if all_smis else "(없음)",
                    "added_components_ko": " + ".join(all_names) if all_names else "(없음)",
                    "model_score": float(prow["scores"]),
                }
            )

    for row in top3_rows:
        row.update(annotations(row))
    with (TABLES / "conditions_top3_comparison.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(top3_rows[0].keys()))
        w.writeheader()
        w.writerows(top3_rows)

    # ------------------------------------------------------------------
    # 2. Comparison vs Professor's Example (strictly separated!)
    # ------------------------------------------------------------------
    if has_example:
        vs_rows = []
        for idx, st in enumerate(route["steps"]):
            step_no = st["forward_step"]
            # ASKCOS
            for rank in range(1, 4):
                nc = askcos_new[idx]["response"][rank - 1]
                pc = askcos_prof[idx]["response"][rank - 1]
                n_added = " + ".join(chem_name(a["smi_or_name"]) for a in nc["agents"] if a.get("role") != "REACTANT")
                p_added = " + ".join(chem_name(a["smi_or_name"]) for a in pc["agents"] if a.get("role") != "REACTANT")
                n_tc = round(nc["temperature"] - 273.15, 2)
                p_tc = round(pc["temperature"] - 273.15, 2)
                same = (n_added == p_added) and (abs(nc["score"] - pc["score"]) < 1e-6) and (abs(n_tc - p_tc) < 0.01)
                vs_rows.append(
                    {
                        "forward_step": step_no,
                        "model": "ASKCOS v2 FP",
                        "rank": rank,
                        "our_new_result": f"{n_added} | {n_tc}°C | score={nc['score']:.5f}",
                        "professor_example_reference": f"{p_added} | {p_tc}°C | score={pc['score']:.5f}",
                        "match_status": "완전 일치" if same else "차이 있음",
                    }
                )
            # Parrot
            for rank in range(1, 4):
                nr = parrot_new[idx]["rows"][rank - 1]
                pr = parrot_prof[idx]["rows"][rank - 1]

                def fmt_p(r):
                    parts = []
                    for k, lbl in [("catalyst1", "촉매"), ("solvent1", "용매1"), ("solvent2", "용매2"), ("reagent1", "시약1"), ("reagent2", "시약2")]:
                        v = clean_slot(r.get(k, ""))
                        if v:
                            parts.append(f"{lbl}:{chem_name(v)}")
                    return f"{', '.join(parts) if parts else '(없음)'} | score={r['scores']}"

                n_str = fmt_p(nr)
                p_str = fmt_p(pr)
                n_set = {canon(clean_slot(nr.get(k, ""))) for k in ("catalyst1", "solvent1", "solvent2", "reagent1", "reagent2") if clean_slot(nr.get(k, ""))}
                p_set = {canon(clean_slot(pr.get(k, ""))) for k in ("catalyst1", "solvent1", "solvent2", "reagent1", "reagent2") if clean_slot(pr.get(k, ""))}
                if n_set == p_set:
                    status = "성분 일치 (로그 점수만 미세 차이)"
                else:
                    status = "성분 차이 (신규 실행은 염기 슬롯 누락·용매만 예측)"
                vs_rows.append(
                    {
                        "forward_step": step_no,
                        "model": "Parrot (USPTO-Condition)",
                        "rank": rank,
                        "our_new_result": n_str,
                        "professor_example_reference": p_str,
                        "match_status": status,
                    }
                )

        with (TABLES / "conditions_vs_professor_comparison.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(vs_rows[0].keys()))
            w.writeheader()
            w.writerows(vs_rows)

    # ------------------------------------------------------------------
    # 3. Chemical Feasibility & Model Comparison Memo (Markdown)
    # ------------------------------------------------------------------
    memo = """# 반응 조건 예측 비교 · 저장 자료 해석 범위

- 입력: `raw/route_reactions.json`의 S1과 S2 각각의 정방향 반응 SMILES. `raw/askcos_raw.json` 요청 및 `raw/parrot_input.txt`와 대조한다. S1의 H·Cl 조성 차이가 실제 HCl 방출을 입증하지는 않는다.
- 순위·성분·반응 온도·점수: `tables/conditions_top3_comparison.csv`. ASKCOS의 추가 성분은 역할 미구분이며, 성분 선택과 종료의 확률 곱은 조합 길이에도 영향을 받는다. 온도는 별도 회귀 결과다. Parrot 점수는 슬롯별 확률 곱의 자연로그이며 이번 실행에서 온도는 미예측이다.
- S1: ASKCOS 첫 후보는 물–NaH 접촉 시 발열·수소 발생, 첫 두 후보는 DMF–NaH 자체의 열적 위험이 있다. 물–NaOH 조합도 안전성·선택성은 미검증이다. Parrot 상위 세 후보에는 염기가 없어 나프톡사이드 형성에 필요한 조건이 충분한지 불명이다. 하위에는 염기가 있다. 원본의 [EOS]는 조건 성분에서 제외했으며 염기 부재 원인은 미확인이다.
- S2: 두 모델에서 IPA와 MeOH가 각각 첫째와 둘째다. 셋째는 에탄올과 tert-뷰탄올로 다르다. 반응 온도 비교에는 이소프로필아민 순물질의 DB 수록값과 추정값을 구별한다. 혼합계의 기화·압력·안전성을 이 값으로 확정할 수 없다.
- 근거: `raw/parrot_raw.csv`, `condition_analysis_addendum.md`, 프로젝트 루트의 `skill/synthesis-report/references/conditions.md`. 이번 대조는 저장 결과에 대한 사후 해석이며 수율·반응속도·공정 안전성을 검증한 실험이 아니다."""
    (RES / "condition_feasibility_analysis.md").write_text(memo.strip() + "\n", encoding="utf-8")
    print("[OK] Saved:", TABLES / "conditions_top3_comparison.csv")
    if has_example:
        print("[OK] Saved:", TABLES / "conditions_vs_professor_comparison.csv")
    print("[OK] Saved:", RES / "condition_feasibility_analysis.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
