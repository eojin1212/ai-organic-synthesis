#!/usr/bin/env python
"""Verify the 5 propranolol synthesis route molecules with RDKit and prepare EPI Suite inputs.

Reads exact SMILES from existing MOPAC summary & route reactions (WITHOUT modifying any previous results),
verifies formula, molecular weight, neutral charge state (non-salt free base), stereochemistry flag,
and InChIKey via RDKit, and generates:
  - final-project/results/propranolol/tables/episuite_input_molecules.csv
  - final-project/results/propranolol/raw/episuite/episuite_batch_input.txt
  - final-project/results/propranolol/raw/episuite/episuite_env_check.json

Does NOT fabricate or populate any uncomputed EPI Suite BP/MP values.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import platform
import shlex
import sys
from pathlib import Path
from project_paths import PROJECT, saved

from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, rdMolDescriptors


FINAL = PROJECT
RES = FINAL / "results" / "propranolol"
RAW_MOPAC = RES / "raw" / "mopac"
RAW_EPI = RES / "raw" / "episuite"
TABLES = RES / "tables"

# Reference CAS numbers (matching neutral free-base / route species; verified against lecture slide 33
# and explicitly noting propranolol free base 525-66-6 vs HCl salt 318-98-9).
# These are search-aid identifiers only — actual EPI Suite lookup must confirm SMILES/structure match!
REFERENCE_META = {
    "propranolol": {
        "english_name": "Propranolol (free base)",
        "cas_ref_neutral": "525-66-6",
        "salt_warning": "중성 자유염기(525-66-6) 대상; 프로프라놀롤 염산염(Propranolol HCl, CAS 318-98-9) 물성과 절대 혼용 금지",
        "route_step_usage": "2단계 생성물 (최종 목표 물질)",
        "askcos_temp_compare_C": "2단계 ASKCOS 1~3순위: 56.46 / 45.73 / 56.75 °C",
    },
    "1_naphthol": {
        "english_name": "1-Naphthol",
        "cas_ref_neutral": "90-15-3",
        "salt_warning": "중성 페놀 형태(90-15-3); 반응 중 염기 조건에서 생성되는 나프톡사이드 염과 구분 필요",
        "route_step_usage": "1단계 출발물질",
        "askcos_temp_compare_C": "1단계 ASKCOS 1~3순위: 17.40 / 18.13 / 38.92 °C",
    },
    "epichlorohydrin": {
        "english_name": "Epichlorohydrin",
        "cas_ref_neutral": "106-89-8",
        "salt_warning": "중성 분자(106-89-8); 입력 SMILES는 입체 미지정(라세미체 기준 물성 확인 필요)",
        "route_step_usage": "1단계 출발물질",
        "askcos_temp_compare_C": "1단계 ASKCOS 1~3순위: 17.40 / 18.13 / 38.92 °C",
    },
    "1_naphthyl_glycidyl_ether": {
        "english_name": "1-Naphthyl glycidyl ether",
        "cas_ref_neutral": "2461-42-9",
        "salt_warning": "중성 에터/에폭사이드(2461-42-9); 고비점 물질로 실험 끓는점이 감압 조건이거나 열분해 가능성이 있는지 확인 필요",
        "route_step_usage": "1단계 생성물 / 2단계 출발물질 (중간체)",
        "askcos_temp_compare_C": "1단계(17.40~38.92 °C) & 2단계(45.73~56.75 °C)",
    },
    "isopropylamine": {
        "english_name": "Isopropylamine",
        "cas_ref_neutral": "75-31-0",
        "salt_warning": "중성 자유염기 아민(75-31-0); 염산염(Isopropylamine HCl)과 혼용 금지, 저비점 휘발성 주의",
        "route_step_usage": "2단계 출발물질",
        "askcos_temp_compare_C": "2단계 ASKCOS 1~3순위: 56.46 / 45.73 / 56.75 °C",
    },
}


def main() -> int:
    RAW_EPI.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    mopac_summary = json.loads(saved(RAW_MOPAC / "mopac_summary.json").read_text(encoding="utf-8"))
    route_rxns = json.loads((RES / "raw" / "route_reactions.json").read_text(encoding="utf-8"))

    # Collect canonical SMILES from route_reactions.json for cross-verification
    route_smiles_set: set[str] = set()
    for step in route_rxns.get("steps", []):
        rxn = step.get("reaction_smiles", "")
        if ">>" in rxn:
            lhs, rhs = rxn.split(">>")
            for part in lhs.split(".") + rhs.split("."):
                m = Chem.MolFromSmiles(part.strip())
                if m is not None:
                    route_smiles_set.add(Chem.MolToSmiles(m, canonical=True, isomericSmiles=False))

    rows = []
    batch_lines = []

    for rec in mopac_summary["molecules"]:
        mol_id = rec["mol_id"]
        name_ko = rec["name_ko"]
        smiles_in = rec["smiles_input"]
        mopac_formula = rec["rdkit_3d_init"]["formula"]
        mopac_mw = rec["rdkit_3d_init"]["molecular_weight"]

        mol = Chem.MolFromSmiles(smiles_in)
        assert mol is not None, f"Invalid SMILES for {mol_id}: {smiles_in}"

        canon_smi = Chem.MolToSmiles(mol, canonical=True, isomericSmiles=True)
        canon_no_stereo = Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False)
        formula = rdMolDescriptors.CalcMolFormula(mol)
        mw = round(Descriptors.MolWt(mol), 3)
        formal_charge = Chem.GetFormalCharge(mol)
        num_frags = len(Chem.GetMolFrags(mol))
        is_neutral_non_salt = (formal_charge == 0) and (num_frags == 1)
        chiral_potential = Chem.FindMolChiralCenters(mol, includeUnassigned=True)
        stereo_status = (
            f"카이랄 중심 {len(chiral_potential)}개 (입력 SMILES 입체 미지정)"
            if chiral_potential
            else "비카이랄"
        )
        inchikey = Chem.MolToInchiKey(mol)
        matches_route = canon_no_stereo in route_smiles_set
        matches_mopac_formula = formula == mopac_formula

        meta = REFERENCE_META[mol_id]
        row = {
            "mol_id": mol_id,
            "name_ko": name_ko,
            "english_name": meta["english_name"],
            "cas_ref_neutral": meta["cas_ref_neutral"],
            "smiles_input": smiles_in,
            "canonical_smiles": canon_smi,
            "rdkit_valid": True,
            "formula": formula,
            "formula_matches_mopac": matches_mopac_formula,
            "mw_g_mol": mw,
            "mopac_mw_g_mol": mopac_mw,
            "formal_charge": formal_charge,
            "num_fragments": num_frags,
            "is_neutral_non_salt": is_neutral_non_salt,
            "stereochemistry_input": stereo_status,
            "inchikey": inchikey,
            "matches_route_reactions_json": matches_route,
            "route_step_usage": meta["route_step_usage"],
            "askcos_temp_compare_C": meta["askcos_temp_compare_C"],
            "salt_and_condition_caution": meta["salt_warning"],
            "episuite_execution_status": "미실행 (로컬 EPI Suite 미설치; 웹 베타 또는 설치 후 실행 대기)",
        }
        rows.append(row)
        # Standard EPI Suite v4.11 batch format: SMILES<space>NAME
        batch_lines.append(f"{canon_smi} {mol_id}")

        print(
            f"[OK] {mol_id:27s} | formula={formula:10s} | MW={mw:7.3f} | "
            f"charge={formal_charge} frags={num_frags} | route_match={matches_route} | CAS_ref={meta['cas_ref_neutral']}"
        )

    csv_path = TABLES / "episuite_input_molecules.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    batch_path = RAW_EPI / "episuite_batch_input.txt"
    batch_path.write_text("\n".join(batch_lines) + "\n", encoding="utf-8")

    env_check = {
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_version": platform.python_version(),
        "rdkit_version": rdBase.rdkitVersion,
        "local_episuite_installed": False,
        "local_check_summary": {
            "checked_paths": [
                "<system-drive>/EPISuite*",
                "<system-drive>/EPI*",
                "<ProgramFiles>/EPI*",
                "<ProgramFiles-x86>/EPI*",
                "<ProgramFiles>/EPA*",
                "<ProgramFiles-x86>/EPA*",
                "Windows Uninstall Registry (HKLM/WOW6432Node/HKCU)",
                "Start Menu Programs",
                "System PATH",
                "Downloads folder",
            ],
            "found_installations": [],
        },
        "official_epa_sources": {
            "epa_overview_page": "https://www.epa.gov/tsca-screening-tools/epi-suitetm-estimation-program-interface",
            "desktop_v411_download_page": "https://www.epa.gov/tsca-screening-tools/download-epi-suitetm-estimation-program-interface-v411",
            "desktop_v411_installer_filename": "EPI411.exe",
            "web_beta_v1_url": "https://episuite.dev/EpiWebSuite/#/",
            "license_and_cost": "US EPA Public Domain (무료, 유료 라이선스 불필요)",
            "windows_compatibility_note": "EPA 공식 안내에 따르면 구버전 Windows 설치판(v4.11)은 최신 Windows 10/11에서 실행/호환성 오류가 발생할 수 있으며, 이 경우 공식 웹 앱(EPI Suite BETA v1.0, episuite.dev) 사용을 권장함.",
        },
        "lecture_materials_checked": [
            "w3-1_environmental_fate_epa_suite_exercise.pptx (slides 13-16: MPBPWIN 끓는점 추정값 vs 실험값, WSKOWWIN/WATERNT 물용해도)",
            "w13_수율과_반응조건_코딩에이전트_활용_실습용.pptx (slides 32-33: 4.2 EPI Suite로 보는 물질의 상태, episuite.dev 웹 베타로 MP/BP 조회 후 ASKCOS 온도와 비교)",
        ],
        "episuite_execution_status": "NOT_YET_EXECUTED",
        "note": "실제 EPI Suite 조회/계산을 아직 수행하지 않았으므로 어떠한 BP/MP 물성 수치도 생성하거나 교수님 슬라이드 예시값을 복사하지 않았음.",
        "verified_molecules": rows,
    }
    env_json_path = RAW_EPI / "episuite_env_check.json"
    env_json_path.write_text(json.dumps(env_check, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n[SAVED] {csv_path}")
    print(f"[SAVED] {batch_path}")
    print(f"[SAVED] {env_json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
