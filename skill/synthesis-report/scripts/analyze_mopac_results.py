#!/usr/bin/env python
"""Analyze real MOPAC 23.2.5 PM7 outputs for the 5 Propranolol route molecules and create plots/figures.

Reads ONLY real calculation outputs from final-project/results/propranolol/raw/mopac/mopac_summary.json.
Does NOT fabricate any orbital or electron density surface images.

Generates strictly inside final-project/results/propranolol/:
  - figures/mopac_3d_optimized_structures.png   (Real MOPAC PM7-optimized 3D XYZ ball-and-stick plots)
  - figures/mopac_homo_lumo_energies.png        (HOMO & LUMO energy comparison bar/level chart)
  - figures/mopac_homo_lumo_gap.png             (HOMO-LUMO energy gap comparison chart)
  - figures/mopac_partial_charges_viz.png       (Real MOPAC net atomic charges mapped onto RDKit 2D structures)
  - mopac_quantum_analysis.md                   (Verification, interpretation, and strict scientific limits)
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from project_paths import PROJECT, saved, font_path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D


FINAL = PROJECT
RES = FINAL / "results" / "propranolol"
RAW_MOPAC = RES / "raw" / "mopac"
FIGS = RES / "figures"

FONT_REG = font_path()
FONT_BOLD = font_path(bold=True)

from matplotlib import font_manager
font_manager.fontManager.addfont(str(font_path()))
plt.rcParams["font.family"] = font_manager.FontProperties(fname=str(font_path())).get_name()
plt.rcParams["axes.unicode_minus"] = False

CPK_COLORS = {
    "C": "#334155",
    "H": "#CBD5E1",
    "O": "#DC2626",
    "N": "#2563EB",
    "Cl": "#16A34A",
}
ATOM_SIZES = {"C": 130, "H": 55, "O": 145, "N": 140, "Cl": 175}
COV_RADII = {"C": 0.76, "H": 0.31, "O": 0.66, "N": 0.71, "Cl": 1.02}


def plot_3d_structures(molecules: list[dict], out_png: Path) -> None:
    fig = plt.figure(figsize=(16.5, 9.5), dpi=220, facecolor="white")
    fig.suptitle(
        "MOPAC 23.2.5 (PM7 PRECISE) 최적화 3차원 분자 구조 (실제 계산 XYZ 좌표 기반)",
        fontsize=17,
        fontweight="bold",
        color="#162B48",
        y=0.97,
    )

    positions = [(2, 3, 1), (2, 3, 2), (2, 3, 3), (2, 3, 4), (2, 3, 5)]
    for mol_rec, (r, c, idx) in zip(molecules, positions):
        ax = fig.add_subplot(r, c, idx, projection="3d")
        coords = mol_rec["results"]["optimized_coordinates"]
        xyz = np.array([[a["x"], a["y"], a["z"]] for a in coords], dtype=float)
        # Center coordinates for clean viewing
        xyz = xyz - xyz.mean(axis=0)
        elems = [a["element"] for a in coords]

        # Draw covalent bonds based on covalent radii tolerance
        n = len(coords)
        for i in range(n):
            for j in range(i + 1, n):
                dist = float(np.linalg.norm(xyz[i] - xyz[j]))
                cutoff = (COV_RADII.get(elems[i], 0.75) + COV_RADII.get(elems[j], 0.75)) * 1.25
                if 0.4 < dist <= cutoff:
                    ax.plot(
                        [xyz[i, 0], xyz[j, 0]],
                        [xyz[i, 1], xyz[j, 1]],
                        [xyz[i, 2], xyz[j, 2]],
                        color="#64748B",
                        linewidth=2.0,
                        zorder=1,
                    )

        # Draw atoms
        for i in range(n):
            el = elems[i]
            ax.scatter(
                xyz[i, 0],
                xyz[i, 1],
                xyz[i, 2],
                color=CPK_COLORS.get(el, "#64748B"),
                s=ATOM_SIZES.get(el, 100),
                edgecolors="#0F172A",
                linewidths=0.6,
                depthshade=True,
                zorder=3,
            )

        max_range = max(float(np.abs(xyz).max()), 1.5) * 1.15
        ax.set_xlim(-max_range, max_range)
        ax.set_ylim(-max_range, max_range)
        ax.set_zlim(-max_range, max_range)
        ax.set_box_aspect([1, 1, 1])
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_zticks([])
        ax.xaxis.pane.fill = False
        ax.yaxis.pane.fill = False
        ax.zaxis.pane.fill = False
        ax.grid(False)
        ax.view_init(elev=22, azim=38)

        res = mol_rec["results"]
        ax.set_title(
            f"{mol_rec['name_ko']} ({mol_rec['rdkit_3d_init']['formula']})\n"
            f"HoF: {res['heat_of_formation_kcal_mol']:.2f} kcal/mol | μ: {res['dipole_debye']:.2f} D",
            fontsize=11.5,
            fontweight="bold",
            color="#162B48",
            pad=6,
        )

    # 6th panel: clean element legend & protocol summary
    ax_leg = fig.add_subplot(2, 3, 6)
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")
    ax_leg.text(0.05, 0.90, "원소 색상 범례 (CPK 표준)", fontsize=13, fontweight="bold", color="#162B48")
    legend_items = [
        ("C (탄소)", CPK_COLORS["C"]),
        ("H (수소)", CPK_COLORS["H"]),
        ("O (산소)", CPK_COLORS["O"]),
        ("N (질소)", CPK_COLORS["N"]),
        ("Cl (염소)", CPK_COLORS["Cl"]),
    ]
    y = 0.78
    for lbl, col in legend_items:
        ax_leg.scatter([0.10], [y], color=col, s=160, edgecolors="#0F172A", linewidths=0.8)
        ax_leg.text(0.19, y - 0.015, lbl, fontsize=11.5, color="#1E293B")
        y -= 0.10

    note = (
        "계산 조건 요약\n"
        "- 프로그램: MOPAC 23.2.5 (PM7 PRECISE)\n"
        "- 상태: 기체상 중성 분자 (전하 0, 단일항)\n"
        "- 초기 구조: RDKit ETKDGv3 (20개) -> MMFF94 최저 에너지\n"
        "- 5개 분자 모두 구조 최적화 정상 수렴 확인\n"
        "- 오비탈/전자밀도 표면은 임의 생성하지 않음"
    )
    ax_leg.text(
        0.04,
        0.03,
        note,
        fontsize=9.5,
        color="#334155",
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#F1F5F9", edgecolor="#CBD5E1"),
    )

    fig.subplots_adjust(left=0.03, right=0.97, top=0.89, bottom=0.04, wspace=0.14, hspace=0.22)
    fig.savefig(out_png)
    plt.close(fig)


def plot_homo_lumo_energies(molecules: list[dict], out_png: Path) -> None:
    names = [m["name_ko"] for m in molecules]
    homos = [m["results"]["homo_ev"] for m in molecules]
    lumos = [m["results"]["lumo_ev"] for m in molecules]
    x = np.arange(len(names))

    fig, ax = plt.subplots(figsize=(10.5, 5.8), dpi=220, facecolor="white")
    w = 0.36
    b1 = ax.bar(x - w / 2, homos, w, color="#006D70", label="HOMO 에너지 (eV) — 전자가 채워진 가장 높은 궤도")
    b2 = ax.bar(x + w / 2, lumos, w, color="#D97706", label="LUMO 에너지 (eV) — 전자가 비어 있는 가장 낮은 궤도")

    ax.axhline(0.0, color="#334155", linewidth=1.0, linestyle="--")
    for bar, val in zip(b1, homos):
        offset = -0.35 if val < 0 else 0.25
        va = "top" if val < 0 else "bottom"
        ax.text(bar.get_x() + bar.get_width() / 2, val + offset, f"{val:.3f}", ha="center", va=va, fontsize=9.5, fontweight="bold", color="#006D70")
    for bar, val in zip(b2, lumos):
        offset = -0.35 if val < 0 else 0.25
        va = "top" if val < 0 else "bottom"
        ax.text(bar.get_x() + bar.get_width() / 2, val + offset, f"{val:.3f}", ha="center", va=va, fontsize=9.5, fontweight="bold", color="#B45309")

    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=10.5, fontweight="bold")
    ax.set_ylabel("궤도 에너지 (eV)", fontsize=11, fontweight="bold")
    ax.set_title("MOPAC 23.2.5 (PM7 PRECISE) 물질별 HOMO 및 LUMO 에너지 비교", fontsize=13.5, fontweight="bold", color="#162B48", pad=12)
    ymin = min(homos) - 2.0
    ymax = max(lumos) + 2.0
    ax.set_ylim(ymin, ymax)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.legend(frameon=False, loc="upper left", fontsize=9.8)
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def plot_homo_lumo_gap(molecules: list[dict], out_png: Path) -> None:
    names = [m["name_ko"] for m in molecules]
    gaps = [m["results"]["homo_lumo_gap_ev"] for m in molecules]
    colors = ["#644D99", "#006D70", "#0EA5E9", "#006D70", "#0EA5E9"]
    x = np.arange(len(names))

    fig, ax = plt.subplots(figsize=(10.2, 5.2), dpi=220, facecolor="white")
    bars = ax.bar(x, gaps, width=0.52, color=colors, edgecolor="#1E293B", linewidth=0.7)
    for bar, g in zip(bars, gaps):
        ax.text(bar.get_x() + bar.get_width() / 2, g + 0.25, f"{g:.3f} eV", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color="#162B48")

    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=10.5, fontweight="bold")
    ax.set_ylabel("HOMO-LUMO 에너지 간격 ΔE (eV)", fontsize=11, fontweight="bold")
    ax.set_title("MOPAC 23.2.5 (PM7 PRECISE) 물질별 HOMO-LUMO 에너지 간격 비교 (ΔE = LUMO - HOMO)", fontsize=13, fontweight="bold", color="#162B48", pad=12)
    ax.set_ylim(0, max(gaps) + 2.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    by_id = {m["mol_id"]: m["results"] for m in molecules}
    ax.text(
        0.01,
        0.93,
        f"※ 나프탈렌 방향족 고리를 가진 3개 물질(프로프라놀롤 {by_id['propranolol']['homo_lumo_gap_ev']:.3f} / 1-나프톨 {by_id['1_naphthol']['homo_lumo_gap_ev']:.3f} / 글리시딜 에터 {by_id['1_naphthyl_glycidyl_ether']['homo_lumo_gap_ev']:.3f} eV)은\n"
        "   지방족 두 물질보다 간격이 작음. π 공액의 기여는 가능한 해석이며 직접 검증하지 않았음.",
        transform=ax.transAxes,
        fontsize=8.8,
        color="#475569",
        va="top",
    )
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def render_annotated_charge_2d(smiles: str, charges: list[dict], size=(500, 340)) -> Image.Image:
    """Render 2D RDKit structure annotated with REAL MOPAC net atomic charges on heavy atoms."""
    mol = Chem.MolFromSmiles(smiles)
    AllChem.Compute2DCoords(mol)
    n_heavy = mol.GetNumAtoms()
    # Heavy atom indices 0..n_heavy-1 correspond 1:1 to MOPAC atoms 1..n_heavy (RDKit AddHs appends H at the end!)
    highlight_atoms = []
    highlight_colors = {}
    for idx in range(n_heavy):
        q = charges[idx]["net_charge"]
        mol.GetAtomWithIdx(idx).SetProp("atomNote", f"{q:+.2f}")
        if abs(q) >= 0.15:
            highlight_atoms.append(idx)
            # Red tint for negative charge (electron-rich), Blue tint for positive charge (electron-poor)
            if q < 0:
                intensity = min(abs(q) / 0.65, 1.0)
                highlight_colors[idx] = (1.0, 1.0 - 0.55 * intensity, 1.0 - 0.55 * intensity)
            else:
                intensity = min(abs(q) / 0.65, 1.0)
                highlight_colors[idx] = (1.0 - 0.55 * intensity, 1.0 - 0.35 * intensity, 1.0)

    drawer = rdMolDraw2D.MolDraw2DCairo(size[0], size[1])
    opts = drawer.drawOptions()
    opts.annotationFontScale = 0.72
    opts.addAtomIndices = False
    drawer.DrawMolecule(mol, highlightAtoms=highlight_atoms, highlightAtomColors=highlight_colors)
    drawer.FinishDrawing()
    from io import BytesIO

    return Image.open(BytesIO(drawer.GetDrawingText())).convert("RGB")


def plot_partial_charges(molecules: list[dict], out_png: Path) -> None:
    cw, ch = 500, 340
    pad, gap_x, gap_y = 26, 20, 24
    title_h = 92
    cap_h = 84
    cell_h = ch + cap_h
    width = 2 * pad + 3 * cw + 2 * gap_x
    height = title_h + 2 * cell_h + gap_y + pad

    img = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(img)
    f_title = ImageFont.truetype(str(FONT_BOLD), 28)
    f_sub = ImageFont.truetype(str(FONT_REG), 18)
    f_name = ImageFont.truetype(str(FONT_BOLD), 21)
    f_small = ImageFont.truetype(str(FONT_REG), 16)

    d.rectangle([0, 0, width, title_h - 10], fill="#EEF6F6")
    d.text((pad, 14), "MOPAC 23.2.5 (PM7) 비수소 원자별 실제 부분 전하(Net Atomic Charge) 시각화", font=f_title, fill="#162B48")
    d.text(
        (pad, 52),
        "배경 강조: 빨강은 음, 파랑은 양 (반올림 전 |q| ≥ 0.15 e)   |   원소 기호 색과 구별   |   반응성·선택성의 판정 기준이 아님",
        font=f_sub,
        fill="#47596B",
    )

    grid_coords = [
        (pad, title_h),
        (pad + cw + gap_x, title_h),
        (pad + 2 * (cw + gap_x), title_h),
        (pad, title_h + cell_h + gap_y),
        (pad + cw + gap_x, title_h + cell_h + gap_y),
    ]

    for mol_rec, (gx, gy) in zip(molecules, grid_coords):
        smi = mol_rec["rdkit_3d_init"]["canonical_smiles"]
        charges = mol_rec["results"]["atomic_charges"]
        sub_img = render_annotated_charge_2d(smi, charges, size=(cw, ch))
        img.paste(sub_img, (gx, gy))
        d.rectangle([gx, gy, gx + cw, gy + cell_h], outline="#CBD5E1", width=2)

        qmin = mol_rec["results"]["min_charge"]
        qmax = mol_rec["results"]["max_charge"]
        # Also find most positive heavy atom
        n_heavy = Chem.MolFromSmiles(smi).GetNumAtoms()
        heavy_charges = charges[:n_heavy]
        h_min = min(heavy_charges, key=lambda x: x["net_charge"])
        h_max = max(heavy_charges, key=lambda x: x["net_charge"])

        d.text((gx + 14, gy + ch + 8), f"{mol_rec['name_ko']} ({mol_rec['role_in_route']})", font=f_name, fill="#162B48")
        d.text(
            (gx + 14, gy + ch + 38),
            f"비수소 최소 전하: {h_min['element']}{h_min['atom_no']} ({h_min['net_charge']:+.3f} e) | 최대: {h_max['element']}{h_max['atom_no']} ({h_max['net_charge']:+.3f} e)",
            font=f_small,
            fill="#334155",
        )
        d.text(
            (gx + 14, gy + ch + 60),
            f"전체 원자(수소 포함) 범위: {qmin['net_charge']:+.3f} ~ {qmax['net_charge']:+.3f} e (합계 {mol_rec['results']['charge_sum']:+.4f} e)",
            font=f_small,
            fill="#64748B",
        )

    # 6th slot: explanation card
    gx, gy = pad + 2 * (cw + gap_x), title_h + cell_h + gap_y
    d.rectangle([gx, gy, gx + cw, gy + cell_h], fill="#F8FAFC", outline="#CBD5E1", width=2)
    d.text((gx + 20, gy + 24), "부분 전하 해석 안내 (중요)", font=f_name, fill="#162B48")
    notes = [
        "1. 숫자는 MOPAC PM7이 계산한 실제",
        "   원자별 알짜 부분 전하(Net Charge)입니다.",
        "2. 음전하(-)가 큰 산소(O)·질소(N)는 전자가",
        "   풍부하며, 양전하(+)가 큰 탄소는 전자가",
        "   부족한 경향을 보여줍니다.",
        "3. 단, 본 값은 기체상 중성 단일 분자의",
        "   정적 바닥상태 계산이며 용매·염기·전이상태",
        "   효과는 포함되지 않았습니다.",
        "4. HOMO/LUMO 3D 오비탈 표면과 전자밀도",
        "   표면은 별도 계산·렌더링하지 않았으므로",
        "   임의로 그려 넣지 않았습니다.",
    ]
    ny = gy + 66
    for ln in notes:
        d.text((gx + 20, ny), ln, font=f_small, fill="#334155")
        ny += 28

    img.save(out_png)


def write_analysis_memo(data: dict, out_md: Path) -> None:
    mols = data["molecules"]
    by_id = {m["mol_id"]: m["results"] for m in mols}
    rows_md = []
    for m in mols:
        r = m["results"]
        rd = m["rdkit_3d_init"]
        ch = ", ".join(f"C{c['atom_idx']+1}({c['label']})" for c in rd["selected_3d_chiral_centers"]) or "비카이랄"
        gap_check = round(r["lumo_ev"] - r["homo_ev"], 4)
        opt_note = "L-BFGS (Herbert)" if m["mol_id"] == "propranolol" else "EF (<0.05)"
        rows_md.append(
            f"| {m['name_ko']} | `{rd['formula']}` | {ch} | {opt_note} (`{r['gradient_norm']:.5f}`) | "
            f"{r['heat_of_formation_kcal_mol']:.2f} | {r['homo_ev']:.3f} | {r['lumo_ev']:.3f} | "
            f"{gap_check:.3f} | {r['dipole_debye']:.3f} |"
        )

    md = f"""# MOPAC 23.2.5 (PM7) 양자화학 분석 및 검증 메모

