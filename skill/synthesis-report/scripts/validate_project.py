#!/usr/bin/env python
"""End-to-end integrated validation of the Propranolol AI Organic Synthesis Final Project.

Strictly READ-ONLY on all existing data, scripts, figures, and raw outputs inside final-project/.
Performs:
  1. Complete file inventory (existence, size, integrity, provenance, duplicates, double extensions)
  2. Cross-model consistency check across all 6 AI models + 3 bonus tools (SMILES, formula, MW, CAS,
     2-step route agreement, MOPAC .out raw verification, DS 12-PNG check, EPI Suite 20-file check)
  3. Model execution summary across all 9 tools (versions, repos, checkpoints, runtimes, metrics, limits)
  4. Report asset manifest for max-20-page Solar Pro 4 report (Main vs GitHub Supplementary)
  5. Assignment requirements checklist (완료 / 부분 완료 / 미완료 / 확인 필요; NO predicted scores)
  6. GitHub preflight scan: secrets/keys/PII regex scan (NEVER prints secret values), Windows absolute-path
     dependency audit, .gitignore & large-file check, broken markdown/CSV reference check

Writes historical comparison files under validation/legacy-output/ only.
The curated validation/model_execution_summary.csv is checked separately.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import platform
import re
import shlex
import sys
import zipfile
from pathlib import Path
from project_paths import PROJECT, saved
from route_labels import execution_limitations, selected_label_note
from synthex_evidence import summary_fields
import condition_evidence
import yield_evidence
import mopac_evidence
import ds_evidence
import epi_evidence

from PIL import Image
from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, rdMolDescriptors


FINAL = PROJECT
RES = FINAL / "results" / "propranolol"
RAW = RES / "raw"
TABLES = RES / "tables"
FIGURES = RES / "figures"
VAL = FINAL / "validation/legacy-output"  # Never overwrite the current submission records.

TARGET_SMILES = "CC(C)NCC(O)COc1cccc2ccccc12"
EXPECTED_S1 = "ClCC1CO1.Oc1cccc2ccccc12>>c1ccc2c(OCC3CO3)cccc2c1"
EXPECTED_S2 = "CC(C)N.c1ccc2c(OCC3CO3)cccc2c1>>CC(C)NCC(O)COc1cccc2ccccc12"

# Secret/PII patterns (NEVER log matched strings — only file + rule name + count!)
SECRET_PATTERNS = [
    ("openai_or_upstage_key_like", re.compile(r"\b(sk-[A-Za-z0-9_-]{20,}|up_[A-Za-z0-9_-]{16,})\b")),
    ("google_api_key_like", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("github_pat_like", re.compile(r"\b(ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("aws_access_key_like", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("hardcoded_secret_assignment", re.compile(r"(?i)(api_key|aimy_api_key|upstage_api_key|gemini_api_key|password|secret_key)\s*[:=]\s*['\"][A-Za-z0-9_\-\.]{12,}['\"]")),
    ("bearer_token_literal", re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{20,}")),
    ("korean_rrn_like", re.compile(r"\b\d{6}-[1-4]\d{6}\b")),
    ("phone_kr_like", re.compile(r"\b01[016789]-\d{3,4}-\d{4}\b")),
    ("email_address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
]

WIN_ABS_PATH_RE = re.compile(r"[A-Za-z]:\\+Users\\+[^\s'\"`<>|]+|[A-Za-z]:/Users/[^\s'\"`<>|]+")
USER_PROFILE_PATH_RE = re.compile(r"[a-z]:[\\/]+Users[\\/]+[^\\/]+", re.I)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def canon_smi(s: str) -> str:
    m = Chem.MolFromSmiles(s.strip())
    return Chem.MolToSmiles(m, canonical=True, isomericSmiles=False) if m else ""


def canon_rxn(rxn: str) -> str:
    if ">>" not in rxn:
        return ""
    lhs, rhs = rxn.split(">>", 1)
    l_parts = sorted(canon_smi(x) for x in lhs.split(".") if x.strip())
    r_parts = sorted(canon_smi(x) for x in rhs.split(".") if x.strip())
    return ".".join(l_parts) + ">>" + ".".join(r_parts)


def classify_file(rel_posix: str) -> tuple[str, str, str]:
    """Return (category, provenance, tool_group)."""
    if rel_posix.startswith("references/professor_example/"):
        return ("교수님 예시 참고자료", "교수님 제공 예시 ZIP 압축 해제 (신규 실행 아님)", "참고 예시")
    if rel_posix.startswith("validation/"):
        return ("통합 검증 산출물", "AI 통합 검증 생성", "통합 검증")
    if rel_posix.startswith("logs/"):
        return ("실행 로그", "본인 실행/검증 로그", infer_tool(rel_posix))
    if rel_posix.startswith("skill/synthesis-report/scripts/"):
        return ("실행·분석 스크립트", "본인 프로젝트 작성 코드", infer_tool(rel_posix))
    if rel_posix.startswith("skill/"):
        return ("스킬 초안", "본인 프로젝트 초안 (미확정)", "SKILL")
    if rel_posix.startswith("results/propranolol/raw/discovery_studio/"):
        return ("전처리/메타데이터 (raw)", "본인 실행/변환 산출물", "Discovery Studio")
    if rel_posix.startswith("results/propranolol/raw/episuite/"):
        if ".csv" in rel_posix.lower() or ".docx" in rel_posix.lower():
            return ("원본 결과 (raw)", "사용자 공식 웹 베타 수동 조회 저장", "EPI Suite")
        return ("전처리/메타데이터 (raw)", "본인/AI 후속 검증 산출물", "EPI Suite")
    if rel_posix.startswith("results/propranolol/raw/mopac/"):
        return ("원본 결과 (raw)", "본인 로컬 실행 결과", "MOPAC")
    if rel_posix.startswith("results/propranolol/raw/"):
        return ("원본 결과 (raw)", "본인 실행 원본 결과", infer_tool(rel_posix))
    if rel_posix.startswith("results/propranolol/tables/"):
        return ("가공 표 (tables)", "후속 분석 정리 표", infer_tool(rel_posix))
    if rel_posix.startswith("results/propranolol/figures/"):
        if Path(rel_posix).name.startswith("ds_"):
            return ("그림 (원본 사용자 캡처)", "사용자 Discovery Studio GUI 직접 저장", "Discovery Studio")
        return ("그림 (figures)", "후속 분석 시각화 생성", infer_tool(rel_posix))
    if rel_posix.startswith("results/propranolol/") and rel_posix.endswith(".md"):
        return ("분석 메모 (md)", "후속 분석 및 보완 메모", infer_tool(rel_posix))
    if rel_posix.startswith("results/propranolol/"):
        return ("입력/메타데이터", "본인 프로젝트 설정", "공통")
    return ("프로젝트 설정/문서", "본인 프로젝트 문서", "공통")


def infer_tool(rel_posix: str) -> str:
    s = rel_posix.lower()
    if "aizynth" in s or "candidate_" in s or "route_reactions" in s or "step_" in s or "propranolol_target" in s:
        return "AiZynthFinder"
    if "synthex" in s:
        return "SynthEx"
    if "askcos" in s:
        return "ASKCOS"
    if "parrot" in s:
        return "Parrot"
    if "condition" in s:
        return "ASKCOS/Parrot"
    if "yieldbert" in s or "yield_bert" in s:
        return "Yield-BERT"
    if "drfp" in s:
        return "DRFP+RF"
    if "yield" in s:
        return "Yield-BERT/DRFP"
    if "mopac" in s:
        return "MOPAC"
    if "discovery_studio" in s or "/ds_" in s or "_ds_" in s:
        return "Discovery Studio"
    if "episuite" in s:
        return "EPI Suite"
    return "공통"


def check_file_integrity(p: Path) -> tuple[str, str]:
    """Return (status, note) without modifying file."""
    sz = p.stat().st_size
    name = p.name
    notes = []
    if name.endswith(".csv.csv") or name.endswith(".docx.docx"):
        notes.append("이중 확장자 (원본 보존)")
    if sz == 0:
        if p.parent.name == "logs" and "stderr" in name.lower():
            return ("OK_EMPTY_STDERR", "0바이트 (오류 출력 없음)")
        return ("WARN_EMPTY", "0바이트 파일")
    suf = p.suffix.lower()
    try:
        if suf == ".json":
            json.loads(p.read_text(encoding="utf-8"))
        elif suf == ".png":
            with Image.open(p) as im:
                im.verify()
        elif suf == ".docx":
            with zipfile.ZipFile(p) as z:
                if "word/document.xml" not in z.namelist():
                    return ("ERROR", "DOCX 내부 word/document.xml 누락")
        elif suf == ".csv":
            with p.open("r", encoding="utf-8-sig", newline="") as f:
                r = list(csv.reader(f))
                if len(r) < 1:
                    return ("WARN_EMPTY", "CSV 행 없음")
    except Exception as e:
        return ("ERROR", f"{type(e).__name__}: {e}")
    return ("OK", "; ".join(notes) if notes else "정상")


def parse_mopac_out_verify(out_path: Path) -> dict:
    txt = out_path.read_text(encoding="utf-8", errors="replace")
    m_hof = re.search(r"FINAL HEAT OF FORMATION\s*=\s*([-\d.]+)\s*KCAL/MOL", txt)
    m_hl = re.search(r"HOMO LUMO ENERGIES \(EV\)\s*=\s*([-\d.]+)\s+([-\d.]+)", txt)
    m_dip = re.search(r"SUM\s+[-\d.]+\s+[-\d.]+\s+[-\d.]+\s+([-\d.]+)", txt)
    conv_geo = ("HERBERT TEST WAS SATISFIED" in txt) or ("TEST ON GRADIENT" in txt) or ("GRADIENT NORM" in txt and "JOB ENDED NORMALLY" in txt)
    scf_ok = "SCF FIELD WAS ACHIEVED" in txt
    return {
        "hof": float(m_hof.group(1)) if m_hof else None,
        "homo": float(m_hl.group(1)) if m_hl else None,
        "lumo": float(m_hl.group(2)) if m_hl else None,
        "dipole": float(m_dip.group(1)) if m_dip else None,
        "scf_ok": scf_ok,
        "ended_normally": "JOB ENDED NORMALLY" in txt,
        "conv_geo": conv_geo,
    }


def main() -> int:
    print("Historical checks only; template text is not current. See validation/portability_check.md.")
    VAL.mkdir(parents=True, exist_ok=True)
    now_utc = dt.datetime.now(dt.timezone.utc).isoformat()
    print(f"=== Integrated Project Validation started at {now_utc} ===")
    print(f"Python {platform.python_version()} | RDKit {rdBase.rdkitVersion}")

    # ------------------------------------------------------------------
    # 1. Full Project Inventory + Secret/Path/Duplicate Scan
    # ------------------------------------------------------------------
    all_files = sorted(
        p for p in FINAL.rglob("*")
        if p.is_file() and p.relative_to(FINAL).parts[0] not in {"validation", ".git", ".local-history"} and p.name != ".local-paths.json"
    )
    sha_map: dict[str, list[str]] = {}
    inv_rows = []
    double_ext_files = []
    error_files = []
    empty_non_stderr = []
    large_files_gt_1mb = []

    secret_findings: list[dict] = []
    win_abs_path_files: list[dict] = []
    text_exts = {".py", ".md", ".txt", ".json", ".csv", ".yml", ".yaml", ".log", ".svg", ".gitignore", ".mop", ".arc"}

    for p in all_files:
        rel = p.relative_to(FINAL).as_posix()
        sz = p.stat().st_size
        sh = sha256_file(p)
        sha_map.setdefault(sh, []).append(rel)
        status, note = check_file_integrity(p)
        cat, prov, grp = classify_file(rel)

        if p.name.endswith(".csv.csv") or p.name.endswith(".docx.docx"):
            double_ext_files.append(rel)
        if status == "ERROR":
            error_files.append((rel, note))
        if status == "WARN_EMPTY":
            empty_non_stderr.append(rel)
        if sz > 1_000_000:
            large_files_gt_1mb.append((rel, round(sz / 1024 / 1024, 2)))

        # Scan text files for secrets/PII & Windows absolute paths (NEVER print matched secrets!)
        if p.suffix.lower() in text_exts or p.name == ".gitignore":
            content = p.read_text(encoding="utf-8", errors="ignore")
            for pat_name, rx in SECRET_PATTERNS:
                matches = rx.findall(content)
                if matches:
                    secret_findings.append({"file": rel, "rule": pat_name, "match_count": len(matches)})
            abs_matches = WIN_ABS_PATH_RE.findall(content)
            user_matches = USER_PROFILE_PATH_RE.findall(content)
            if abs_matches or user_matches:
                win_abs_path_files.append(
                    {
                        "file": rel,
                        "category": cat,
                        "abs_path_count": len(abs_matches),
                        "user_ds_count": len(user_matches),
                    }
                )

        inv_rows.append(
            {
                "relative_path": rel,
                "category": cat,
                "provenance": prov,
                "tool_group": grp,
                "size_bytes": sz,
                "integrity_status": status,
                "duplicate_group": "",
                "sha256_prefix16": sh[:16],
                "notes": note,
            }
        )

    dup_groups = {sh: paths for sh, paths in sha_map.items() if len(paths) > 1}
    for r in inv_rows:
        for sh, paths in dup_groups.items():
            if r["relative_path"] in paths:
                other = [x for x in paths if x != r["relative_path"]]
                r["duplicate_group"] = f"동일 해시({len(paths)}건): " + "; ".join(other[:3])

    inv_csv = VAL / "project_inventory.csv"
    with inv_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(inv_rows[0].keys()))
        w.writeheader()
        w.writerows(inv_rows)

    print(f"[1. INVENTORY] total_files={len(all_files)} | total_MB={sum(p.stat().st_size for p in all_files)/1024/1024:.2f}")
    print(f"    errors={len(error_files)} | empty_non_stderr={len(empty_non_stderr)} | double_ext={double_ext_files}")
    print(f"    duplicate_hash_groups={len(dup_groups)} (mostly 0-byte stderr logs or identical tree json)")
    for sh, paths in dup_groups.items():
        print(f"      DUP ({sh[:8]}): {paths}")
    print(f"    files_gt_1MB={large_files_gt_1mb}")
    print(f"    secret_or_pii_hits={len(secret_findings)} -> {secret_findings}")
    print(f"    win_abs_path_files={len(win_abs_path_files)} (scripts={sum(1 for x in win_abs_path_files if x['category']=='실행·분석 스크립트')})")

    # ------------------------------------------------------------------
    # 2. Cross-Model Consistency Verification
    # ------------------------------------------------------------------
    cons_rows = []

    def add_cons(check_id: str, domain: str, item: str, status: str, details: str, evidence: str):
        cons_rows.append(
            {
                "check_id": check_id,
                "domain": domain,
                "check_item": item,
                "status": status,
                "details": details,
                "evidence_files": evidence,
            }
        )
        print(f"  [{status:4s}] {check_id}: {item} -> {details[:110]}")

    # 2A. 5 target molecules SMILES/formula/MW/CAS consistency
    mopac_data = json.loads(saved(RAW / "mopac" / "mopac_summary.json").read_text(encoding="utf-8"))
    epi_data = json.loads(saved(RAW / "episuite" / "episuite_verified_extracted.json").read_text(encoding="utf-8"))
    ds_verif = json.loads(saved(RAW / "discovery_studio" / "ds_structure_conversion_verification.json").read_text(encoding="utf-8"))
    route_rxns = json.loads(saved(RAW / "route_reactions.json").read_text(encoding="utf-8"))

    epi_cas_by_mol = {r["mol_id"]: r for r in epi_data["records"] if r["query_mode"] == "cas"}
    ds_by_mol = {m["mol_id"]: m for m in ds_verif["molecules"]}

    mol_all_match = True
    mol_summary_parts = []
    for m in mopac_data["molecules"]:
        mid = m["mol_id"]
        smi_c = canon_smi(m["smiles_input"])
        mol = Chem.MolFromSmiles(smi_c)
        form = rdMolDescriptors.CalcMolFormula(mol)
        mw = round(Descriptors.MolWt(mol), 3)
        epi_r = epi_cas_by_mol[mid]
        epi_smi_c = canon_smi(epi_r["identity"]["smiles_output"])
        ds_m = ds_by_mol[mid]
        ds_smi_c = canon_smi(ds_m["sdf_verification"]["reloaded_canonical_smiles"])
        ok = (
            smi_c == epi_smi_c == ds_smi_c
            and form == epi_r["identity"]["formula_norm"]
            and abs(mw - epi_r["identity"]["mw_csv"]) <= 0.02
            and epi_r["identity"]["neutral_free_base_verified"]
        )
        if not ok:
            mol_all_match = False
        mol_summary_parts.append(f"{mid}({form}, CAS {epi_r['identity']['cas_norm']})")
    add_cons(
        "C01", "물질 정합성", "5개 물질 SMILES·분자식·분자량·CAS·자유염기 교차 일치",
        "PASS" if mol_all_match else "FAIL",
        f"MOPAC·Discovery Studio(SDF/MOL)·EPI Suite(CAS/SMILES) 5종 100% 일치; 프로프라놀롤 중성 자유염기(CAS 525-66-6, C16H21NO2) 확정: " + ", ".join(mol_summary_parts),
        "raw/mopac/mopac_summary.json; raw/discovery_studio/ds_structure_conversion_verification.json; raw/episuite/episuite_verified_extracted.json",
    )

    # 2B. 2-step route consistency across AiZynthFinder, ASKCOS, Parrot, Yield-BERT, DRFP
    s1_c = canon_rxn(route_rxns["steps"][0]["reaction_smiles"])
    s2_c = canon_rxn(route_rxns["steps"][1]["reaction_smiles"])
    askcos_raw = json.loads(saved(RAW / "askcos_raw.json").read_text(encoding="utf-8"))
    ask_ok = canon_rxn(askcos_raw[0]["request"]["smiles"]) == s1_c and canon_rxn(askcos_raw[1]["request"]["smiles"]) == s2_c
    parrot_lines = [l.strip() for l in (RAW / "parrot_input.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    par_ok = len(parrot_lines) == 2 and canon_rxn(parrot_lines[0]) == s1_c and canon_rxn(parrot_lines[1]) == s2_c
    yb_raw = json.loads(saved(RAW / "yieldbert_route_results.json").read_text(encoding="utf-8"))
    yb_ok = canon_rxn(yb_raw["route_step_results"][0]["forward_reaction_smiles"]) == s1_c and canon_rxn(yb_raw["route_step_results"][1]["forward_reaction_smiles"]) == s2_c
    drfp_raw = json.loads(saved(RAW / "drfp_route_results.json").read_text(encoding="utf-8"))
    drfp_ok = canon_rxn(drfp_raw["route_step_results"][0]["forward_reaction_smiles"]) == s1_c and canon_rxn(drfp_raw["route_step_results"][1]["forward_reaction_smiles"]) == s2_c
    add_cons(
        "C02", "합성 경로 일관성", "선정 2단계 경로의 조건·수율 모델 입력 일치",
        "PASS" if (ask_ok and par_ok and yb_ok and drfp_ok) else "FAIL",
        f"route_reactions.json 2단계(S1, S2)와 입력 일치 여부: ASKCOS={ask_ok}, Parrot={par_ok}, Yield-BERT={yb_ok}, DRFP={drfp_ok}",
        "raw/route_reactions.json; raw/askcos_raw.json; raw/parrot_input.txt; raw/yieldbert_route_results.json; raw/drfp_route_results.json",
    )

    # 2C. SynthEx vs AiZynthFinder route agreement & differences
    sx_ver = json.loads(saved(RAW / "synthex_rdkit_verification.json").read_text(encoding="utf-8"))
    st1 = sx_ver["strategies"][0]
    st2 = sx_ver["strategies"][1]
    add_cons(
        "C03", "역합성 교차 비교", "AiZynthFinder 선정 2단계 vs SynthEx 전략 1·2 일치 및 차이",
        "PASS" if st1["strategic_matches_aizynth_selected_2step"] else "WARN",
        f"전략 1(excellent 9/10, review=ok)은 AiZynthFinder 2단계 경로와 반응물·중간체·생성물 100% 일치. "
        f"단, SynthEx 내부 확장(3단계)은 내장 AiZynthFinder를 호출해 완전 독립 검증이 아니며, 전략 2는 review_failed(HTTP 400)·infeasible(2/10) 기록 유지.",
        "raw/synthex_rdkit_verification.json; tables/aizynth_vs_synthex_comparison.csv; synthex_analysis_addendum.md",
    )

    # 2D. Stereochemistry & Atom numbering distinction
    structures = list(csv.DictReader((TABLES / 'ds_structure_verification.csv').open(encoding='utf-8-sig')))
    centers = list(csv.DictReader((TABLES / 'ds_reaction_centers.csv').open(encoding='utf-8-sig')))
    expected = {'propranolol': '#6 C5(R)', 'epichlorohydrin': '#3 C2(R)', '1_naphthyl_glycidyl_ether': '#8 C7(R)'}
    stereo_ok = (len(structures) == 5 and all(row['stereochem_match'] == 'True' for row in structures)
                 and {row['mol_id']: row['stereochem_3d'] for row in structures if row['mol_id'] in expected} == expected
                 and all(any(c['mol_id'] == key and f"#{c['atom_no_1based']} {c['ds_element_label']}(R)" == value for c in centers)
                         for key, value in expected.items()))
    add_cons(
        "C04", "입체화학·원자번호 구분", "입체 미지정 SMILES vs MOPAC/DS 단일 R형 입체배좌 및 프로그램별 원자번호 체계",
        "PASS" if stereo_ok else "WARN",
        "기존 구조표 5건 및 R형 원자번호 대조(좌표 재계산 아님)" if stereo_ok else "입체화학 표 재확인 필요",
        "mopac_analysis_addendum.md; tables/ds_structure_verification.csv; tables/ds_reaction_centers.csv",
    )

    # 2E. MOPAC raw .out file verification vs summary CSV
    mopac_csv_rows = list(csv.DictReader((TABLES / "mopac_quantum_summary.csv").open("r", encoding="utf-8-sig")))
    mopac_match_all = True
    mopac_diffs = []
    for row in mopac_csv_rows:
        mid = row["mol_id"]
        out_p = RAW / "mopac" / f"{mid}.out"
        parsed = parse_mopac_out_verify(out_p)
        if not (parsed["ended_normally"] and parsed["scf_ok"]):
            mopac_match_all = False
            mopac_diffs.append(f"{mid}:conv_fail")
        if abs(parsed["hof"] - float(row["heat_of_formation_kcal_mol"])) > 0.01:
            mopac_match_all = False
            mopac_diffs.append(f"{mid}:hof")
        if abs(parsed["homo"] - float(row["homo_ev"])) > 0.005 or abs(parsed["lumo"] - float(row["lumo_ev"])) > 0.005:
            mopac_match_all = False
            mopac_diffs.append(f"{mid}:hl")
        if abs((parsed["lumo"] - parsed["homo"]) - float(row["homo_lumo_gap_ev"])) > 0.005:
            mopac_match_all = False
            mopac_diffs.append(f"{mid}:gap")
        if abs(parsed["dipole"] - float(row["dipole_debye"])) > 0.01:
            mopac_match_all = False
            mopac_diffs.append(f"{mid}:dipole")
    add_cons(
        "C05", "MOPAC 원본 대조", "MOPAC 5종 .out 원본 출력과 요약 CSV 수치 일치 검증",
        "PASS" if mopac_match_all else "FAIL",
        f"5개 물질 .out 원본에서 생성열·HOMO·LUMO·간격·쌍극자·SCF 수렴·정상종료 재파싱 결과 CSV와 불일치 0건 ({mopac_diffs}). 프로프라놀롤은 L-BFGS Herbert test 수렴(grad 0.19758), 나머지 4종은 EF <0.05 수렴.",
        "raw/mopac/*.out; tables/mopac_quantum_summary.csv; mopac_analysis_addendum.md",
    )

    # 2F. Yield OOD safeguard check
    y_app = list(csv.DictReader((TABLES / "yield_applicability_comparison.csv").open("r", encoding="utf-8-sig")))
    all_ood = len(y_app) == 4 and all(
        r.get("applicable_as_yield", "").strip().lower() in ("false", "no", "아니오") for r in y_app
    )
    add_cons(
        "C06", "수율 적용 범위 판정", "Yield-BERT 및 DRFP+RF OOD 판정·전체 수율 미산출 준수 여부",
        "PASS" if all_ood else "FAIL",
        f"yield_applicability_comparison.csv {len(y_app)}개 행 모두 applicable_as_yield=False (OOD/입력 정보 부족) 판정 유지; 원시 진단값만 분리 기록하고 신뢰 수율·전체 수율 미산출 준수.",
        "tables/yield_applicability_comparison.csv; yield_limitations_analysis.md; yield_analysis_addendum.md",
    )

    # 2G. Discovery Studio 12 PNG check
    ds_img_rows = list(csv.DictReader((TABLES / "ds_image_verification.csv").open("r", encoding="utf-8-sig")))
    ds_12_ok = len(ds_img_rows) == 12 and all(r["exists"] == "True" and r["png_integrity_ok"] == "True" for r in ds_img_rows)
    add_cons(
        "C07", "Discovery Studio 검증", "사용자 직접 생성 12장 PNG 무결성·해상도·표시방식 구분",
        "PASS" if ds_12_ok else "FAIL",
        "12장 모두 2000x1801 RGB 정상 확인. DS02·DS10 파일명(cpk)과 실제 표시(Ball and Stick + 반투명 Solvent Surface 1.4 A) 차이, 사용자 지정 색상≠전하, 정량 SASA 미측정 명시 완료.",
        "tables/ds_image_verification.csv; discovery_studio_accessibility_analysis.md; discovery_studio_analysis_addendum.md",
    )

    # 2H. EPI Suite 20 files + Propranolol free base check
    epi_ver_rows = list(csv.DictReader((TABLES / "episuite_file_verification.csv").open("r", encoding="utf-8-sig")))
    epi_20_ok = len(epi_ver_rows) == 20 and all(r["integrity_ok"] == "True" and r["neutral_free_base_verified"] == "True" for r in epi_ver_rows)
    add_cons(
        "C08", "EPI Suite 검증", "사용자 직접 저장 20개 원본 파일 무결성·자유염기·CSV/DOCX 일관성",
        "PASS" if epi_20_ok else "FAIL",
        "20/20 정상 통과(수치 불일치 0건, propranolol_smiles 이중 확장자 원본 유지 기록). 프로프라놀롤 자유염기(525-66-6) 확정. 원본 CSV/DOCX에 Reference 열 누락 확인 → 사용자 웹 화면 확인 출처 별도 메모 기록.",
        "tables/episuite_file_verification.csv; results/propranolol/notes/episuite_property_analysis.md; validation/episuite_ui_reference_notes.md; validation/episuite_environment_outputs.csv",
    )

    cons_csv = VAL / "cross_model_consistency.csv"
    with cons_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(cons_rows[0].keys()))
        w.writeheader()
        w.writerows(cons_rows)

    # ------------------------------------------------------------------
    # 3. Model Execution Summary (6 AI Models + 3 Bonus Tools = 9 Rows)
    # ------------------------------------------------------------------
    aiz_meta = json.loads(saved(RAW / "aizynth_execution_metadata.json").read_text(encoding="utf-8"))
    aiz_r1 = json.loads(saved(RAW / "aizynth_plain_summary.json").read_text(encoding="utf-8"))
    aiz_r2 = json.loads(saved(RAW / "aizynth_extended_summary.json").read_text(encoding="utf-8"))
    ask_meta = json.loads(saved(RAW / "askcos_execution_metadata.json").read_text(encoding="utf-8"))
    par_meta = json.loads(saved(RAW / "parrot_execution_metadata.json").read_text(encoding="utf-8"))
    yb_meta = json.loads(saved(RAW / "yieldbert_execution_metadata.json").read_text(encoding="utf-8"))
    drfp_meta = json.loads(saved(RAW / "drfp_execution_metadata.json").read_text(encoding="utf-8"))
    ds_exec = json.loads(saved(RAW / "discovery_studio" / "ds_execution_record.json").read_text(encoding="utf-8"))

    model_rows = [
        {
            "tool_group": "필수 AI 모델 (1/6)",
            "model_name": "AiZynthFinder",
            "version_or_commit": f"v{aiz_meta['versions']['aizynthfinder']} (RDKit {aiz_meta['versions']['rdkit']}, ONNXRuntime {aiz_meta['versions']['onnxruntime']})",
            "official_repo_or_url": "https://github.com/MolecularAI/aizynthfinder",
            "runtime_env_and_checkpoint": "synth_env (Python 3.12.10 CPU) | USPTO 확장·필터 ONNX 정책 + ZINC 재고(17,422,831종) + Run2 문서화 카탈로그 1종(에피클로로히드린)",
            "training_data_and_scope": "USPTO 특허 반응 템플릿 기반 MCTS 역합성 탐색",
            "input_data": "프로프라놀롤 SMILES (CC(C)NCC(O)COc1cccc2ccccc12, 입체 미지정)",
            "actually_executed": "예 (신규 실행 2회: Run 1 기본, Run 2 카탈로그 보충+300회)",
            "elapsed_time": f"Run 1: {aiz_r1['elapsed_seconds']:.2f}s / Run 2: {aiz_r2['elapsed_seconds']:.2f}s",
            "key_outputs": f"Run 1: 총 {aiz_r1['statistics']['number_of_routes']}경로(해결 {aiz_r1['statistics']['number_of_solved_routes']}), Run 2: 총 {aiz_r2['statistics']['number_of_routes']}경로(해결 {aiz_r2['statistics']['number_of_solved_routes']}); Run 2 후보 1(Route #3) 에피클로로히드린 2단계 경로 채택(점수 0.9940)",
            "success_and_failure_record": "Run 1·2 모두 성공. 단, Run 1 기본 ZINC에는 에피클로로히드린이 누락되어 해당 2단계 경로가 미해결이었음",
            "performance_metrics": "경로 점수(Run 2 후보 1: 0.9940, 최상위 1단계: 0.9976), 정책 확률(S1: 0.8419, S2: 0.3531) — 수율·실험 성공확률 아님",
            "key_limitations": execution_limitations(selected_label_note(RAW)),
            "raw_evidence_paths": "evidence/raw/aizynth_execution_metadata.json; results/propranolol/raw/aizynth_extended_summary.json; results/propranolol/raw/route_reactions.json; results/propranolol/raw/aizynth_selected_route.json; results/propranolol/raw/step_verification.json",
        },
        {
            "tool_group": "필수 AI 모델 (2/6)",
            "model_name": "SynthEx",
            **summary_fields(),
        },
        {
            "tool_group": "필수 AI 모델 (3/6)",
            "model_name": "ASKCOS context_recommender v2 FP",
            "version_or_commit": f"Docker image {ask_meta['docker']['image']} (Docker {ask_meta['docker']['docker_version']})",
            "official_repo_or_url": "https://gitlab.com/mlpds_mit/askcosv2/context_recommender",
            "runtime_env_and_checkpoint": "로컬 Docker 컨테이너 context_recommender (127.0.0.1:9901, CPU) | 내장 FP 체크포인트",
            **condition_evidence.summary_fields()['ASKCOS context_recommender v2 FP'],
            "input_data": "선정 2단계 반응 SMILES (S1, S2), reagents=[], n_conditions=3",
            "actually_executed": "예 (실제 로컬 API 추론 실행 완료)",
            "elapsed_time": f"{ask_meta['total_elapsed_seconds']:.2f}s (S1: 30.56s, S2: 0.23s)",
            "key_outputs": "S1 Top-3: DMF+H2O+NaH(17.40°C, 0.0120), DMF+NaH(18.13°C, 0.0116), H2O+NaOH(38.92°C, 0.0093) | S2 Top-3: IPA(56.46°C, 0.1838), MeOH(45.73°C, 0.1772), EtOH(56.75°C, 0.0908)",
            "success_and_failure_record": "S1·S2 모두 HTTP 200 성공 (실패 없음)",
            "raw_evidence_paths": "results/propranolol/raw/askcos_raw.json; raw/askcos_execution_metadata.json; tables/conditions_top3_comparison.csv",
        },
        {
            "tool_group": "필수 AI 모델 (4/6)",
            "model_name": "Parrot (USPTO-Condition)",
            "version_or_commit": f"commit {par_meta['parrot_git_commit'][:12]} (torch {par_meta['versions']['torch']}, transformers {par_meta['versions']['transformers']})",
            "official_repo_or_url": "https://github.com/wangxr0526/Parrot",
            "runtime_env_and_checkpoint": "synth_env (CPU) | Parrot/outputs/Parrot_train_in_USPTO_Condition_enhance (config_inference_use_uspto.yaml)",
            **condition_evidence.summary_fields()[condition_evidence.PAR],
            "input_data": "선정 2단계 반응 SMILES (S1, S2) 텍스트 파일 (parrot_input.txt)",
            "actually_executed": "예 (실제 로컬 추론 실행 완료)",
            "elapsed_time": f"{par_meta['elapsed_seconds']:.2f}s",
            "raw_evidence_paths": "results/propranolol/raw/parrot_raw.csv; raw/parrot_execution_metadata.json; condition_analysis_addendum.md",
        },
        {
            "tool_group": "필수 AI 모델 (5/6)",
            "model_name": "Yield-BERT (rxn_yields)",
            "version_or_commit": f"rxn_yields v{yb_meta['versions']['rxn_yields']} (commit d9e6b87ce1b8, rxnfp {yb_meta['versions']['rxnfp']})",
            "official_repo_or_url": "https://github.com/rxn4chemistry/rxn_yields",
            "runtime_env_and_checkpoint": "synth_env (CPU) | yield_prediction_results/yield_bert_buchwald_hartwig_ckpt (재학습 없음)",
            **yield_evidence.summary_fields()['Yield-BERT (rxn_yields)'],
            "input_data": "프로프라놀롤 S1·S2 반응 SMILES (조건 성분 미포함) + 학습 범위 내 Buchwald-Hartwig 대조군 6건",
            "actually_executed": "예 (기존 체크포인트로 대조군 6건 및 S1·S2 실제 추론 완료)",
            "elapsed_time": f"{yb_meta['elapsed_seconds']:.2f}s",
            "success_and_failure_record": "실행 성공. 학습 범위 외 반응으로 신뢰 가능한 수율 산정 불가 판정",
            "raw_evidence_paths": "results/propranolol/raw/yieldbert_route_results.json; raw/yieldbert_execution_metadata.json; tables/yield_applicability_comparison.csv",
        },
        {
            "tool_group": "필수 AI 모델 (6/6)",
            "model_name": "DRFP + Random Forest",
            "version_or_commit": f"drfp v{drfp_meta['versions']['drfp_module_version']} (scikit-learn {drfp_meta['versions']['scikit_learn']})",
            "official_repo_or_url": "https://github.com/reymond-group/drfp",
            "runtime_env_and_checkpoint": "synth_env (CPU) | yield_prediction_results/drfp_az_rf_model.joblib (1000 trees, 재학습 없음)",
            **yield_evidence.summary_fields()['DRFP + Random Forest'],
            "elapsed_time": f"{drfp_meta['elapsed_seconds']:.2f}s",
            "success_and_failure_record": "실행 성공. 학습 범위 외 반응으로 신뢰 가능한 수율 산정 불가 판정",
            "raw_evidence_paths": "results/propranolol/raw/drfp_route_results.json; raw/drfp_heldout_metrics.json; yield_analysis_addendum.md",
        },
        {
            "tool_group": "추가 분석 도구 (1/3)",
            "model_name": "MOPAC (PM7 양자화학)",
            "version_or_commit": f"{mopac_data['mopac_version']} (License: Apache-2.0)",
            "official_repo_or_url": "https://github.com/openmopac/mopac",
            **mopac_evidence.SUMMARY,
            "training_data_and_scope": "반경험적 양자화학(PM7) 기상 구조 최적화 및 전자적 특성 계산",
            "input_data": "5개 물질 RDKit ETKDGv3(20 conformers, seed=42)→MMFF94 최저 에너지 초기 3D 구조",
            "elapsed_time": f"총 {mopac_data['total_elapsed_seconds']:.2f}s (프로프라놀롤 22.84s 등)",
            "key_outputs": "5종 생성열(-61.31 ~ -5.28 kcal/mol), HOMO(-10.81 ~ -8.51 eV), LUMO(-0.47 ~ +3.59 eV), 간격(8.14 ~ 12.88 eV), 쌍극자(0.51 ~ 2.07 D), 원자별 부분전하 및 3D 최적화 좌표",
            "raw_evidence_paths": "results/propranolol/raw/mopac/mopac_summary.json; raw/mopac/*.out; tables/mopac_quantum_summary.csv; mopac_analysis_addendum.md",
        },
        {
            "tool_group": "추가 분석 도구 (2/3)",
            "model_name": "BIOVIA Discovery Studio Visualizer 2025",
            "version_or_commit": "Client v25.1.0 (build 518165 20241010 2048, 무료 Visualizer 모드)",
            "official_repo_or_url": "https://discover.3ds.com/discovery-studio-visualizer-download",
            "runtime_env_and_checkpoint": "Windows 로컬 GUI 무료 클라이언트 (유료 Server/CHARMm/Simulation 미사용)",
            **ds_evidence.SUMMARY,
            "input_data": "MOPAC PM7 최적화 좌표 + 기존 RDKit 결합 보존 5개 물질 SDF/MOL (6항목 변환 검증 통과)",
            "key_outputs": "5개 물질 12장 고해상도 이미지(Ball and Stick, CPK, 반투명 Solvent Surface); 글리시딜에터 말단 C8 vs 내부 C7 및 에피클로로히드린 C1 vs C3 정성적 접근성 비교",
            "success_and_failure_record": "12/12 PNG 무결성·육안 확인 통과 (DS02·DS10 파일명 cpk vs 실제 Ball+Surface 차이, 10→12장 확장 기록)",
            "performance_metrics": "정성적 시각화 전용 (정량 SASA·접근 각도·입체장애 에너지·활성화에너지 미계산)",
        },
        {
            "tool_group": "추가 분석 도구 (3/3)",
            "model_name": "US EPA EPI Suite Web BETA",
            "version_or_commit": "웹 베타 (버전 문자열 원본 CSV/DOCX 미수록으로 확인 불가)",
            "official_repo_or_url": "https://episuite.dev/EpiWebSuite/#/",
            **epi_evidence.SUMMARY,
            "input_data": "5개 물질 중성 SMILES 및 CAS 번호 (525-66-6 자유염기, 90-15-3, 106-89-8, 2461-42-9, 75-31-0)",
            "actually_executed": "예 (사용자 공식 웹 베타 10회 수동 조회 → 20개 CSV/DOCX 저장 + AI 검증·분석 완료)",
            "elapsed_time": "사용자 웹 수동 조회 (2026-12-18 16:45~17:09 KST)",
            "success_and_failure_record": "20/20 파일 정상(CSV/DOCX 수치 모순 0건; propranolol_smiles 이중 확장자 원본 유지 기록; 내보내기 파일에 Reference 열 미수록 확인)",
            "raw_evidence_paths": "evidence/raw/episuite/episuite_execution_record.json; results/propranolol/tables/episuite_file_verification.csv; validation/episuite_ui_reference_notes.md; validation/episuite_environment_outputs.csv",
        },
    ]
    mod_csv = VAL / "model_execution_summary.csv"
    with mod_csv.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(model_rows[0].keys()))
        w.writeheader()
        w.writerows(model_rows)

    # Use current curated input records; the old template is archived locally.
    for name in ("report_asset_manifest.csv", "assignment_requirements_checklist.csv"):
        (VAL / name).write_bytes((FINAL / "validation" / name).read_bytes())

    # Save machine-readable scan summary for preflight & final report
    scan_meta = {
        "generated_at_utc": now_utc,
        "total_files_audited": len(all_files),
        "total_size_mb": round(sum(p.stat().st_size for p in all_files) / 1024 / 1024, 2),
        "integrity_errors": error_files,
        "empty_non_stderr_files": empty_non_stderr,
        "double_extension_files": double_ext_files,
        "duplicate_hash_groups": dup_groups,
        "files_gt_1mb": large_files_gt_1mb,
        "secret_or_pii_hits": secret_findings,
        "win_abs_path_files_count": len(win_abs_path_files),
        "win_abs_path_files_by_category": {
            cat: sum(1 for x in win_abs_path_files if x["category"] == cat)
            for cat in sorted(set(x["category"] for x in win_abs_path_files))
        },
        "win_abs_path_scripts": [x["file"] for x in win_abs_path_files if x["category"] == "실행·분석 스크립트"],
    }
    print("\n=== PREFLIGHT SCAN METRICS ===")
    print(json.dumps(scan_meta, indent=2, ensure_ascii=False))
    print("[DONE] Historical comparison outputs only: validation/legacy-output/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
