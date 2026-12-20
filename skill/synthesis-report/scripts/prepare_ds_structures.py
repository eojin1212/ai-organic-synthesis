#!/usr/bin/env python
"""Convert MOPAC 23.2.5 PM7-optimized 3D geometries into verified SDF & MOL files for BIOVIA Discovery Studio.

Strictly uses:
  - Bond connectivity & bond orders from original RDKit molecules (NO bond guessing from XYZ!)
  - Exact 3D Cartesian coordinates from MOPAC PM7 optimization (results/propranolol/raw/mopac/mopac_summary.json)

Performs 6-point round-trip verification on every written .sdf and .mol file:
  1. Atom count match
  2. Element sequence match (1:1)
  3. Bond connectivity & bond order match (1:1)
  4. 3D coordinate fidelity (max abs diff <= 0.0001 Angstrom, V2000 precision)
  5. 3D stereochemistry (R/S) match
  6. Canonical non-isomeric SMILES match with original route SMILES

Also identifies exact 1-based atom indices of every reaction-center atom (matching Discovery Studio labels)
and saves verification & reaction-center reference CSVs inside final-project/.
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
from project_paths import PROJECT, saved

from rdkit import Chem, rdBase
from rdkit.Geometry import Point3D


FINAL = PROJECT
RES = FINAL / "results" / "propranolol"
RAW_MOPAC = RES / "raw" / "mopac"
RAW_DS = RES / "raw" / "discovery_studio"
TABLES = RES / "tables"


def bond_signature(mol: Chem.Mol) -> list[tuple[int, int, str]]:
    sigs = []
    for b in mol.GetBonds():
        i, j = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        if i > j:
            i, j = j, i
        sigs.append((i, j, str(b.GetBondType())))
    return sorted(sigs)


def max_coord_diff(mol_reloaded: Chem.Mol, mopac_coords: list[dict]) -> float:
    conf = mol_reloaded.GetConformer()
    m_diff = 0.0
    for i, c in enumerate(mopac_coords):
        p = conf.GetAtomPosition(i)
        m_diff = max(m_diff, abs(p.x - c["x"]), abs(p.y - c["y"]), abs(p.z - c["z"]))
    return m_diff


def check_bond_lengths(mol: Chem.Mol) -> tuple[float, float]:
    conf = mol.GetConformer()
    lens = []
    for b in mol.GetBonds():
        p1 = conf.GetAtomPosition(b.GetBeginAtomIdx())
        p2 = conf.GetAtomPosition(b.GetEndAtomIdx())
        d = math.sqrt((p1.x - p2.x) ** 2 + (p1.y - p2.y) ** 2 + (p1.z - p2.z) ** 2)
        lens.append(d)
    return round(min(lens), 4), round(max(lens), 4)


def build_element_seq_labels(mol_h: Chem.Mol) -> list[str]:
    """Build per-element sequential labels (C1, C2, ..., O1, N1, ...) as used by Discovery Studio Visualizer for MOL/SDF."""
    counts: dict[str, int] = {}
    labels: list[str] = []
    for a in mol_h.GetAtoms():
        sym = a.GetSymbol()
        counts[sym] = counts.get(sym, 0) + 1
        labels.append(f"{sym}{counts[sym]}")
    return labels


def identify_reaction_centers(mol_id: str, mol_h: Chem.Mol, elem_labels: list[str]) -> list[dict]:
    """Identify exact 1-based SDF atom numbers and per-element DS labels for key reaction centers."""
    centers = []

    def add_center(idx0: int, role: str, desc_ko: str, suggested_color: str):
        a = mol_h.GetAtomWithIdx(idx0)
        centers.append(
            {
                "mol_id": mol_id,
                "atom_no_1based": idx0 + 1,
                "atom_label_file_order": f"{a.GetSymbol()}{idx0 + 1}",
                "ds_element_label": elem_labels[idx0],
                "element": a.GetSymbol(),
                "reaction_center_role": role,
                "description_ko": desc_ko,
                "recommended_ds_highlight_color": suggested_color,
            }
        )

    if mol_id == "1_naphthol":
        # Phenolic oxygen + attached aromatic ipso carbon + phenolic H
        pat = Chem.MolFromSmarts("[OX2H][c]")
        for o_idx, c_idx in mol_h.GetSubstructMatches(pat):
            add_center(o_idx, "핵심 친핵성 원자 (1단계)", "중성 페놀의 산소. 탈양성자화 후 공격은 기전 가설", "빨강(Red) 또는 주황(Orange)")
            add_center(c_idx, "인접 방향족 탄소", "페놀 산소가 결합된 나프탈렌 1번 탄소", "노랑(Yellow)")
            for nb in mol_h.GetAtomWithIdx(o_idx).GetNeighbors():
                if nb.GetSymbol() == "H":
                    add_center(nb.GetIdx(), "산성 페놀 수소", "염기에 의해 제거되는 -OH 수소", "연두(Light Green)")

    elif mol_id == "epichlorohydrin":
        # Cl-CH2-CH(O)CH2
        pat_cl = Chem.MolFromSmarts("[Cl][CH2][CH]1[O][CH2]1")
        for cl_i, c_cl, c_int, o_ep, c_term in mol_h.GetSubstructMatches(pat_cl):
            add_center(c_cl, "핵심 친전자성 탄소 (CH2-Cl, 1단계)", "염소(Cl)가 붙은 1차 탄소: SN2 치환 공격 자리", "주황(Orange)")
            add_center(cl_i, "이탈기 (Cl)", "1단계 치환 반응에서 빠져나가는 염소 원자", "초록(Green)")
            add_center(c_term, "에폭사이드 말단 탄소 (CH2)", "에폭사이드 고리 바깥쪽 탄소 (경쟁적 개환 공격 가능 자리)", "파랑(Blue)")
            add_center(c_int, "에폭사이드 내부 탄소 (CH, 카이랄)", "에폭사이드 고리 안쪽 탄소 (치환기가 있어 입체 장애 비교 대상)", "하늘(Cyan)")
            add_center(o_ep, "에폭사이드 산소 (O)", "삼각형 에폭사이드 고리의 산소 원자", "빨강(Red)")

    elif mol_id == "1_naphthyl_glycidyl_ether":
        # Ar-O-CH2-CH1-O-CH2-1
        pat_ge = Chem.MolFromSmarts("[c][OX2][CH2][CH]1[O][CH2]1")
        for c_ar, o_eth, c_link, c_int, o_ep, c_term in mol_h.GetSubstructMatches(pat_ge):
            add_center(c_term, "핵심 반응 중심 — 에폭사이드 말단 탄소 (CH2, 2단계)", "선정 경로의 C–N 결합 형성 위치. 실제 공격 빈도는 미확인", "주황(Orange)")
            add_center(c_int, "비교 대상 — 에폭사이드 내부 탄소 (CH, 카이랄)", "나프톡시메틸기가 붙은 안쪽 탄소 (말단 탄소와 접근성 비교 대상)", "파랑(Blue)")
            add_center(o_ep, "에폭사이드 고리 산소 (O)", "2단계 개환 시 C-O 결합이 끊어져 -OH가 되는 산소", "빨강(Red)")
            add_center(o_eth, "아릴 에터 산소 (O)", "S1에서 알킬 탄소와 결합하는 1-나프톨 유래 산소", "보라(Purple)")

    elif mol_id == "isopropylamine":
        pat_n = Chem.MolFromSmarts("[NX3H2][CH]([CH3])[CH3]")
        for n_i, c_meth, c_m1, c_m2 in mol_h.GetSubstructMatches(pat_n):
            add_center(n_i, "핵심 친핵성 원자 (2단계)", "1차 아민 질소(-NH2): 비공유 전자쌍으로 에폭사이드 말단 탄소를 공격", "파랑(Blue)")
            add_center(c_meth, "인접 메틴 탄소 (CH)", "두 메틸기가 붙어 질소 주변 입체 크기를 결정하는 탄소", "노랑(Yellow)")

    elif mol_id == "propranolol":
        pat_p = Chem.MolFromSmarts("[CH3][CH]([CH3])[NH][CH2][CH]([OX2H])[CH2][OX2][c]")
        for m in mol_h.GetSubstructMatches(pat_p):
            _, _, _, n_i, c_n, c_oh, o_oh, c_o, o_eth, c_ar = m
            add_center(n_i, "생성된 2차 아민 질소 (-NH-)", "2단계 에폭사이드 개환으로 형성된 베타-아미노 알코올의 아민 부위", "파랑(Blue)")
            add_center(o_oh, "생성된 하이드록실 산소 (-OH)", "에폭사이드 고리가 열리며 생성된 2차 알코올 부위 (수소결합 가능)", "빨강(Red)")
            add_center(c_oh, "카이랄 중심 탄소 (CH-OH)", "프로프라놀롤의 거울상 이성질체를 결정하는 비대칭 탄소", "주황(Orange)")
            add_center(o_eth, "아릴 에터 산소 (-O-)", "1단계에서 형성되어 나프탈렌 고리와 사슬을 잇는 에터 산소", "보라(Purple)")

    return centers


def main() -> int:
    RAW_DS.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    mopac_data = json.loads(saved(RAW_MOPAC / "mopac_summary.json").read_text(encoding="utf-8"))

    verif_rows = []
    center_rows = []
    full_report = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_version": platform.python_version(),
        "rdkit_version": rdBase.rdkitVersion,
        "source_mopac_summary": str(RAW_MOPAC / "mopac_summary.json"),
        "bond_source_policy": "Original RDKit molecule bond connectivity and bond orders preserved; ZERO bond guessing from XYZ.",
        "discovery_studio_execution_status": "NOT_YET_EXECUTED_BY_USER_GUI",
        "molecules": [],
    }

    for mol_rec in mopac_data["molecules"]:
        mol_id = mol_rec["mol_id"]
        name_ko = mol_rec["name_ko"]
        smiles_in = mol_rec["smiles_input"]
        canon_in = mol_rec["rdkit_3d_init"]["canonical_smiles"]
        mopac_coords = mol_rec["results"]["optimized_coordinates"]

        # 1. Build molecule strictly from original SMILES (preserves exact RDKit bonds & bond orders!)
        base_mol = Chem.MolFromSmiles(smiles_in)
        assert base_mol is not None
        mol_h = Chem.AddHs(base_mol)
        mol_h.SetProp("_Name", f"{mol_id} ({name_ko}) - MOPAC 23.2.5 PM7 optimized")

        elem_labels = build_element_seq_labels(mol_h)
        orig_atoms = mol_h.GetNumAtoms()
        orig_elems = [a.GetSymbol() for a in mol_h.GetAtoms()]
        orig_bonds = bond_signature(mol_h)

        # Verify 1:1 atom count & element order against MOPAC output BEFORE injecting coords
        mopac_elems = [c["element"] for c in mopac_coords]
        assert orig_atoms == len(mopac_coords), f"Atom count mismatch for {mol_id}: {orig_atoms} vs {len(mopac_coords)}"
        assert orig_elems == mopac_elems, f"Element order mismatch for {mol_id}"

        # 2. Inject exact MOPAC PM7-optimized 3D coordinates into Conformer
        conf = Chem.Conformer(orig_atoms)
        for i, c in enumerate(mopac_coords):
            conf.SetAtomPosition(i, Point3D(c["x"], c["y"], c["z"]))
        mol_h.RemoveAllConformers()
        mol_h.AddConformer(conf, assignId=True)
        Chem.AssignStereochemistryFrom3D(mol_h)
        orig_chiral = Chem.FindMolChiralCenters(mol_h, includeUnassigned=True)

        # Attach provenance metadata properties for SDF
        r = mol_rec["results"]
        mol_h.SetProp("SOURCE_PROGRAM", "MOPAC 23.2.5 (PM7 PRECISE)")
        mol_h.SetProp("CANONICAL_SMILES", canon_in)
        mol_h.SetProp("HEAT_OF_FORMATION_KCAL_MOL", str(r["heat_of_formation_kcal_mol"]))
        mol_h.SetProp("HOMO_EV", str(r["homo_ev"]))
        mol_h.SetProp("LUMO_EV", str(r["lumo_ev"]))
        mol_h.SetProp("DIPOLE_DEBYE", str(r["dipole_debye"]))

        sdf_path = RAW_DS / f"{mol_id}_mopac_pm7.sdf"
        mol_path = RAW_DS / f"{mol_id}_mopac_pm7.mol"

        writer = Chem.SDWriter(str(sdf_path))
        writer.write(mol_h)
        writer.close()

        Chem.MolToMolFile(mol_h, str(mol_path))

        # 3. Round-trip reload & 6-point verification on BOTH .sdf and .mol!
        sdf_mol = next(Chem.SDMolSupplier(str(sdf_path), removeHs=False, sanitize=True))
        mol_mol = Chem.MolFromMolFile(str(mol_path), removeHs=False, sanitize=True)
        assert sdf_mol is not None and mol_mol is not None

        def verify_reloaded(reloaded: Chem.Mol, fmt: str) -> dict:
            Chem.AssignStereochemistryFrom3D(reloaded)
            rel_atoms = reloaded.GetNumAtoms()
            rel_elems = [a.GetSymbol() for a in reloaded.GetAtoms()]
            rel_bonds = bond_signature(reloaded)
            rel_diff = max_coord_diff(reloaded, mopac_coords)
            rel_chiral = Chem.FindMolChiralCenters(reloaded, includeUnassigned=True)
            rel_smiles_no_stereo = Chem.MolToSmiles(Chem.RemoveHs(reloaded), isomericSmiles=False, canonical=True)
            min_bl, max_bl = check_bond_lengths(reloaded)
            return {
                "format": fmt,
                "atom_count_match": rel_atoms == orig_atoms,
                "atom_count": rel_atoms,
                "element_order_match": rel_elems == orig_elems,
                "bond_connectivity_and_order_match": rel_bonds == orig_bonds,
                "bond_count": len(rel_bonds),
                "max_coord_diff_angstrom": round(rel_diff, 6),
                "coord_within_v2000_tolerance": rel_diff <= 1e-4,
                "stereochem_match": rel_chiral == orig_chiral,
                "stereochem_3d": [
                    {
                        "atom_idx_0based": i,
                        "atom_no_1based": i + 1,
                        "ds_element_label": elem_labels[i],
                        "label": l,
                    }
                    for i, l in rel_chiral
                ],
                "smiles_match_original": rel_smiles_no_stereo == canon_in,
                "reloaded_canonical_smiles": rel_smiles_no_stereo,
                "min_bond_length_angstrom": min_bl,
                "max_bond_length_angstrom": max_bl,
            }

        v_sdf = verify_reloaded(sdf_mol, "SDF")
        v_mol = verify_reloaded(mol_mol, "MOL")
        all_pass = all(
            [
                v_sdf["atom_count_match"],
                v_sdf["element_order_match"],
                v_sdf["bond_connectivity_and_order_match"],
                v_sdf["coord_within_v2000_tolerance"],
                v_sdf["stereochem_match"],
                v_sdf["smiles_match_original"],
                v_mol["atom_count_match"],
                v_mol["element_order_match"],
                v_mol["bond_connectivity_and_order_match"],
                v_mol["coord_within_v2000_tolerance"],
                v_mol["stereochem_match"],
                v_mol["smiles_match_original"],
            ]
        )

        centers = identify_reaction_centers(mol_id, mol_h, elem_labels)
        center_rows.extend(dict(c,rdkit_index_0based=int(c['atom_no_1based'])-1) for c in centers)

        chiral_str = ", ".join(
            f"#{i + 1} {elem_labels[i]}({l})" for i, l in orig_chiral
        ) or "비카이랄"
        verif_rows.append(
            {
                "mol_id": mol_id,
                "name_ko": name_ko,
                "sdf_file": f"results/propranolol/raw/discovery_studio/{sdf_path.name}",
                "mol_file": f"results/propranolol/raw/discovery_studio/{mol_path.name}",
                "atom_count": orig_atoms,
                "bond_count": len(orig_bonds),
                "atom_and_element_match": v_sdf["atom_count_match"] and v_sdf["element_order_match"],
                "bond_connectivity_order_match": v_sdf["bond_connectivity_and_order_match"],
                "max_3d_coord_diff_A": v_sdf["max_coord_diff_angstrom"],
                "bond_length_range_A": f"{v_sdf['min_bond_length_angstrom']} ~ {v_sdf['max_bond_length_angstrom']}",
                "stereochem_3d": chiral_str,
                "stereochem_match": v_sdf["stereochem_match"],
                "smiles_match": v_sdf["smiles_match_original"],
                "all_6_checks_passed": all_pass,
            }
        )
        full_report["molecules"].append(
            {
                "mol_id": mol_id,
                "name_ko": name_ko,
                "sdf_path": str(sdf_path),
                "mol_path": str(mol_path),
                "sdf_verification": v_sdf,
                "mol_verification": v_mol,
                "reaction_centers": centers,
            }
        )
        print(
            f"[OK] {mol_id:27s} | atoms={orig_atoms:2d} bonds={len(orig_bonds):2d} | "
            f"max_diff={v_sdf['max_coord_diff_angstrom']:.6f} A | stereo={chiral_str:6s} | "
            f"all_6_pass={all_pass} | centers={len(centers)}"
        )

    # Also write a combined multi-molecule SDF for easy batch viewing in Discovery Studio
    combined_sdf = RAW_DS / "all_5_propranolol_route_mopac_pm7.sdf"
    w_all = Chem.SDWriter(str(combined_sdf))
    for mol_rec in full_report["molecules"]:
        m = next(Chem.SDMolSupplier(mol_rec["sdf_path"], removeHs=False, sanitize=True))
        w_all.write(m)
    w_all.close()
    full_report["combined_sdf_path"] = str(combined_sdf)

    (RAW_DS / "ds_structure_conversion_verification.json").write_text(
        json.dumps(full_report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    with (TABLES / "ds_structure_verification.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(verif_rows[0].keys()))
        w.writeheader()
        w.writerows(verif_rows)
    with (TABLES / "ds_reaction_centers.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(center_rows[0].keys()))
        w.writeheader()
        w.writerows(center_rows)

    print(f"\n[DONE] Wrote 5 individual .sdf/.mol pairs + combined SDF + verification tables!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
