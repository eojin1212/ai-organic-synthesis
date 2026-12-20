#!/usr/bin/env python
"""Generate RDKit 3D conformers and run MOPAC 23.2.5 PM7 calculations for the 5 Propranolol route molecules.

Molecules (exact SMILES from final-project/results/propranolol/raw/route_reactions.json):
  1. propranolol               : CC(C)NCC(O)COc1cccc2ccccc12
  2. 1_naphthol                : Oc1cccc2ccccc12
  3. epichlorohydrin           : ClCC1CO1
  4. 1_naphthyl_glycidyl_ether : c1ccc2c(OCC3CO3)cccc2c1
  5. isopropylamine            : CC(C)N

Protocol:
  - Neutral gas-phase closed-shell singlet molecules (formal charge = 0, explicit H added via RDKit).
  - 20 initial 3D conformers generated with RDKit ETKDGv3 (randomSeed=42).
  - Pre-optimized with MMFF94 (maxIters=1000); lowest-MMFF94-energy conformer selected.
  - Geometry optimization and electronic property calculation via MOPAC 23.2.5 (`PM7 PRECISE CHARGE=0 SINGLET GRAPHF`).

Saves strictly inside final-project/:
  - results/propranolol/raw/mopac/<mol>.mop, .out, .arc, .mgf, <mol>_init.xyz, <mol>_opt.xyz
  - results/propranolol/raw/mopac/mopac_summary.json, mopac_execution_metadata.json
  - results/propranolol/tables/mopac_quantum_summary.csv, mopac_atomic_charges.csv
  - logs/mopac_run.log
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import platform
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from project_paths import PROJECT, require_modules, executable

require_modules('rdkit')
from rdkit import Chem, rdBase
from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors


FINAL = PROJECT
RES = FINAL / "results" / "propranolol"
RAW_MOPAC = RES / "raw" / "mopac"
TABLES = RES / "tables"
LOGS = FINAL / "logs"

MOLECULES = [
    ("propranolol", "프로프라놀롤", "최종 목표 물질", "CC(C)NCC(O)COc1cccc2ccccc12"),
    ("1_naphthol", "1-나프톨", "1단계 출발물질", "Oc1cccc2ccccc12"),
    ("epichlorohydrin", "에피클로로히드린", "1단계 출발물질", "ClCC1CO1"),
    ("1_naphthyl_glycidyl_ether", "1-나프틸 글리시딜 에터", "중간 생성물", "c1ccc2c(OCC3CO3)cccc2c1"),
    ("isopropylamine", "이소프로필아민", "2단계 출발물질", "CC(C)N"),
]


def find_mopac_exe() -> str:
    return executable("mopac", "mopac")


def generate_best_3d_conformer(smiles: str, n_confs: int = 20, seed: int = 42) -> tuple[Chem.Mol, int, dict]:
    base_mol = Chem.MolFromSmiles(smiles)
    if base_mol is None:
        raise ValueError(f"Invalid SMILES: {smiles}")
    canon_smiles = Chem.MolToSmiles(base_mol, canonical=True)
    input_chiral = Chem.FindMolChiralCenters(base_mol, includeUnassigned=True)

    mol_h = Chem.AddHs(base_mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    cids = list(AllChem.EmbedMultipleConfs(mol_h, numConfs=n_confs, params=params))
    if not cids:
        raise RuntimeError(f"ETKDGv3 failed to embed 3D conformers for {smiles}")

    mmff_props = AllChem.MMFFGetMoleculeProperties(mol_h, mmffVariant="MMFF94")
    if mmff_props is None:
        raise RuntimeError(f"MMFF94 parameters unavailable for {smiles}")

    res = AllChem.MMFFOptimizeMoleculeConfs(mol_h, maxIters=1000, mmffVariant="MMFF94")
    # res is list of (not_converged_flag, energy)
    energies = [(cid, float(e), int(flag == 0)) for cid, (flag, e) in zip(cids, res)]
    energies.sort(key=lambda x: x[1])
    best_cid, best_e, best_conv = energies[0]

    # Assign 3D stereochemistry on the chosen conformer to record exact enantiomer optimized
    Chem.AssignStereochemistryFrom3D(mol_h, confId=best_cid)
    chiral_3d = Chem.FindMolChiralCenters(mol_h, includeUnassigned=True)

    info = {
        "canonical_smiles": canon_smiles,
        "formula": rdMolDescriptors.CalcMolFormula(base_mol),
        "molecular_weight": round(Descriptors.MolWt(base_mol), 4),
        "formal_charge": Chem.GetFormalCharge(base_mol),
        "protonation_state": "중성 기체상 (neutral, formal charge = 0, closed-shell singlet)",
        "num_atoms_with_h": mol_h.GetNumAtoms(),
        "input_chiral_centers": [{"atom_idx": i, "label": l} for i, l in input_chiral],
        "selected_3d_chiral_centers": [{"atom_idx": i, "label": l} for i, l in chiral_3d],
        "conformer_protocol": f"RDKit ETKDGv3 (n={n_confs}, seed={seed}) -> MMFF94 (maxIters=1000) -> lowest energy selected",
        "num_conformers_generated": len(cids),
        "selected_conformer_id": int(best_cid),
        "mmff94_selected_energy_kcal_mol": round(best_e, 4),
        "mmff94_max_energy_kcal_mol": round(energies[-1][1], 4),
        "mmff94_converged": bool(best_conv),
    }
    return mol_h, best_cid, info


def write_mop_and_init_xyz(mol_h: Chem.Mol, conf_id: int, mol_id: str, name_ko: str, keywords: str, outdir: Path) -> tuple[Path, Path]:
    conf = mol_h.GetConformer(conf_id)
    mop_path = outdir / f"{mol_id}.mop"
    xyz_path = outdir / f"{mol_id}_init.xyz"

    mop_lines = [
        keywords,
        f"{mol_id} ({name_ko}) | RDKit ETKDGv3+MMFF94 lowest-energy conformer | neutral gas-phase",
        "",
    ]
    xyz_lines = [str(mol_h.GetNumAtoms()), f"{mol_id} initial RDKit MMFF94 geometry"]
    for atom in mol_h.GetAtoms():
        idx = atom.GetIdx()
        pos = conf.GetAtomPosition(idx)
        sym = atom.GetSymbol()
        mop_lines.append(f"{sym:<2s} {pos.x:13.8f} 1 {pos.y:13.8f} 1 {pos.z:13.8f} 1")
        xyz_lines.append(f"{sym:<2s} {pos.x:13.8f} {pos.y:13.8f} {pos.z:13.8f}")

    mop_path.write_text("\n".join(mop_lines) + "\n", encoding="utf-8")
    xyz_path.write_text("\n".join(xyz_lines) + "\n", encoding="utf-8")
    return mop_path, xyz_path


def parse_mopac_out(out_path: Path) -> dict:
    txt = out_path.read_text(encoding="utf-8", errors="replace")
    lines = txt.splitlines()

    def search_float(pattern: str, group: int = 1) -> float | None:
        m = re.search(pattern, txt)
        return float(m.group(group)) if m else None

    hof_kcal = search_float(r"FINAL HEAT OF FORMATION\s*=\s*([-\d.]+)\s*KCAL/MOL")
    hof_kj = search_float(r"KCAL/MOL\s*=\s*([-\d.]+)\s*KJ/MOL")
    grad_norm = search_float(r"GRADIENT NORM\s*=\s*([-\d.]+)")
    ip_ev = search_float(r"IONIZATION POTENTIAL\s*=\s*([-\d.]+)\s*EV")
    cosmo_area = search_float(r"COSMO AREA\s*=\s*([-\d.]+)\s*SQUARE ANGSTROMS")
    cosmo_vol = search_float(r"COSMO VOLUME\s*=\s*([-\d.]+)\s*CUBIC ANGSTROMS")
    filled_levels = search_float(r"NO\. OF FILLED LEVELS\s*=\s*(\d+)")
    scf_calcs = search_float(r"SCF CALCULATIONS\s*=\s*(\d+)")
    wall_time = search_float(r"WALL-CLOCK TIME\s*=\s*([-\d.]+)\s*SECONDS")
    total_job_time = search_float(r"TOTAL JOB TIME:\s*([-\d.]+)\s*SECONDS")

    homo_ev, lumo_ev = None, None
    m_hl = re.search(r"HOMO LUMO ENERGIES \(EV\)\s*=\s*([-\d.]+)\s+([-\d.]+)", txt)
    if m_hl:
        homo_ev = float(m_hl.group(1))
        lumo_ev = float(m_hl.group(2))
    gap_ev = round(lumo_ev - homo_ev, 4) if (homo_ev is not None and lumo_ev is not None) else None

    # Convergence flags
    geom_opt_ok = "GEOMETRY OPTIMISED" in txt or "GRADIENT =" in txt
    scf_ok = "SCF FIELD WAS ACHIEVED" in txt
    job_ended_ok = "JOB ENDED NORMALLY" in txt

    # Dipole moment (SUM row under DIPOLE X Y Z TOTAL)
    dipole_total, dipole_vec = None, None
    m_dip = re.search(
        r"DIPOLE\s+X\s+Y\s+Z\s+TOTAL.*?SUM\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)",
        txt,
        flags=re.S,
    )
    if m_dip:
        dipole_vec = [float(m_dip.group(1)), float(m_dip.group(2)), float(m_dip.group(3))]
        dipole_total = float(m_dip.group(4))

    # Optimized Cartesian coordinates (second CARTESIAN COORDINATES block, after FINAL HEAT OF FORMATION)
    opt_coords = []
    final_idx = txt.find("FINAL HEAT OF FORMATION")
    if final_idx != -1:
        sub_lines = txt[final_idx:].splitlines()
        in_cart = False
        for ln in sub_lines:
            if "CARTESIAN COORDINATES" in ln:
                in_cart = True
                continue
            if in_cart:
                m_c = re.match(r"^\s*(\d+)\s+([A-Za-z]{1,2})\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*$", ln)
                if m_c:
                    opt_coords.append(
                        {
                            "atom_no": int(m_c.group(1)),
                            "element": m_c.group(2),
                            "x": float(m_c.group(3)),
                            "y": float(m_c.group(4)),
                            "z": float(m_c.group(5)),
                        }
                    )
                elif opt_coords and ln.strip() == "":
                    break

    # Net atomic charges
    charges = []
    in_chg = False
    for ln in lines:
        if "NET ATOMIC CHARGES AND DIPOLE CONTRIBUTIONS" in ln:
            in_chg = True
            continue
        if in_chg:
            if ln.strip().startswith("DIPOLE"):
                break
            m_q = re.match(r"^\s*(\d+)\s+([A-Za-z]{1,2})(?:\([^)]*\))?\s+([-\d.]+)\s+([-\d.]+)", ln)
            if m_q:
                charges.append(
                    {
                        "atom_no": int(m_q.group(1)),
                        "element": m_q.group(2),
                        "net_charge": float(m_q.group(3)),
                        "num_electrons": float(m_q.group(4)),
                    }
                )

    return {
        "converged_geometry": geom_opt_ok,
        "converged_scf": scf_ok,
        "job_ended_normally": job_ended_ok,
        "heat_of_formation_kcal_mol": hof_kcal,
        "heat_of_formation_kj_mol": hof_kj,
        "homo_ev": homo_ev,
        "lumo_ev": lumo_ev,
        "homo_lumo_gap_ev": gap_ev,
        "ionization_potential_ev": ip_ev,
        "filled_levels": int(filled_levels) if filled_levels is not None else None,
        "dipole_debye": dipole_total,
        "dipole_vector_debye": dipole_vec,
        "gradient_norm": grad_norm,
        "cosmo_area_a2": cosmo_area,
        "cosmo_volume_a3": cosmo_vol,
        "scf_calculations": int(scf_calcs) if scf_calcs is not None else None,
        "wall_clock_seconds": wall_time,
        "total_job_seconds": total_job_time,
        "num_atoms_parsed": len(opt_coords),
        "charge_sum": round(sum(c["net_charge"] for c in charges), 6) if charges else None,
        "min_charge": min(charges, key=lambda c: c["net_charge"]) if charges else None,
        "max_charge": max(charges, key=lambda c: c["net_charge"]) if charges else None,
        "optimized_coordinates": opt_coords,
        "atomic_charges": charges,
    }


def write_opt_xyz(coords: list[dict], mol_id: str, outdir: Path) -> Path:
    p = outdir / f"{mol_id}_opt.xyz"
    lines = [str(len(coords)), f"{mol_id} MOPAC 23.2.5 PM7 PRECISE optimized geometry (Angstroms)"]
    for c in coords:
        lines.append(f"{c['element']:<2s} {c['x']:13.8f} {c['y']:13.8f} {c['z']:13.8f}")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def main() -> int:
    RAW_MOPAC.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)

    mopac_exe = find_mopac_exe()
    mopac_ver = subprocess.check_output([mopac_exe, "--version"], text=True, stderr=subprocess.STDOUT).strip()
    keywords = "PM7 PRECISE CHARGE=0 SINGLET GRAPHF"

    print(f"[INFO] MOPAC executable: {mopac_exe}")
    print(f"[INFO] MOPAC version   : {mopac_ver}")
    print(f"[INFO] Keywords        : {keywords}")

    results = []
    summary_csv_rows = []
    charge_csv_rows = []
    t_all = time.perf_counter()

    for mol_id, name_ko, role_ko, smiles in MOLECULES:
        print(f"\n[MOLECULE] {mol_id} ({name_ko}) | SMILES={smiles}")
        mol_h, best_cid, rd_info = generate_best_3d_conformer(smiles, n_confs=20, seed=42)
        mop_path, init_xyz = write_mop_and_init_xyz(mol_h, best_cid, mol_id, name_ko, keywords, RAW_MOPAC)

        cmd = [mopac_exe, str(mop_path)]
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, cwd=str(RAW_MOPAC), text=True, capture_output=True, check=False)
        elapsed = round(time.perf_counter() - t0, 4)

        out_path = RAW_MOPAC / f"{mol_id}.out"
        arc_path = RAW_MOPAC / f"{mol_id}.arc"
        mgf_path = RAW_MOPAC / f"{mol_id}.mgf"

        if proc.returncode != 0 or not out_path.exists():
            raise RuntimeError(f"MOPAC failed for {mol_id} (rc={proc.returncode}): {proc.stderr}")

        parsed = parse_mopac_out(out_path)
        opt_xyz = write_opt_xyz(parsed["optimized_coordinates"], mol_id, RAW_MOPAC)

        print(
            f"  [OK] {elapsed}s | converged={parsed['job_ended_normally']} (grad={parsed['gradient_norm']}) | "
            f"HoF={parsed['heat_of_formation_kcal_mol']} kcal/mol | "
            f"HOMO={parsed['homo_ev']} eV | LUMO={parsed['lumo_ev']} eV | "
            f"Gap={parsed['homo_lumo_gap_ev']} eV | Dipole={parsed['dipole_debye']} D"
        )

        rec = {
            "mol_id": mol_id,
            "name_ko": name_ko,
            "role_in_route": role_ko,
            "smiles_input": smiles,
            "rdkit_3d_init": rd_info,
            "mopac_keywords": keywords,
            "command": cmd,
            "exit_code": proc.returncode,
            "subprocess_elapsed_seconds": elapsed,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "files": {
                "mop": str(mop_path),
                "out": str(out_path),
                "arc": str(arc_path) if arc_path.exists() else None,
                "mgf": str(mgf_path) if mgf_path.exists() else None,
                "init_xyz": str(init_xyz),
                "opt_xyz": str(opt_xyz),
            },
            "results": parsed,
        }
        results.append(rec)

        chiral_str = (
            ", ".join(f"C{c['atom_idx']}({c['label']})" for c in rd_info["selected_3d_chiral_centers"])
            if rd_info["selected_3d_chiral_centers"]
            else "비카이랄"
        )
        summary_csv_rows.append(
            {
                "mol_id": mol_id,
                "name_ko": name_ko,
                "role_in_route": role_ko,
                "smiles": rd_info["canonical_smiles"],
                "formula": rd_info["formula"],
                "mw_g_mol": rd_info["molecular_weight"],
                "formal_charge": rd_info["formal_charge"],
                "optimized_3d_stereochem": chiral_str,
                "method": "PM7 PRECISE (gas-phase neutral singlet)",
                "converged": parsed["job_ended_normally"] and parsed["converged_scf"],
                "gradient_norm": parsed["gradient_norm"],
                "heat_of_formation_kcal_mol": parsed["heat_of_formation_kcal_mol"],
                "heat_of_formation_kj_mol": parsed["heat_of_formation_kj_mol"],
                "homo_ev": parsed["homo_ev"],
                "lumo_ev": parsed["lumo_ev"],
                "homo_lumo_gap_ev": parsed["homo_lumo_gap_ev"],
                "dipole_debye": parsed["dipole_debye"],
                "cosmo_area_a2": parsed["cosmo_area_a2"],
                "cosmo_volume_a3": parsed["cosmo_volume_a3"],
                "min_charge_atom": f"{parsed['min_charge']['element']}{parsed['min_charge']['atom_no']} ({parsed['min_charge']['net_charge']:+.4f})" if parsed["min_charge"] else "N/A",
                "max_charge_atom": f"{parsed['max_charge']['element']}{parsed['max_charge']['atom_no']} ({parsed['max_charge']['net_charge']:+.4f})" if parsed["max_charge"] else "N/A",
                "job_time_seconds": parsed["total_job_seconds"],
            }
        )

        for q in parsed["atomic_charges"]:
            charge_csv_rows.append(
                {
                    "mol_id": mol_id,
                    "name_ko": name_ko,
                    "atom_no": q["atom_no"],
                    "element": q["element"],
                    "net_atomic_charge_e": q["net_charge"],
                    "num_electrons": q["num_electrons"],
                }
            )

    total_elapsed = round(time.perf_counter() - t_all, 4)

    summary_json = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "mopac_version": mopac_ver,
        "mopac_executable": mopac_exe,
        "mopac_license": "Apache-2.0 (open-source openmopac/mopac via conda-forge)",
        "rdkit_version": rdBase.rdkitVersion,
        "calculation_keywords": keywords,
        "total_elapsed_seconds": total_elapsed,
        "molecules": results,
    }
    (RAW_MOPAC / "mopac_summary.json").write_text(
        json.dumps(summary_json, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    meta_json = {
        "executed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "rdkit_version": rdBase.rdkitVersion,
        "mopac_executable": mopac_exe,
        "mopac_version": mopac_ver,
        "mopac_license": "Apache-2.0",
        "keywords": keywords,
        "total_elapsed_seconds": total_elapsed,
        "molecules_count": len(results),
        "all_converged": all(r["results"]["job_ended_normally"] and r["results"]["converged_scf"] for r in results),
    }
    (RAW_MOPAC / "mopac_execution_metadata.json").write_text(
        json.dumps(meta_json, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    with (TABLES / "mopac_quantum_summary.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_csv_rows[0].keys()))
        w.writeheader()
        w.writerows(summary_csv_rows)

    with (TABLES / "mopac_atomic_charges.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(charge_csv_rows[0].keys()))
        w.writeheader()
        w.writerows(charge_csv_rows)

    print(f"\n[DONE] All 5 MOPAC PM7 calculations finished in {total_elapsed}s!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
