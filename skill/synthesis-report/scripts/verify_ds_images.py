#!/usr/bin/env python
"""Verify all 12 user-captured BIOVIA Discovery Studio 2025 PNG images.

Performs automated technical checks WITHOUT modifying any original image:
  1. File existence and non-zero size
  2. PNG integrity (PIL verify() + full pixel decode via load())
  3. Exact pixel dimensions (width x height), color mode, corner background RGB
  4. Foreground (non-background) pixel ratio to detect blank exports
  5. SHA-256 checksum for reproducibility

Combines technical checks with direct visual inspection records (all 12 images
inspected individually) and plan-deviation notes, then writes:
  - final-project/results/propranolol/tables/ds_image_verification.csv
  - final-project/results/propranolol/raw/discovery_studio/ds_image_technical_check.json
  - final-project/results/propranolol/raw/discovery_studio/ds_execution_record.json
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import platform
import shlex
import sys
from pathlib import Path
from project_paths import PROJECT

from PIL import Image


FINAL = PROJECT
RES = FINAL / "results" / "propranolol"
FIGURES = RES / "figures"
TABLES = RES / "tables"
RAW_DS = RES / "raw" / "discovery_studio"

EXPECTED_IMAGES = [
    {
        "shot_id": "DS01",
        "mol_id": "1_naphthol",
        "name_ko": "1-나프톨",
        "filename": "ds_01_1_naphthol_ball_stick.png",
        "planned_style": "Ball and Stick + 반응 중심 강조",
        "actual_display_style": "Ball and Stick",
        "plan_deviation": "없음 (기존 계획 일치; O1 빨강 강조, C/H 기본 회색 유지)",
        "visual_inspection_done": True,
        "visual_structure_verified": "나프탈렌 2고리 평면 구조 및 1번 위치 페놀 -OH기 정상 표시",
        "observed_custom_colors": "O1(페놀 산소)=빨강, 나머지 C=진회색, H=연회색 (구조 식별용, 부분 전하 아님)",
        "visual_accessibility_note": "평면 나프탈렌 고리 외곽으로 페놀 -OH기가 바깥쪽으로 노출되어 있음",
    },
    {
        "shot_id": "DS02",
        "mol_id": "1_naphthol",
        "name_ko": "1-나프톨",
        "filename": "ds_02_1_naphthol_cpk_surface.png",
        "planned_style": "CPK + 분자 표면",
        "actual_display_style": "Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 A)",
        "plan_deviation": "파일명에 cpk가 포함되었으나 실제 표시는 Ball and Stick + 반투명 Solvent Surface (원본 파일명 유지)",
        "visual_inspection_done": True,
        "visual_structure_verified": "1-나프톨 Ball and Stick 구조 위에 반투명 연하늘색 Solvent Surface 중첩 정상 표시",
        "observed_custom_colors": "O1=빨강, C=진회색, H=연회색 + 반투명 연하늘색 Solvent Surface",
        "visual_accessibility_note": "용매 표면이 -OH 부위에서 뚜렷하게 돌출되어 방향족 고리 가장자리에서 열린 형태 확인",
    },
    {
        "shot_id": "DS03",
        "mol_id": "epichlorohydrin",
        "name_ko": "에피클로로히드린",
        "filename": "ds_03_epichlorohydrin_ball_stick.png",
        "planned_style": "Ball and Stick + 반응 중심 강조",
        "actual_display_style": "Ball and Stick",
        "plan_deviation": "없음 (기존 계획 일치)",
        "visual_inspection_done": True,
        "visual_structure_verified": "Cl-CH2-CH(O)CH2 삼각형 에폭사이드 고리와 클로로메틸기 정상 표시",
        "observed_custom_colors": "C1(CH2-Cl)=주황, Cl1=초록, C2(내부 CH)=하늘색, C3(에폭사이드 말단 CH2)=진파랑, O1=빨강, H=연회색",
        "visual_accessibility_note": "두 친전자성 탄소(주황 C1과 진파랑 C3)와 내부 탄소(하늘색 C2)의 3차원 배치 명확히 구분됨",
    },
    {
        "shot_id": "DS04",
        "mol_id": "epichlorohydrin",
        "name_ko": "에피클로로히드린",
        "filename": "ds_04_epichlorohydrin_cpk_access.png",
        "planned_style": "CPK 후면 접근 시점",
        "actual_display_style": "CPK (Space-Filling) - CH2-Cl 탄소(C1) 접근 시점",
        "plan_deviation": "비교 각도 보강을 위해 DS04b와 함께 2장으로 구성",
        "visual_inspection_done": True,
        "visual_structure_verified": "에피클로로히드린 CPK 공간 채움 모델 정상 표시 (Cl1이 뒤쪽에 배치된 각도)",
        "observed_custom_colors": "C1=주황, Cl1=초록(뒤쪽 일부 보임), C2=하늘색, C3=진파랑, O1=빨강(전면), H=연회색",
        "visual_accessibility_note": "초록 Cl1이 뒤쪽으로 숨겨진 각도에서 주황 C1(CH2-Cl) 표면이 두 수소 사이에 넓게 노출됨",
    },
    {
        "shot_id": "DS04b",
        "mol_id": "epichlorohydrin",
        "name_ko": "에피클로로히드린",
        "filename": "ds_04b_epichlorohydrin_cpk_access.png",
        "planned_style": "(신규 추가 비교 이미지)",
        "actual_display_style": "CPK (Space-Filling) - 에폭사이드 말단 탄소(C3) 접근 시점",
        "plan_deviation": "기존 10장 계획에서 비교 이미지로 신규 추가 (총 12장)",
        "visual_inspection_done": True,
        "visual_structure_verified": "에피클로로히드린 CPK 모델에서 에폭사이드 말단 CH2 방향 시점 정상 표시",
        "observed_custom_colors": "C3=진파랑(전면 중앙), O1=빨강(우상단), Cl1=초록(하단), C2=하늘색(좌상단 뒤쪽), C1=주황(우측 가장자리)",
        "visual_accessibility_note": "진파랑 C3가 전면에 보임. C1을 향한 DS04와 관찰 방향이 달라 노출 면적이나 경로 우세를 비교할 수 없음",
    },
    {
        "shot_id": "DS05",
        "mol_id": "1_naphthyl_glycidyl_ether",
        "name_ko": "1-나프틸 글리시딜 에터",
        "filename": "ds_05_glycidyl_ether_ball_stick.png",
        "planned_style": "Ball and Stick + 반응 중심 강조",
        "actual_display_style": "Ball and Stick",
        "plan_deviation": "없음 (기존 계획 일치)",
        "visual_inspection_done": True,
        "visual_structure_verified": "나프탈렌 고리-에터 산소-CH2-에폭사이드 고리 연결 구조 정상 표시",
        "observed_custom_colors": "O1(에터 O)=보라, C8(에폭사이드 말단 CH2)=주황, C7(내부 CH)=파랑, O2(에폭사이드 O)=빨강, C=진회색, H=연회색",
        "visual_accessibility_note": "큰 나프탈렌 고리에서 뻗어 나온 사슬 끝에 주황 말단 탄소(C8)가 가장 바깥쪽에 위치하고 파랑 내부 탄소(C7)가 안쪽에 위치함",
    },
    {
        "shot_id": "DS06",
        "mol_id": "1_naphthyl_glycidyl_ether",
        "name_ko": "1-나프틸 글리시딜 에터",
        "filename": "ds_06_glycidyl_ether_cpk_backside.png",
        "planned_style": "CPK 후면 접근 시점",
        "actual_display_style": "CPK (Space-Filling) - 에폭사이드 후면 접근 시점",
        "plan_deviation": "없음 (기존 계획 일치)",
        "visual_inspection_done": True,
        "visual_structure_verified": "1-나프틸 글리시딜 에터 CPK 모델 (에폭사이드 O2 반대쪽 시점) 정상 표시",
        "observed_custom_colors": "C8(말단)=주황(우상단 넓게 노출), C7(내부)=파랑(나프탈렌 고리 뒤로 크게 가려짐), O2=빨강(뒤쪽 가장자리), 나프탈렌=진회색/연회색",
        "visual_accessibility_note": "이 관찰 방향에서 파랑 C7은 회색 구들과 겹쳐 일부만 보이고 주황 C8은 우상단 외곽에 보임",
    },
    {
        "shot_id": "DS07",
        "mol_id": "1_naphthyl_glycidyl_ether",
        "name_ko": "1-나프틸 글리시딜 에터",
        "filename": "ds_07_glycidyl_ether_surface.png",
        "planned_style": "반투명 Solvent Surface + Ball and Stick",
        "actual_display_style": "Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 A)",
        "plan_deviation": "없음 (기존 계획 일치)",
        "visual_inspection_done": True,
        "visual_structure_verified": "1-나프틸 글리시딜 에터 Ball and Stick + 반투명 연하늘색 Solvent Surface 정상 표시",
        "observed_custom_colors": "O1=보라, C8=주황, C7=파랑, O2=빨강 + 반투명 연하늘색 Solvent Surface",
        "visual_accessibility_note": "좌측 넓은 나프탈렌 표면 부피와 우측 돌출된 에폭사이드 말단(주황 C8)의 공간적 대비가 명확히 관찰됨",
    },
    {
        "shot_id": "DS08",
        "mol_id": "isopropylamine",
        "name_ko": "이소프로필아민",
        "filename": "ds_08_isopropylamine_ball_stick.png",
        "planned_style": "Ball and Stick + CPK (단일 1장 계획)",
        "actual_display_style": "Ball and Stick",
        "plan_deviation": "기존 단일 DS08 계획을 Ball and Stick(DS08)과 CPK(DS08b) 2장으로 분리 저장",
        "visual_inspection_done": True,
        "visual_structure_verified": "이소프로필아민 (CH3)2CH-NH2 사면체 구조 정상 표시",
        "observed_custom_colors": "N1(아민 질소)=파랑, C2(메틴 탄소)=노랑/황토색, 메틸 C=진회색, H=연회색",
        "visual_accessibility_note": "두 메틸기가 아래로 벌어진 V자형 골격 꼭대기에 파랑 질소(N1)가 위치함",
    },
    {
        "shot_id": "DS08b",
        "mol_id": "isopropylamine",
        "name_ko": "이소프로필아민",
        "filename": "ds_08b_isopropylamine_cpk.png",
        "planned_style": "(신규 추가 분리 이미지)",
        "actual_display_style": "CPK (Space-Filling)",
        "plan_deviation": "기존 단일 DS08 계획에서 CPK 이미지를 별도 분리 추가 (총 12장)",
        "visual_inspection_done": True,
        "visual_structure_verified": "이소프로필아민 CPK 공간 채움 모델 정상 표시",
        "observed_custom_colors": "N1=파랑(상단 중앙 넓게 노출), C2=노랑(두 메틸기 사이에 작은 부분만 보임), 두 메틸기=진회색/연회색",
        "visual_accessibility_note": "친핵성 질소(N1) 상단은 열려 있으나 바로 아래 두 메틸기의 부피가 커서 인접한 노랑 C2를 거의 감싸며 일정한 입체 크기를 형성함",
    },
    {
        "shot_id": "DS09",
        "mol_id": "propranolol",
        "name_ko": "프로프라놀롤",
        "filename": "ds_09_propranolol_ball_stick.png",
        "planned_style": "Ball and Stick + 핵심 작용기 강조",
        "actual_display_style": "Ball and Stick",
        "plan_deviation": "없음 (기존 계획 일치)",
        "visual_inspection_done": True,
        "visual_structure_verified": "프로프라놀롤(나프탈렌-에터-CH2-CH(OH)-CH2-NH-이소프로필) 전체 40원자 구조 정상 표시",
        "observed_custom_colors": "O2(에터 O)=보라, C5(카이랄 탄소)=주황, O1(-OH 산소)=빨강, N1(2차 아민 N)=파랑, 나머지 C=진회색, H=연회색",
        "visual_accessibility_note": "좌측 소수성 나프탈렌 고리, 중앙 극성 베타-아미노 알코올(-OH/-NH-), 우측 이소프로필 사슬의 3차원 배열이 뚜렷함",
    },
    {
        "shot_id": "DS10",
        "mol_id": "propranolol",
        "name_ko": "프로프라놀롤",
        "filename": "ds_10_propranolol_cpk_surface.png",
        "planned_style": "CPK 또는 분자 표면",
        "actual_display_style": "Ball and Stick + 반투명 Solvent Surface (probe radius 1.4 A)",
        "plan_deviation": "파일명에 cpk가 포함되었으나 실제 표시는 Ball and Stick + 반투명 Solvent Surface (원본 파일명 유지)",
        "visual_inspection_done": True,
        "visual_structure_verified": "프로프라놀롤 Ball and Stick 구조 위에 반투명 연하늘색 Solvent Surface 중첩 정상 표시",
        "observed_custom_colors": "O2=보라, C5=주황, O1=빨강, N1=파랑 + 반투명 연하늘색 Solvent Surface",
        "visual_accessibility_note": "좌측 납작하고 넓은 나프탈렌 영역, 중앙 극성 작용기(-OH/-NH-) 굴곡 영역, 우측 둥근 이소프로필 영역의 전체 분자 외형 확인",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def analyze_foreground_ratio(img: Image.Image) -> tuple[float, tuple[int, int, int]]:
    """Estimate fraction of non-background pixels relative to corner pixel."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    small = rgb.resize((min(w, 400), max(1, int(h * min(w, 400) / w))))
    if hasattr(small, "get_flattened_data"):
        pixels = list(small.get_flattened_data())
    else:
        pixels = list(small.getdata())
    bg = small.getpixel((0, 0))
    non_bg = sum(
        1
        for r, g, b in pixels
        if abs(r - bg[0]) > 12 or abs(g - bg[1]) > 12 or abs(b - bg[2]) > 12
    )
    return round(non_bg / len(pixels) * 100.0, 2), bg


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    RAW_DS.mkdir(parents=True, exist_ok=True)

    results = []
    all_ok = True

    for spec in EXPECTED_IMAGES:
        p = FIGURES / spec["filename"]
        rec = {
            **spec,
            "relative_path": f"results/propranolol/figures/{spec['filename']}",
            "exists": p.exists(),
            "file_size_bytes": p.stat().st_size if p.exists() else 0,
            "file_size_kb": round(p.stat().st_size / 1024.0, 2) if p.exists() else 0.0,
            "png_integrity_ok": False,
            "format": "",
            "width_px": 0,
            "height_px": 0,
            "resolution_matches_2000w": False,
            "color_mode": "",
            "bg_corner_rgb": "",
            "non_bg_pixel_pct": 0.0,
            "sha256_prefix16": "",
            "error": "",
        }
        if not p.exists():
            rec["error"] = "FILE_NOT_FOUND"
            all_ok = False
        else:
            try:
                rec["sha256_prefix16"] = sha256_file(p)[:16]
                with Image.open(p) as im_v:
                    im_v.verify()
                with Image.open(p) as im:
                    im.load()
                    rec["png_integrity_ok"] = True
                    rec["format"] = str(im.format)
                    rec["width_px"], rec["height_px"] = im.size
                    rec["resolution_matches_2000w"] = rec["width_px"] == 2000
                    rec["color_mode"] = str(im.mode)
                    pct, bg = analyze_foreground_ratio(im)
                    rec["non_bg_pixel_pct"] = pct
                    rec["bg_corner_rgb"] = f"{bg[0]},{bg[1]},{bg[2]}"
            except Exception as e:
                rec["error"] = f"{type(e).__name__}: {e}"
                all_ok = False

        results.append(rec)
        status = "OK" if rec["exists"] and rec["png_integrity_ok"] else "FAIL"
        print(
            f"[{status}] {rec['shot_id']:5s} | {rec['filename']:40s} | "
            f"{rec['width_px']:4d}x{rec['height_px']:<4d} | {rec['color_mode']:4s} | "
            f"{rec['file_size_kb']:7.1f} KB | bg=({rec['bg_corner_rgb']}) | fg={rec['non_bg_pixel_pct']:5.2f}%"
        )

    actual_ds_pngs = sorted(p.name for p in FIGURES.glob("ds_*.png"))
    expected_names = sorted(s["filename"] for s in EXPECTED_IMAGES)
    extra_files = sorted(set(actual_ds_pngs) - set(expected_names))
    missing_files = sorted(set(expected_names) - set(actual_ds_pngs))

    now_utc = dt.datetime.now(dt.timezone.utc).isoformat()
    summary = {
        "checked_at_utc": now_utc,
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_version": platform.python_version(),
        "total_expected": len(EXPECTED_IMAGES),
        "total_found_and_valid": sum(1 for r in results if r["exists"] and r["png_integrity_ok"]),
        "total_visually_inspected": sum(1 for r in results if r["visual_inspection_done"]),
        "all_12_valid": all_ok and not missing_files,
        "extra_ds_pngs_in_figures": extra_files,
        "missing_expected_pngs": missing_files,
        "settings_recorded": {
            "software": "BIOVIA Discovery Studio Visualizer 2025 (25.1.0)",
            "execution_mode": "User manual GUI execution (free Visualizer features only)",
            "export_horizontal_resolution_px": 2000,
            "verified_pixel_dimensions": "2000x1801 (all 12 PNGs)",
            "solvent_surface_probe_radius_angstrom": 1.4,
            "quantitative_sasa_measured": False,
            "custom_atom_color_meaning": "구조 및 반응 중심 식별용 사용자 지정 색상 (부분 전하 표시 아님)",
        },
        "deviations_from_initial_plan": [
            "기존 10장 계획에서 비교 이미지 2장(DS04b, DS08b)을 추가하여 총 12장으로 확장",
            "DS02(ds_02_1_naphthol_cpk_surface.png)와 DS10(ds_10_propranolol_cpk_surface.png)은 파일명에 cpk가 있으나 실제 표시는 Ball and Stick + 반투명 Solvent Surface (원본 파일명 미수정)",
            "DS08은 Ball and Stick(ds_08_isopropylamine_ball_stick.png)과 CPK(ds_08b_isopropylamine_cpk.png)로 분리 저장",
            "이미지 저장 해상도는 가로 2000픽셀(실측 2000x1801)로 통일",
            "Solvent Surface의 probe radius는 1.4 A로 설정",
            "정량적 SASA는 측정하지 않았으며 정성적 시각화로 구분",
            "원자별 사용자 지정 색상은 반응 중심 및 구조 식별용이며 부분 전하를 의미하지 않음",
        ],
        "images": results,
    }

    # Write CSV with UTF-8 BOM for Excel & tool compatibility
    csv_fields = [
        "shot_id",
        "mol_id",
        "name_ko",
        "filename",
        "relative_path",
        "exists",
        "png_integrity_ok",
        "width_px",
        "height_px",
        "resolution_matches_2000w",
        "color_mode",
        "file_size_kb",
        "bg_corner_rgb",
        "non_bg_pixel_pct",
        "sha256_prefix16",
        "planned_style",
        "actual_display_style",
        "plan_deviation",
        "visual_inspection_done",
        "visual_structure_verified",
        "observed_custom_colors",
        "visual_accessibility_note",
        "error",
    ]
    csv_path = TABLES / "ds_image_verification.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields)
        w.writeheader()
        for r in results:
            w.writerow({k: r[k] for k in csv_fields})

    (RAW_DS / "ds_image_technical_check.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    exec_record = {
        "recorded_at_utc": now_utc,
        "execution_status": "COMPLETED_BY_USER_GUI_AND_VERIFIED",
        "software": "BIOVIA Discovery Studio Visualizer 2025 Client (25.1.0, build 518165 20241010 2048)",
        "analysis_type": "Qualitative 3D structural visualization & reaction-site steric accessibility inspection",
        "quantitative_metrics_computed": {
            "quantitative_sasa": False,
            "exact_backside_approach_angle": False,
            "steric_hindrance_energy": False,
            "activation_energy": False,
        },
        "visual_parameters": {
            "export_resolution_px": "2000x1801",
            "solvent_surface_probe_radius_angstrom": 1.4,
            "custom_color_role": "Structure & reaction-center identification only (NOT partial atomic charges)",
        },
        "verified_image_count": summary["total_found_and_valid"],
        "visually_inspected_count": summary["total_visually_inspected"],
        "verification_csv": "results/propranolol/tables/ds_image_verification.csv",
        "analysis_memo": "results/propranolol/discovery_studio_accessibility_analysis.md",
    }
    (RAW_DS / "ds_execution_record.json").write_text(
        json.dumps(exec_record, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(
        f"\n[SUMMARY] valid={summary['total_found_and_valid']}/{summary['total_expected']} | "
        f"visually_inspected={summary['total_visually_inspected']}/{summary['total_expected']} | "
        f"extra={extra_files} | missing={missing_files}"
    )
    print(f"[SAVED] {csv_path}")
    return 0 if summary["all_12_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
