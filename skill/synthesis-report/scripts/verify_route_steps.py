#!/usr/bin/env python
"""Verify the selected 2-step Propranolol synthesis route with RDKit.

Checks:
  - Molecule SMILES parsing & canonicalization
  - Exact continuity: Step 1 product == Step 2 intermediate reactant, Step 2 product == target
  - Elemental composition / atom balance (no byproduct identification)
  - Functional group presence via SMARTS
  - Unspecified stereocenter check (epichlorohydrin, glycidyl ether, propranolol)
  - Original AiZynthFinder template label; class and bond notes are prewritten annotations

Saves:
  - results/propranolol/raw/step_verification.json
  - results/propranolol/step_notes.md
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from project_paths import PROJECT, saved

from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, rdMolDescriptors


BASE = PROJECT
RES = BASE / "results" / "propranolol"
RAW = RES / "raw"


def atom_counts(mol: Chem.Mol) -> dict[str, int]:
    mol_h = Chem.AddHs(mol)
    c = Counter(atom.GetSymbol() for atom in mol_h.GetAtoms())
    return dict(sorted(c.items()))


def diff_counts(reactants: list[Chem.Mol], product: Chem.Mol) -> dict[str, int]:
    r_tot: Counter = Counter()
    for m in reactants:
        r_tot.update(atom_counts(m))
    p_tot = Counter(atom_counts(product))
    keys = sorted(set(r_tot) | set(p_tot))
    return {k: p_tot[k] - r_tot[k] for k in keys if p_tot[k] - r_tot[k] != 0}


def find_chiral_info(mol: Chem.Mol) -> dict:
    centers = Chem.FindMolChiralCenters(mol, includeUnassigned=True)
    return {
        "chiral_centers_count": len(centers),
        "centers": [{"atom_idx": idx, "label": lbl} for idx, lbl in centers],
        "has_unspecified_stereocenter": any(lbl == "?" for _, lbl in centers),
    }


def has_smarts(mol: Chem.Mol, smarts: str) -> bool:
    pat = Chem.MolFromSmarts(smarts)
    return bool(mol.HasSubstructMatch(pat)) if pat else False


def main() -> int:
    route_rxns = json.loads(saved(RAW / "route_reactions.json").read_text(encoding="utf-8"))
    selected_tree = json.loads(saved(RAW / "aizynth_selected_route.json").read_text(encoding="utf-8"))

    # Pull raw template labels from aizynth_selected_route.json without modifying it
    raw_labels = {}

    def walk_tree(node: dict, depth: int = 0) -> None:
        if node.get("type") == "mol":
            rxns = [c for c in node.get("children", []) if c.get("type") == "reaction"]
            if rxns:
                meta = rxns[0].get("metadata", {})
                raw_labels[meta.get("template_code")] = {
                    "classification": meta.get("classification"),
                    "template": meta.get("template"),
                    "policy_name": meta.get("policy_name"),
                    "policy_probability": meta.get("policy_probability"),
                }
                for child in rxns[0].get("children", []):
                    walk_tree(child, depth + 1)

    walk_tree(selected_tree)

    target_mol = Chem.MolFromSmiles(route_rxns["target_smiles"])
    assert target_mol is not None
    target_canon = Chem.MolToSmiles(target_mol, canonical=True)

    step_results = []
    for st in route_rxns["steps"]:
        rmols = [Chem.MolFromSmiles(s) for s in st["reactants"]]
        pmol = Chem.MolFromSmiles(st["product"])
        assert all(m is not None for m in rmols) and pmol is not None

        rcanons = [Chem.MolToSmiles(m, canonical=True) for m in rmols]
        pcanon = Chem.MolToSmiles(pmol, canonical=True)
        delta = diff_counts(rmols, pmol)
        tinfo = raw_labels.get(st["template_code"], {})

        fg_checks = {
            "reactants_has_phenol_OH": any(has_smarts(m, "[OX2H]c1ccccc1") for m in rmols),
            "reactants_has_epoxide": any(has_smarts(m, "C1OC1") for m in rmols),
            "reactants_has_alkyl_Cl": any(has_smarts(m, "[CX4][Cl]") for m in rmols),
            "reactants_has_primary_amine": any(has_smarts(m, "[NX3;H2][CX4]") for m in rmols),
            "product_has_epoxide": has_smarts(pmol, "C1OC1"),
            "product_has_aryl_ether": has_smarts(pmol, "[c][OX2][CX4]"),
            "product_has_secondary_amine": has_smarts(pmol, "[CX4][NX3;H1][CX4]"),
            "product_has_beta_amino_alcohol": has_smarts(pmol, "[NX3][CX4][CX4][OX2H]"),
        }

        # Historical field names retained; neither annotation is an RDKit prediction.
        if st["forward_step"] == 1:
            verified_class_ko = "에피클로로히드린과 1-나프톨의 글리시딜 아릴 에터 형성 (페놀성 O-알킬화 / 친핵성 치환)"
            bond_note = (
                "1-나프톨의 페놀성 산소(-OH)와 에피클로로히드린의 CH2-Cl 탄소 사이에 새로운 C-O 결합이 형성되고 "
                "C-Cl 결합과 O-H 결합이 끊어지며 HCl 1분자가 빠진다(원자 수 차이: H -1, Cl -1). "
                "실제 염기 조건에서는 에폭사이드 고리가 먼저 열린 뒤 다시 닫히는(개환-재고리화) 경로가 함께 관여할 수 있다."
            )
        else:
            verified_class_ko = "말단 에폭사이드의 아민 친핵성 개환 반응 (베타-아미노 알코올 형성)"
            bond_note = (
                "이소프로필아민의 질소(-NH2)가 1-나프틸 글리시딜 에터의 말단 에폭사이드 탄소를 공격해 "
                "새로운 C-N 결합이 형성되고, 그 탄소와 에폭사이드 산소 사이의 C-O 결합이 열려 2차 알코올(-OH)과 "
                "2차 아민(-NH-)이 된다. 모든 원자가 생성물에 그대로 포함된다(원자 수 차이 없음, 100% 원자 경제성)."
            )

        step_results.append(
            {
                "forward_step": st["forward_step"],
                "id": st["id"],
                "reaction_smiles": st["reaction_smiles"],
                "reactants": [
                    {
                        "smiles_input": s,
                        "smiles_canonical": c,
                        "formula": rdMolDescriptors.CalcMolFormula(m),
                        "mw": round(Descriptors.MolWt(m), 3),
                        "stereochemistry": find_chiral_info(m),
                    }
                    for s, c, m in zip(st["reactants"], rcanons, rmols)
                ],
                "product": {
                    "smiles_input": st["product"],
                    "smiles_canonical": pcanon,
                    "formula": rdMolDescriptors.CalcMolFormula(pmol),
                    "mw": round(Descriptors.MolWt(pmol), 3),
                    "stereochemistry": find_chiral_info(pmol),
                },
                "atom_balance_product_minus_reactants": delta,
                "functional_group_checks": fg_checks,
                "aizynth_original_label": tinfo.get("classification"),
                "aizynth_template_code": st["template_code"],
                "aizynth_policy_probability": st["policy_probability"],
                "verified_reaction_class_ko": verified_class_ko,
                "bond_change_summary_ko": bond_note,
            }
        )

    # Continuity checks
    s1_prod = step_results[0]["product"]["smiles_canonical"]
    s2_reacts = [r["smiles_canonical"] for r in step_results[1]["reactants"]]
    s2_prod = step_results[1]["product"]["smiles_canonical"]

    continuity = {
        "step1_product_matches_step2_reactant": s1_prod in s2_reacts,
        "step1_product_canonical": s1_prod,
        "step2_product_matches_target": s2_prod == target_canon,
        "target_canonical": target_canon,
        "target_stereochemistry": find_chiral_info(target_mol),
    }

    out_json = {
        "rdkit_version": rdBase.rdkitVersion,
        "continuity": continuity,
        "steps": step_results,
    }
    (RAW / "step_verification.json").write_text(
        json.dumps(out_json, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    md_lines = [
        "# 선정된 2단계 프로프라놀롤 합성 경로 RDKit 검증 및 해석 메모",
        "",
        f"- 검증 도구: RDKit `{rdBase.rdkitVersion}`",
        f"- 대상 물질: 프로프라놀롤 (`{target_canon}`)",
        f"- 1단계 생성물 → 2단계 반응물 연속성 확인: `{continuity['step1_product_matches_step2_reactant']}` (`{s1_prod}`)",
        f"- 2단계 생성물 → 최종 목표 물질 일치 확인: `{continuity['step2_product_matches_target']}`",
        "",
        "## 1. 단계별 구조 검사와 화학적 해석",
        "",
        "반응 유형·결합 변화 설명은 단계별로 미리 작성한 해석이다. RDKit은 작용기와 원자 조성 등을 확인했으며 반응 유형·결합 변화·실제 부산물을 자동 판정하지 않았다.",
        "",
    ]
    for sr in step_results:
        md_lines.extend(
            [
                f"### {sr['forward_step']}단계 ({sr['id']}): `{sr['reaction_smiles']}`",
                f"- **AiZynthFinder 원본 템플릿 분류 라벨:** `{sr['aizynth_original_label']}` (템플릿 `#{sr['aizynth_template_code']}`, 정책 확률 `{sr['aizynth_policy_probability']:.4f}`)",
                f"- **RDKit 구조 검증 기반 화학적 반응 유형:** {sr['verified_reaction_class_ko']}",
                f"- **원자 수 변화 (생성물 − 반응물):** `{sr['atom_balance_product_minus_reactants'] or '차이 없음 (모든 원자 보존)'}`",
                f"- **결합 변화 설명:** {sr['bond_change_summary_ko']}",
                f"- **생성물 입체중심 확인:** 카이랄 중심 `{sr['product']['stereochemistry']['chiral_centers_count']}`개, 입체화학 미지정 여부 `{sr['product']['stereochemistry']['has_unspecified_stereocenter']}`",
                "",
            ]
        )

    md_lines.extend(
        [
            "## 2. AiZynthFinder 분석 해석 보완 (중요 주의사항)",
            "",
            "- **탐색 설정 변경의 복합 영향:** 신규 Run 1과 Run 2는 탐색 반복 횟수(`100 → 300`)와 재고 목록(`ZINC → ZINC + 에피클로로히드린 카탈로그 1건`)을 동시에 변경했으므로, 두 요소 각각의 단독 영향이 독립적으로 분리·검증된 것은 아니다.",
            "- **모델 점수의 의미와 한계:** AiZynthFinder의 경로 점수(`state score`)와 단계별 정책 확률(`policy_probability`)은 학습된 반응 데이터베이스(USPTO) 기반의 상대적 탐색 지표일 뿐, 실제 실험에서의 합성 성공률이나 수율(%)을 뜻하지 않는다.",
            "- **재고 및 카탈로그 기록의 한계:** ZINC 재고 등재 여부나 에피클로로히드린의 카탈로그 기록(Sigma-Aldrich 45340)은 화합물 식별 정보일 뿐, 현재 시점의 실제 구매 가능 여부·재고 수량·가격·배송을 보장하지 않는다.",
            "- **입체화학 미지정:** 프로프라놀롤과 중간체(1-나프틸 글리시딜 에터), 출발물질(에피클로로히드린)에는 모두 카이랄 중심이 1개 존재하지만, 현재 입력 SMILES에는 입체화학(`@`/`@@`)이 지정되어 있지 않다. 따라서 특정 거울상 이성질체(*(R)* 또는 *(S)*)나 라세미 혼합물의 생성 비율이 검증된 것은 아니다.",
            "- **화학적 타당성 표현 주의:** 후보 1(에피클로로히드린 경유 2단계 경로)을 선정한 이유는 모델이 예측한 다단계 후보 중 두 단계 정책 확률이 모두 높고 단계 구조가 단순하며 잘 알려진 합성 틀에 해당하기 때문이다. 실험 또는 정량적 문헌 비교 없이 후보 1이 '가장 안전하다'거나 '부반응이 가장 적다'고 단정할 수 없다.",
            "",
        ]
    )
    (RES / "step_notes.md").write_text("\n".join(md_lines), encoding="utf-8")
    print("[OK] Step verification saved:", RAW / "step_verification.json")
    print("[OK] Step notes saved:", RES / "step_notes.md")
    print("  Continuity:", continuity)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