## 1. 계산 환경, 방법 및 초기 구조 생성 조건

- **프로그램 및 버전:** `MOPAC 23.2.5` (`synth_env`의 Python에서 로컬 `mopac.CMD` 호출)
- **계산 방법 (수업 기준 우선 적용):** `PM7 PRECISE CHARGE=0 SINGLET GRAPHF`
  - 수업 실습(`mopac-student-pack`, `methane_mopac`)에서 사용한 반경험적 양자화학 방법 `PM7`과 정밀 수렴 옵션 `PRECISE`를 적용했습니다.
- **대상 분자 상태 (양성자화·전하):** 5개 물질 모두 **기체상 중성 단일항(formal charge = 0, closed-shell singlet)**으로 계산했습니다.
- **초기 3D 구조 및 Conformer 선택 기준:**
  - RDKit `{data['rdkit_version']}`의 `ETKDGv3(numConfs=20, randomSeed=42)`로 분자당 20개 초기 입체배좌를 생성하고, `MMFF94(maxIters=1000)` 힘장으로 사전 최적화한 뒤 **가장 에너지가 낮은 conformer 1개**를 MOPAC 입력으로 사용했습니다.
  - 입력 SMILES는 입체 미지정이다. 아래는 MOPAC 파일 순번(1부터)이다. CSV의 입체 열은 초기 RDKit 인덱스(0부터)로, C5·C2·C7은 각각 파일의 C6·C3·C8이다. 저장 최종 SDF도 세 중심이 R이다. 실제 합성의 입체 선택성은 미확인이다.

