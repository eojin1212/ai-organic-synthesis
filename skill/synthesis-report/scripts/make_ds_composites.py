#!/usr/bin/env python
"""Generate 3 publication-grade composite figures from user-captured BIOVIA Discovery Studio 2025 PNGs.

Strictly READ-ONLY on all 12 original Discovery Studio PNGs (never modifies originals).
Preserves exact molecular geometry, custom atom colors, display style, and aspect ratio.
Uses Times New Roman (with Malgun Gothic fallback for Korean glyphs), pure white background,
safe bounding-box cropping without clipping any atom/surface, and clear disclaimers.

Outputs (inside <project_root>/results/propranolol/figures/ by default, or --outdir):
  1. ds_step1_accessibility_composite.png  (DS03, DS04, DS04b)
  2. ds_step2_accessibility_composite.png  (DS05, DS06, DS08b)
  3. ds_all_molecules_composite.png        (DS01, DS03, DS05, DS08, DS09 + color legend panel)
  4. ds_composite_captions.md              (figure captions & interpretation disclaimers)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


def find_project_root() -> Path:
    """Resolve final-project root relative to this script (skill/synthesis-report/scripts/)."""
    return Path(__file__).resolve().parents[3]


def crop_white_margin_preserve_aspect(img: Image.Image, pad_frac: float = 0.08, bg_thresh: int = 248) -> Image.Image:
    """Trim excess white border while preserving exact aspect ratio and adding safe padding."""
    rgb = img.convert("RGB")
    arr = np.asarray(rgb)
    mask = np.any(arr < bg_thresh, axis=2)
    if not np.any(mask):
        return rgb
    ys, xs = np.where(mask)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    w_box = x1 - x0 + 1
    h_box = y1 - y0 + 1
    side = max(w_box, h_box)
    pad = int(round(side * pad_frac))
    # Create clean square white canvas centered on the molecule bbox (zero aspect distortion!)
    canvas_size = side + 2 * pad
    canvas = Image.new("RGB", (canvas_size, canvas_size), (255, 255, 255))
    cropped = rgb.crop((x0, y0, x1 + 1, y1 + 1))
    paste_x = (canvas_size - w_box) // 2
    paste_y = (canvas_size - h_box) // 2
    canvas.paste(cropped, (paste_x, paste_y))
    return canvas


def setup_fonts() -> None:
    plt.rcParams["font.family"] = ["Times New Roman", "Malgun Gothic"]
    plt.rcParams["axes.unicode_minus"] = False


def make_3panel_composite(
    panels: list[tuple[Path, str, str]],
    suptitle: str,
    footnote: str,
    out_path: Path,
) -> None:
    setup_fonts()
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 5.2), dpi=300, facecolor="white")
    for ax, (img_path, tag, subtitle) in zip(axes, panels):
        ax.set_facecolor("white")
        with Image.open(img_path) as im:
            sq = crop_white_margin_preserve_aspect(im, pad_frac=0.09)
        ax.imshow(sq, interpolation="lanczos")
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#CBD5E0")
            sp.set_linewidth(0.9)
        ax.text(
            0.03, 0.97, tag,
            transform=ax.transAxes,
            ha="left", va="top",
            fontsize=13.0, fontweight="bold", color="#1A202C",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E0", lw=0.7, alpha=0.92),
        )
        ax.set_xlabel(subtitle, fontsize=10.2, fontweight="bold", color="#1A202C", labelpad=8)

    fig.suptitle(suptitle, fontsize=13.2, fontweight="bold", color="#1A202C", y=0.96)
    fig.text(0.5, 0.015, footnote, ha="center", va="bottom", fontsize=8.6, color="#4A5568", linespacing=1.35)
    fig.subplots_adjust(left=0.025, right=0.975, top=0.86, bottom=0.22, wspace=0.08)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)


def make_5mol_composite(
    panels: list[tuple[Path, str, str]],
    out_path: Path,
) -> None:
    setup_fonts()
    fig, axes = plt.subplots(2, 3, figsize=(13.2, 8.8), dpi=300, facecolor="white")
    flat_axes = list(axes.flat)

    for ax, (img_path, tag, subtitle) in zip(flat_axes[:5], panels):
        ax.set_facecolor("white")
        with Image.open(img_path) as im:
            sq = crop_white_margin_preserve_aspect(im, pad_frac=0.09)
        ax.imshow(sq, interpolation="lanczos")
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#CBD5E0")
            sp.set_linewidth(0.9)
        ax.text(
            0.03, 0.97, tag,
            transform=ax.transAxes,
            ha="left", va="top",
            fontsize=12.5, fontweight="bold", color="#1A202C",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#CBD5E0", lw=0.7, alpha=0.92),
        )
        ax.set_xlabel(subtitle, fontsize=10.0, fontweight="bold", color="#1A202C", labelpad=7)

    # Bottom-right (6th) panel: clean academic color & interpretation legend
    ax_leg = flat_axes[5]
    ax_leg.set_facecolor("#F8FAFC")
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.set_aspect("equal")
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])
    for sp in ax_leg.spines.values():
        sp.set_edgecolor("#CBD5E0")
        sp.set_linewidth(0.9)

    legend_text = (
        "Color & Visualization Guide\n"
        "(BIOVIA Discovery Studio 2025)\n\n"
        "• Source 3D geometry:\n"
        "  MOPAC 23.2.5 PM7 optimized\n"
        "  single conformer (R-form for chiral)\n\n"
        "• Custom Atom Color Marks:\n"
        "  - Orange: Electrophilic / chiral C\n"
        "  - Blue / Cyan: Terminal/internal C or N\n"
        "  - Red: Hydroxyl / epoxide O\n"
        "  - Purple: Aryl ether O\n"
        "  - Green: Leaving group Cl\n"
        "  - Yellow: Methine C (isopropylamine)\n\n"
        "* Important Disclaimer:\n"
        "  Custom colors identify reaction\n"
        "  centers ONLY; they do NOT denote\n"
        "  default element colors or partial\n"
        "  atomic charges."
    )
    ax_leg.text(
        0.07, 0.94, legend_text,
        ha="left", va="top",
        fontsize=8.9, color="#2D3748", linespacing=1.32,
    )

    fig.suptitle(
        "BIOVIA Discovery Studio 2025: 3D Ball-and-Stick Structures of All 5 Route Molecules",
        fontsize=13.2, fontweight="bold", color="#1A202C", y=0.97,
    )
    fig.text(
        0.5, 0.015,
        "Note: Qualitative 3D visualization of MOPAC PM7 single-conformer structures. "
        "Custom atom colors distinguish structural roles/reaction centers only (not partial charges or element standards).",
        ha="center", va="bottom", fontsize=8.4, color="#4A5568",
    )
    fig.subplots_adjust(left=0.025, right=0.975, top=0.91, bottom=0.09, wspace=0.08, hspace=0.22)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)


def write_captions_md(out_dir: Path) -> Path:
    md = """# Discovery Studio 보고서용 복합 그림 3종 설명 (Captions & Disclaimers)

