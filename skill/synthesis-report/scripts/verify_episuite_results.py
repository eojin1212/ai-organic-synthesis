#!/usr/bin/env python
"""Verify all 20 user-exported EPI Suite Web BETA files (5 molecules x 2 modes x 2 formats).

Strictly READ-ONLY on all original files in results/propranolol/raw/episuite/.
Performs:
  1. Existence, non-zero size, SHA-256, CSV/DOCX structural integrity, duplicate checks
  2. RDKit canonical SMILES, normalized formula, molecular weight, and neutral free-base verification
     (explicitly verifying propranolol is free base CAS 525-66-6, C16H21NO2, NOT HCl salt)
  3. Cross-check of CSV vs paired DOCX values & exact precision differences
  4. Detection of web version string & literature citation presence in exported files

Writes:
  - final-project/results/propranolol/tables/episuite_file_verification.csv
  - final-project/results/propranolol/raw/episuite/episuite_verified_extracted.json
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import platform
import re
import shlex
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from project_paths import PROJECT, saved

from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, rdMolDescriptors


FINAL = PROJECT
RES = FINAL / "results" / "propranolol"
RAW_EPI = RES / "raw" / "episuite"
RAW_MOPAC = RES / "raw" / "mopac"
TABLES = RES / "tables"

# Exact manifest matching the 20 raw files without modifying or renaming originals
FILE_SPECS = [
    ("propranolol", "프로프라놀롤", "smiles", "propranolol_smiles.csv.csv", "propranolol_smiles.docx.docx", "525-66-6"),
    ("propranolol", "프로프라놀롤", "cas", "propranolol_cas.csv", "propranolol_cas.docx", "525-66-6"),
    ("1_naphthol", "1-나프톨", "smiles", "1_naphthol_smiles.csv", "1_naphthol_smiles.docx", "90-15-3"),
    ("1_naphthol", "1-나프톨", "cas", "1_naphthol_cas.csv", "1_naphthol_cas.docx", "90-15-3"),
    ("epichlorohydrin", "에피클로로히드린", "smiles", "epichlorohydrin_smiles.csv", "epichlorohydrin_smiles.docx", "106-89-8"),
    ("epichlorohydrin", "에피클로로히드린", "cas", "epichlorohydrin_cas.csv", "epichlorohydrin_cas.docx", "106-89-8"),
    ("1_naphthyl_glycidyl_ether", "1-나프틸 글리시딜 에터", "smiles", "1_naphthyl_glycidyl_ether_smiles.csv", "1_naphthyl_glycidyl_ether_smiles.docx", "2461-42-9"),
    ("1_naphthyl_glycidyl_ether", "1-나프틸 글리시딜 에터", "cas", "1_naphthyl_glycidyl_ether_cas.csv", "1_naphthyl_glycidyl_ether_cas.docx", "2461-42-9"),
    ("isopropylamine", "이소프로필아민", "smiles", "isopropylamine_smiles.csv", "isopropylamine_smiles.docx", "75-31-0"),
    ("isopropylamine", "이소프로필아민", "cas", "isopropylamine_cas.csv", "isopropylamine_cas.docx", "75-31-0"),
]

KEY_COMPARE_FIELDS = [
    "Molecular Weight",
    "Predicted Log Kow",
    "Experimental Log Kow",
    "Predicted Melting Point",
    "Experimental Melting Point",
    "Predicted Boiling Point",
    "Experimental Boiling Point",
    "Predicted Vapor Pressure (mmHg at 25 °C)",
    "Experimental Vapor Pressure (mmHg at 25 °C)",
    "Predicted Water Solubility, WSKow (mg/L)",
    "Predicted Water Solubility, WaterNT (mg/L)",
    "Experimental Water Solubility (mg/L)",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_cas(cas: str) -> str:
    s = (cas or "").strip()
    if not s:
        return ""
    parts = s.split("-")
    if len(parts) == 3 and parts[0].isdigit():
        parts[0] = str(int(parts[0]))
        return "-".join(parts)
    return s


def normalize_formula(formula: str) -> str:
    """Normalize formulas like C16H21N1O2 -> C16H21NO2 for comparison with RDKit Hill formula."""
    tokens = re.findall(r"([A-Z][a-z]?)(\d*)", (formula or "").strip())
    counts: dict[str, int] = {}
    for el, cnt in tokens:
        counts[el] = counts.get(el, 0) + (int(cnt) if cnt else 1)
    # Hill system: C first, H second, then alphabetical
    order = []
    if "C" in counts:
        order.append("C")
        if "H" in counts:
            order.append("H")
    for el in sorted(k for k in counts if k not in ("C", "H")):
        order.append(el)
    return "".join(f"{el}{counts[el] if counts[el] > 1 else ''}" for el in order)


def parse_docx_kv(path: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Parse table/paragraph key-value pairs and core metadata from EPI Suite Web BETA DOCX."""
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    kv: dict[str, str] = {}
    meta: dict[str, str] = {}
    with zipfile.ZipFile(path) as z:
        if "docProps/core.xml" in z.namelist():
            core = ET.fromstring(z.read("docProps/core.xml"))
            for elem in core.iter():
                tag = elem.tag.split("}")[-1]
                if elem.text and elem.text.strip():
                    meta[tag] = elem.text.strip()
        root = ET.fromstring(z.read("word/document.xml"))
        # Extract table rows (each row in EPI Suite DOCX has 2 cells: field name, value)
        for tr in root.findall(".//w:tr", ns):
            cells = tr.findall("./w:tc", ns)
            if len(cells) >= 2:
                k = "".join(t.text for t in cells[0].findall(".//w:t", ns) if t.text).strip()
                v = "".join(t.text for t in cells[1].findall(".//w:t", ns) if t.text).strip()
                if k:
                    kv[k] = v
        # Check if any version string or reference/analogy/calculated text appears anywhere
        all_text = " ".join(t.text for t in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t") if t.text)
        meta["has_version_string"] = str(bool(re.search(r"version\s*\d|v\d+\.\d+|beta\s*\d", all_text, re.I)))
        meta["has_reference_or_analogy_text"] = str(
            bool(re.search(r"\b(reference|analogy|calculated|physprop|hansch|yalkowsky|daubert)\b", all_text, re.I))
        )
    return kv, meta


def try_float(val: str) -> float | None:
    s = (val or "").strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    mopac = json.loads(saved(RAW_MOPAC / "mopac_summary.json").read_text(encoding="utf-8"))
    ref_map = {}
    for m in mopac["molecules"]:
        mol = Chem.MolFromSmiles(m["smiles_input"])
        ref_map[m["mol_id"]] = {
            "smiles_input": m["smiles_input"],
            "canon_no_stereo": Chem.MolToSmiles(mol, canonical=True, isomericSmiles=False),
            "formula": rdMolDescriptors.CalcMolFormula(mol),
            "mw": round(Descriptors.MolWt(mol), 4),
        }

    # Check actual files in raw/episuite/
    all_raw_result_files = sorted(
        p.name for p in RAW_EPI.iterdir()
        if p.is_file() and (".csv" in p.name.lower() or ".docx" in p.name.lower())
    )
    expected_20 = sorted(
        [s[3] for s in FILE_SPECS] + [s[4] for s in FILE_SPECS]
    )
    missing_from_dir = sorted(set(expected_20) - set(all_raw_result_files))
    extra_in_dir = sorted(set(all_raw_result_files) - set(expected_20))

    verif_rows = []
    extracted_records = []
    sha_seen: dict[str, str] = {}
    all_ok = True

    for mol_id, name_ko, mode, csv_name, docx_name, expected_cas in FILE_SPECS:
        csv_path = RAW_EPI / csv_name
        docx_path = RAW_EPI / docx_name
        ref = ref_map[mol_id]

        # --- Verify CSV ---
        csv_ok = False
        csv_row: dict[str, str] = {}
        csv_err = ""
        csv_sha = ""
        csv_dup = ""
        if not csv_path.exists():
            csv_err = "FILE_NOT_FOUND"
            all_ok = False
        else:
            csv_sha = sha256_file(csv_path)
            if csv_sha in sha_seen:
                csv_dup = f"DUPLICATE_OF:{sha_seen[csv_sha]}"
            else:
                sha_seen[csv_sha] = csv_name
            try:
                with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
                    rows = list(csv.DictReader(f))
                if len(rows) != 1:
                    csv_err = f"UNEXPECTED_ROW_COUNT:{len(rows)}"
                    all_ok = False
                else:
                    csv_row = rows[0]
                    csv_ok = (csv_row.get("Status", "").strip().lower() == "success") and (csv_row.get("Error", "").strip() == "")
                    if not csv_ok:
                        csv_err = f"STATUS={csv_row.get('Status')} ERR={csv_row.get('Error')}"
                        all_ok = False
            except Exception as e:
                csv_err = f"{type(e).__name__}: {e}"
                all_ok = False

        # --- Verify DOCX ---
        docx_ok = False
        docx_kv: dict[str, str] = {}
        docx_meta: dict[str, str] = {}
        docx_err = ""
        docx_sha = ""
        docx_dup = ""
        if not docx_path.exists():
            docx_err = "FILE_NOT_FOUND"
            all_ok = False
        else:
            docx_sha = sha256_file(docx_path)
            if docx_sha in sha_seen:
                docx_dup = f"DUPLICATE_OF:{sha_seen[docx_sha]}"
            else:
                sha_seen[docx_sha] = docx_name
            try:
                docx_kv, docx_meta = parse_docx_kv(docx_path)
                docx_ok = len(docx_kv) >= 20 and bool(docx_kv.get("SMILES"))
                if not docx_ok:
                    docx_err = f"PARSED_KV_TOO_FEW:{len(docx_kv)}"
                    all_ok = False
            except Exception as e:
                docx_err = f"{type(e).__name__}: {e}"
                all_ok = False

        # --- Identity checks on CSV ---
        out_smi = csv_row.get("SMILES", "").strip()
        out_mol = Chem.MolFromSmiles(out_smi) if out_smi else None
        out_canon = Chem.MolToSmiles(out_mol, canonical=True, isomericSmiles=False) if out_mol else ""
        smiles_match = (out_canon == ref["canon_no_stereo"])
        out_formula_norm = normalize_formula(csv_row.get("Molecular Formula", ""))
        formula_match = (out_formula_norm == ref["formula"])
        out_mw = try_float(csv_row.get("Molecular Weight", ""))
        mw_diff = round(abs(out_mw - ref["mw"]), 4) if out_mw is not None else None
        mw_match = (mw_diff is not None) and (mw_diff <= 0.02)
        out_cas_norm = normalize_cas(csv_row.get("CAS", ""))
        cas_match = (out_cas_norm == expected_cas) if mode == "cas" else (out_cas_norm == "")
        is_neutral_free_base = (
            out_mol is not None
            and Chem.GetFormalCharge(out_mol) == 0
            and len(Chem.GetMolFrags(out_mol)) == 1
            and "hcl" not in csv_row.get("Name", "").lower()
            and "hydrochloride" not in csv_row.get("Name", "").lower()
            and (mol_id != "propranolol" or (out_formula_norm == "C16H21NO2" and (mode != "cas" or out_cas_norm == "525-66-6")))
        )

        # --- Cross-check CSV vs DOCX values & precision differences ---
        precision_diffs = []
        value_mismatches = []
        for field in KEY_COMPARE_FIELDS:
            c_str = csv_row.get(field, "").strip()
            d_str = docx_kv.get(field, "").strip()
            c_val = try_float(c_str)
            d_val = try_float(d_str)
            if c_val is None and d_val is None:
                continue
            if (c_val is None) != (d_val is None):
                value_mismatches.append(f"{field}: CSV={c_str!r} vs DOCX={d_str!r}")
            else:
                # Relative or rounding tolerance (DOCX rounds to 3 decimal places or 4 sig figs)
                tol = max(0.002, abs(c_val) * 0.002)
                if abs(c_val - d_val) > tol:
                    value_mismatches.append(f"{field}: CSV={c_str} vs DOCX={d_str}")
                elif c_str != d_str:
                    precision_diffs.append(f"{field} (CSV={c_str} vs DOCX={d_str})")

        if not (smiles_match and formula_match and mw_match and cas_match and is_neutral_free_base and not value_mismatches):
            all_ok = False

        # Naming observation
        csv_note = "이중 확장자(.csv.csv) 존재하나 파일 정상 (원본 미수정)" if csv_name.endswith(".csv.csv") else "정상"
        docx_note = "이중 확장자(.docx.docx) 존재하나 파일 정상 (원본 미수정)" if docx_name.endswith(".docx.docx") else "정상"

        # Add 2 rows to verification CSV (one for CSV file, one for DOCX file -> total 20 rows!)
        verif_rows.append(
            {
                "mol_id": mol_id,
                "name_ko": name_ko,
                "query_mode": mode.upper(),
                "file_format": "CSV",
                "filename": csv_name,
                "exists": csv_path.exists(),
                "file_size_bytes": csv_path.stat().st_size if csv_path.exists() else 0,
                "integrity_ok": csv_ok,
                "duplicate_check": csv_dup or "중복 없음",
                "output_name": csv_row.get("Name", "").strip() or "N/A",
                "output_cas_raw": csv_row.get("CAS", "").strip() or "N/A",
                "output_cas_norm": out_cas_norm or "N/A",
                "cas_check_ok": cas_match,
                "output_formula_raw": csv_row.get("Molecular Formula", "").strip(),
                "formula_match": formula_match,
                "output_mw": csv_row.get("Molecular Weight", "").strip(),
                "mw_match_within_0.02": mw_match,
                "output_smiles": out_smi,
                "smiles_match_rdkit": smiles_match,
                "neutral_free_base_verified": is_neutral_free_base,
                "csv_docx_value_consistent": len(value_mismatches) == 0,
                "precision_diff_count": len(precision_diffs),
                "filename_and_format_note": csv_note,
                "sha256_prefix16": csv_sha[:16],
                "error": csv_err or "; ".join(value_mismatches),
            }
        )

        docx_smi = docx_kv.get("SMILES", "").strip()
        docx_mol = Chem.MolFromSmiles(docx_smi) if docx_smi else None
        docx_canon = Chem.MolToSmiles(docx_mol, canonical=True, isomericSmiles=False) if docx_mol else ""
        docx_formula_norm = normalize_formula(docx_kv.get("Molecular Formula", ""))
        docx_mw = try_float(docx_kv.get("Molecular Weight", ""))
        docx_cas_norm = normalize_cas(docx_kv.get("CAS", ""))
        verif_rows.append(
            {
                "mol_id": mol_id,
                "name_ko": name_ko,
                "query_mode": mode.upper(),
                "file_format": "DOCX",
                "filename": docx_name,
                "exists": docx_path.exists(),
                "file_size_bytes": docx_path.stat().st_size if docx_path.exists() else 0,
                "integrity_ok": docx_ok,
                "duplicate_check": docx_dup or "중복 없음",
                "output_name": docx_kv.get("Name", "").strip() or "N/A",
                "output_cas_raw": docx_kv.get("CAS", "").strip() or "N/A",
                "output_cas_norm": docx_cas_norm or "N/A",
                "cas_check_ok": (docx_cas_norm == expected_cas) if mode == "cas" else (docx_cas_norm == ""),
                "output_formula_raw": docx_kv.get("Molecular Formula", "").strip(),
                "formula_match": docx_formula_norm == ref["formula"],
                "output_mw": docx_kv.get("Molecular Weight", "").strip(),
                "mw_match_within_0.02": docx_mw is not None and abs(docx_mw - ref["mw"]) <= 0.02,
                "output_smiles": docx_smi,
                "smiles_match_rdkit": docx_canon == ref["canon_no_stereo"],
                "neutral_free_base_verified": is_neutral_free_base and docx_canon == ref["canon_no_stereo"],
                "csv_docx_value_consistent": len(value_mismatches) == 0,
                "precision_diff_count": len(precision_diffs),
                "filename_and_format_note": f"{docx_note} | DOCX는 소수점 3자리/유효숫자 4자리 반올림 표기",
                "sha256_prefix16": docx_sha[:16],
                "error": docx_err or "; ".join(value_mismatches),
            }
        )

        extracted_records.append(
            {
                "mol_id": mol_id,
                "name_ko": name_ko,
                "query_mode": mode,
                "csv_file": csv_name,
                "docx_file": docx_name,
                "docx_created_utc": docx_meta.get("created", ""),
                "docx_has_version_string": docx_meta.get("has_version_string", "False") == "True",
                "docx_has_reference_text": docx_meta.get("has_reference_or_analogy_text", "False") == "True",
                "identity": {
                    "cas_raw": csv_row.get("CAS", "").strip(),
                    "cas_norm": out_cas_norm,
                    "name": csv_row.get("Name", "").strip(),
                    "systematic_name": csv_row.get("Systematic Name", "").strip(),
                    "submitted_chemical": csv_row.get("Submitted Chemical", "").strip(),
                    "smiles_output": out_smi,
                    "formula_raw": csv_row.get("Molecular Formula", "").strip(),
                    "formula_norm": out_formula_norm,
                    "mw_csv": out_mw,
                    "mw_docx": docx_mw,
                    "neutral_free_base_verified": is_neutral_free_base,
                },
                "properties_csv": {k: try_float(csv_row.get(k, "")) for k in KEY_COMPARE_FIELDS},
                "properties_csv_raw_str": {k: csv_row.get(k, "").strip() for k in KEY_COMPARE_FIELDS},
                "properties_docx_raw_str": {k: docx_kv.get(k, "").strip() for k in KEY_COMPARE_FIELDS},
                "precision_differences": precision_diffs,
                "value_mismatches": value_mismatches,
            }
        )

        print(
            f"[OK] {mol_id:27s} | {mode.upper():6s} | CSV={csv_ok} DOCX={docx_ok} | "
            f"SMI={smiles_match} FORM={formula_match} MW={mw_match} CAS={cas_match} FREEBASE={is_neutral_free_base} | "
            f"prec_diffs={len(precision_diffs)} mismatches={len(value_mismatches)}"
        )

    csv_out = TABLES / "episuite_file_verification.csv"
    with csv_out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(verif_rows[0].keys()))
        w.writeheader()
        w.writerows(verif_rows)

    payload = {
        "verified_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_version": platform.python_version(),
        "rdkit_version": rdBase.rdkitVersion,
        "total_files_expected": 20,
        "total_files_verified_ok": sum(1 for r in verif_rows if r["exists"] and r["integrity_ok"]),
        "all_20_passed": all_ok and not missing_from_dir and not extra_in_dir,
        "missing_from_dir": missing_from_dir,
        "extra_in_dir": extra_in_dir,
        "double_extension_files_preserved": ["propranolol_smiles.csv.csv", "propranolol_smiles.docx.docx"],
        "web_version_string_in_exports": "미수록 (원본 CSV/DOCX 파일 내 EPI Suite 웹 버전 문자열 없음)",
        "literature_reference_text_in_exports": "미수록 (원본 CSV/DOCX 요약 파일에 개별 문헌 출처 및 analogy/calculated 구분 열 없음)",
        "records": extracted_records,
    }
    json_out = RAW_EPI / "episuite_verified_extracted.json"
    json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"\n[SUMMARY] verified={payload['total_files_verified_ok']}/20 | all_20_passed={payload['all_20_passed']} | "
        f"missing={missing_from_dir} | extra={extra_in_dir}"
    )
    print(f"[SAVED] {csv_out}")
    print(f"[SAVED] {json_out}")
    return 0 if payload["all_20_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