---

## 2. 5개 분자 MOPAC PM7 계산 결과 및 수렴 검증

| 물질 | 분자식 | 3D 최적화 입체배열 | 수렴 방식 (기울기 노름) | 생성열 (kcal/mol) | HOMO (eV) | LUMO (eV) | ΔE = LUMO−HOMO (eV) | 쌍극자 모멘트 (D) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
{chr(10).join(rows_md)}

- **수렴 검증:**
  - 4개 분자(`1-나프톨`, `에피클로로히드린`, `1-나프틸 글리시딜 에터`, `이소프로필아민`)는 **EF(Eigenvector Following)** 최적화로 `GRADIENT < 0.05` (`0.0249 ~ 0.0476`), `SCF FIELD WAS ACHIEVED`, `JOB ENDED NORMALLY`로 수렴했습니다.
  - 원자 수가 40개로 가장 큰 `프로프라놀롤`은 MOPAC이 자동으로 **L-BFGS** 최적화를 선택해 `HERBERTS TEST WAS SATISFIED IN BFGS`, `SCF FIELD WAS ACHIEVED`, `JOB ENDED NORMALLY`로 종료되었습니다(전체 기울기 노름 `0.19758`, 원자당 `0.03124`).
  - 기존 요약의 기하 플래그는 EF 관련 문구만 검사해 목표 분자에서 거짓이다. CSV 수렴 열은 SCF와 정상 종료의 논리곱이다. 진동수로 극소점을 확인한 기록은 없다.
  - 출력된 부분 전하 합은 절댓값 최대 0.000004 e로, 여섯 자리 표시 정밀도에서 중성 조건과 부합한다.