> **제작 원칙:** 기존 사용자가 Discovery Studio Visualizer 2025에서 직접 저장한 12장 원본 PNG를 수정 없이 그대로 불러와(원본 분자 구조·원자 색상·표시 방식·종횡비 유지) A4 보고서(20쪽 이하)에 가독성 높게 배치할 수 있도록 복합 그림 3종으로 구성했습니다.

---

## 1. 복합 그림 A — 1단계 반응의 입체 접근성 비교 (`ds_step1_accessibility_composite.png`)
- **구성 패널:**
  - **(a)** `DS03` — 에피클로로히드린 (Ball and Stick): `C1(CH2-Cl, 주황)`, `Cl1(초록)`, `C2(내부 CH, 하늘)`, `C3(에폭사이드 말단 CH2, 진파랑)`, `O1(빨강)` 배치 확인.
  - **(b)** `DS04` — `C1 (CH2-Cl)` 접근 시점 (CPK): 초록 `Cl1`이 뒤쪽에 놓인 관찰 방향에서 주황 `C1` 표면이 두 수소 사이에 상대적으로 열려 있음.
  - **(c)** `DS04b` — 진파랑 말단 `C3`가 전면에 보이는 CPK 투영. (b)와 관찰 방향이 달라 노출 면적의 직접 비교나 경로 우세 판정은 불가능하다.
- **해석 주의사항:** 본 그림은 정성적 3D 시각화이며, 정확한 후면 접근 각도·입체장애 에너지·정량 SASA를 측정한 결과가 아닙니다. 원자별 사용자 지정 색상은 반응 중심 구분 표식이며 원소 고유 색상이나 부분 전하를 나타내지 않습니다.

## 2. 복합 그림 B — 2단계 반응의 입체 접근성 비교 (`ds_step2_accessibility_composite.png`)
- **구성 패널:**
  - **(a)** `DS05` — 1-나프틸 글리시딜 에터 (Ball and Stick): 나프탈렌 고리–에터 산소(`O1`, 보라)–에폭사이드 고리(`C8` 말단 주황, `C7` 내부 파랑, `O2` 빨강) 구조 확인.
  - **(b)** `DS06` — 후면 접근을 고려한 CPK 관찰 방향. 주황 말단 `C8`은 우상단에 보이며 파랑 내부 `C7`은 회색 구들과 겹쳐 일부만 보인다. 가림의 원인별 기여는 분리하지 않았다.
  - **(c)** `DS08b` — 이소프로필아민 (CPK): 파랑 친핵성 질소(`N1`) 상단은 열려 있으나 바로 아래 두 메틸기의 반데르발스 부피가 노랑 메틴 탄소(`C2`)를 감싸 일정한 입체 크기를 형성함.
- **해석 주의사항:** `(b)`는 정확한 후면 접근 각도를 측정한 것이 아니라 후면 접근 방향을 고려해 회전 관찰한 정성적 CPK 결과입니다. 시각적 노출 정도만으로 실제 반응 선택성·속도·수율을 입증할 수 없으며, MOPAC PM7 기상 단일 입체배좌(R형) 기준입니다. 사용자 지정 색상은 원소 고유 색상이나 부분 전하를 의미하지 않습니다.