- **HOMO–LUMO 간격 검증:** 모든 분자에서 `LUMO − HOMO` 직접 계산값이 파싱된 간격값과 소수점 셋째 자리까지 일치함을 코드로 확인했습니다.
- **미계산 항목 (`N/A`):**
  - **활성화에너지 (`Ea`, `ΔG‡`):** `N/A` (전이상태(Transition State) 탐색 계산을 수행하지 않았음)
  - **3D HOMO/LUMO 오비탈 등위면 및 전자밀도 표면 이미지:** `N/A` (`.mgf` 파일은 생성되었으나 별도 3D 오비탈 표면 렌더링은 수행하지 않았으며 임의로 생성하지 않음)

---

## 3. 전자적 특성 비교 (초보자용 쉬운 해석)

1. **HOMO–LUMO 에너지 간격 (ΔE)의 뚜렷한 두 그룹:**
   - 나프탈렌 고리가 있는 세 물질의 간격이 지방족 두 물질보다 작다. π 공액의 기여는 가능한 설명이다. 이 비교만으로 원인을 분리하거나 궤도의 공간 분포를 확인할 수 없다.
2. **부분 전하 분포의 특징 (실제 MOPAC 계산값 기반):**
   - **1-나프톨:** 페놀 산소(`O1: -0.4721 e`)가 강한 음전하, 페놀 수소(`H12: +0.3304 e`)가 강한 양전하를 띠어 극성이 큰 `-OH` 결합임을 보여줍니다.
   - **에폭사이드:** 에피클로로히드린 O5는 −0.321901 e, 중간체 O10은 −0.333211 e이다. 중간체 O6(−0.336467 e)은 아릴 에터 산소다. 에폭사이드 고리 탄소 두 쌍(C3·C4 및 C8·C9)은 모두 음의 계산 전하를 갖는다. 전하 분할 방식에 의존하므로 공격 위치를 단정할 수 없다.
   - **이소프로필아민 & 프로프라놀롤:** 아민 질소(`N4: -0.6751 e`, 프로프라놀롤 `N4: -0.5717 e`)가 가장 큰 음전하를 띠는 전자 풍부 중심으로 나타났습니다.
3. **쌍극자 모멘트 (분자 전체 극성 세기):**
   - 프로프라놀롤(`{by_id['propranolol']['dipole_debye']:.3f} D`) > 이소프로필아민(`{by_id['isopropylamine']['dipole_debye']:.3f} D`) > 1-나프틸 글리시딜 에터(`{by_id['1_naphthyl_glycidyl_ether']['dipole_debye']:.3f} D`) > 1-나프톨(`{by_id['1_naphthol']['dipole_debye']:.3f} D`) > 에피클로로히드린(`{by_id['epichlorohydrin']['dipole_debye']:.3f} D`) 순으로 계산되었습니다. (단, 유연한 분자는 선택한 입체배좌에 따라 쌍극자 모멘트가 크게 달라질 수 있습니다.)

---

## 4. 반드시 지켜야 할 과학적 해석 한계

1. **초기 구조(Conformer) 의존성:** 분자당 20개 conformer 중 MMFF94 최저 에너지 1개만 선택해 PM7 최적화를 수행했습니다. 프로프라놀롤처럼 회전 가능한 단일 결합이 많은 유연한 분자는 전역 최솟값(global minimum)이 100% 보장되지 않으며, 다른 conformer를 쓰면 생성열·쌍극자 모멘트·HOMO/LUMO 값이 달라질 수 있습니다.
2. **생성열 단순 비교 금지:** 각 분자의 기체상 생성열(`Heat of Formation`)은 단일 분자 기준의 반경험적 에너지이며, 이를 단순 비교해 **반응의 자발성(ΔG)이나 실제 실험 수율을 단정할 수 없습니다.**
3. **용매·염기·양성자화 미반영:** 예측 조건은 실제 실험 조건으로 확정되지 않았다. 중성 분자 계산은 용액 중 페녹사이드, 양성자화된 아민이나 용매 효과를 직접 나타내지 않는다.
4. **메커니즘·합성 성공 입증 불가 & 활성화에너지 미제시:** 바닥상태 정적 양자화학 계산(HOMO/LUMO, 부분 전하, 생성열)만으로 실제 반응 메커니즘이나 합성 성공을 입증했다고 주장할 수 없으며, 전이상태(TS) 계산을 하지 않았으므로 **활성화에너지는 제시하지 않습니다.**
"""
    out_md.write_text(md.strip() + "\n", encoding="utf-8")


def main() -> int:
    FIGS.mkdir(parents=True, exist_ok=True)
    data = json.loads(saved(RAW_MOPAC / "mopac_summary.json").read_text(encoding="utf-8"))
    molecules = data["molecules"]

    plot_3d_structures(molecules, FIGS / "mopac_3d_optimized_structures.png")
    plot_homo_lumo_energies(molecules, FIGS / "mopac_homo_lumo_energies.png")
    plot_homo_lumo_gap(molecules, FIGS / "mopac_homo_lumo_gap.png")
    plot_partial_charges(molecules, FIGS / "mopac_partial_charges_viz.png")
    write_analysis_memo(data, RES / "mopac_quantum_analysis.md")

    print("[OK] Generated 4 MOPAC figures and mopac_quantum_analysis.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