## 3. 복합 그림 C — 합성 경로 전체 5개 물질 3D 구조 비교 (`ds_all_molecules_composite.png`)
- **구성 패널:** `(a)` 1-나프톨 (`DS01`), `(b)` 에피클로로히드린 (`DS03`), `(c)` 1-나프틸 글리시딜 에터 (`DS05`), `(d)` 이소프로필아민 (`DS08`), `(e)` 프로프라놀롤 자유염기 (`DS09`)의 Ball and Stick 3D 구조와 우측 하단 색상·해석 범례 패널.
- **해석 주의사항:** 5개 구조 모두 MOPAC 23.2.5 PM7 최적화 단일 입체배좌 좌표에 기존 RDKit 결합 정보를 보존해 시각화한 결과이며, 사용자 지정 색상은 반응 중심 식별 전용으로 원소 고유 색상이나 부분 전하를 나타내지 않습니다.
"""
    p = out_dir / "ds_composite_captions.md"
    p.write_text(md, encoding="utf-8")
    return p


def main() -> int:
    root = find_project_root()
    parser = argparse.ArgumentParser(description="Build 3 report-ready Discovery Studio composite PNGs.")
    parser.add_argument(
        "--figures-dir",
        type=Path,
        default=root / "results" / "propranolol" / "figures",
        help="Directory containing the 12 original Discovery Studio ds_*.png files.",
    )
    parser.add_argument(
        "--outdir",
        type=Path,
        default=root / "results" / "propranolol" / "figures",
        help="Output directory for the 3 composite PNGs and captions markdown.",
    )
    args = parser.parse_args()

    fig_dir: Path = args.figures_dir
    out_dir: Path = args.outdir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Verify all required original PNGs exist before rendering
    req_names = [
        "ds_01_1_naphthol_ball_stick.png",
        "ds_03_epichlorohydrin_ball_stick.png",
        "ds_04_epichlorohydrin_cpk_access.png",
        "ds_04b_epichlorohydrin_cpk_access.png",
        "ds_05_glycidyl_ether_ball_stick.png",
        "ds_06_glycidyl_ether_cpk_backside.png",
        "ds_08_isopropylamine_ball_stick.png",
        "ds_08b_isopropylamine_cpk.png",
        "ds_09_propranolol_ball_stick.png",
    ]
    missing = [n for n in req_names if not (fig_dir / n).exists()]
    if missing:
        print(f"[ERROR] Missing required Discovery Studio PNGs in {fig_dir}: {missing}")
        return 1

    out_a = out_dir / "ds_step1_accessibility_composite.png"
    make_3panel_composite(
        panels=[
            (fig_dir / "ds_03_epichlorohydrin_ball_stick.png", "(a)", "DS03: Epichlorohydrin\n(Ball-and-Stick)"),
            (fig_dir / "ds_04_epichlorohydrin_cpk_access.png", "(b)", "DS04: C1 (CH2-Cl) View\n(CPK Space-Filling)"),
            (fig_dir / "ds_04b_epichlorohydrin_cpk_access.png", "(c)", "DS04b: C3 (Epoxide Terminal) View\n(CPK Space-Filling)"),
        ],
        suptitle="Step 1 Electrophile (Epichlorohydrin): Qualitative 3D Steric Accessibility Comparison",
        footnote=(
            "Qualitative 3D observation only (no measured approach angle, steric energy, or SASA; single MOPAC PM7 conformer).\n"
            "Custom colors (C1 orange, Cl1 green, C2 cyan, C3 blue, O1 red) identify reaction centers only, NOT element defaults or partial charges."
        ),
        out_path=out_a,
    )

    out_b = out_dir / "ds_step2_accessibility_composite.png"
    make_3panel_composite(
        panels=[
            (fig_dir / "ds_05_glycidyl_ether_ball_stick.png", "(a)", "DS05: 1-Naphthyl Glycidyl Ether\n(Ball-and-Stick)"),
            (fig_dir / "ds_06_glycidyl_ether_cpk_backside.png", "(b)", "DS06: Terminal C8 vs Internal C7\n(CPK Backside-Oriented View)"),
            (fig_dir / "ds_08b_isopropylamine_cpk.png", "(c)", "DS08b: Isopropylamine Nucleophile\n(CPK Space-Filling)"),
        ],
        suptitle="Step 2 Substrate & Nucleophile: Qualitative 3D Spatial Exposure Comparison",
        footnote=(
            "Qualitative observation from backside-oriented viewing direction (no measured approach angle, SASA, or activation energy; single MOPAC PM7 conformer).\n"
            "Custom colors (C8 orange, C7 blue, O2 red, O1 purple, N1 blue, C2 yellow) identify reaction centers only, NOT element defaults or partial charges."
        ),
        out_path=out_b,
    )

    out_c = out_dir / "ds_all_molecules_composite.png"
    make_5mol_composite(
        panels=[
            (fig_dir / "ds_01_1_naphthol_ball_stick.png", "(a)", "DS01: 1-Naphthol\n(Step 1 Nucleophile)"),
            (fig_dir / "ds_03_epichlorohydrin_ball_stick.png", "(b)", "DS03: Epichlorohydrin\n(Step 1 Electrophile)"),
            (fig_dir / "ds_05_glycidyl_ether_ball_stick.png", "(c)", "DS05: 1-Naphthyl Glycidyl Ether\n(Intermediate / Step 2 Substrate)"),
            (fig_dir / "ds_08_isopropylamine_ball_stick.png", "(d)", "DS08: Isopropylamine\n(Step 2 Nucleophile)"),
            (fig_dir / "ds_09_propranolol_ball_stick.png", "(e)", "DS09: Propranolol (Free Base)\n(Final Product)"),
        ],
        out_path=out_c,
    )

    cap_md = write_captions_md(out_dir)
    for p in (out_a, out_b, out_c, cap_md):
        print(f"[SAVED] {p.name} ({p.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
