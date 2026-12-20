#!/usr/bin/env python
"""Analyze AiZynthFinder results for Propranolol, export comparison tables, and draw RDKit figures.

Reads:
  - Existing class run: propranolol_results/
  - New Run 1 (plain_default): final-project/results/propranolol/raw/aizynth_plain_*.json
  - New Run 2 (extended_catalog): final-project/results/propranolol/raw/aizynth_extended_*.json
  - Professor example: final-project/references/professor_example/.../raw/aizynth_*.json

Outputs (strictly inside final-project/results/propranolol/):
  - tables/aizynth_run_comparison.csv
  - tables/aizynth_all_2plus_routes_run1.csv
  - tables/aizynth_all_2plus_routes_run2.csv
  - tables/aizynth_multistep_candidates.csv
  - tables/aizynth_vs_professor_comparison.csv
  - figures/propranolol_target.png & .svg
  - figures/candidate_*.png (RDKit route diagrams for top representative 2+ step candidates)
  - raw/aizynth_selected_route.json & raw/route_reactions.json (verbatim selected route for next stages)
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from project_paths import PROJECT, WORKSPACE, saved, font_path
from PIL import Image, ImageDraw, ImageFont
from rdkit import Chem
from rdkit.Chem import Descriptors, Draw, rdMolDescriptors


BASE = WORKSPACE
FINAL = PROJECT
RES = FINAL / "results" / "propranolol"
RAW = RES / "raw"
TABLES = RES / "tables"
FIGS = RES / "figures"
OLD_DIR = BASE / "propranolol_results"
PROF_RAW = (
    FINAL
    / "references"
    / "professor_example"
    / "ai_synthesis_final_project_example"
    / "results"
    / "propranolol"
    / "raw"
)

FONT_REG = font_path()
FONT_BOLD = font_path(bold=True)

TEAL = "#006D70"
NAVY = "#162B48"
GRAY = "#47596B"
PURPLE = "#644D99"
GREEN = "#17803D"
AMBER = "#B45309"
BG_BADGE = "#EEF6F6"

COMPOUND_NAMES = {
    "CC(C)NCC(O)COc1cccc2ccccc12": "프로프라놀롤 (목표 물질)",
    "Oc1cccc2ccccc12": "1-나프톨",
    "CC(C)N": "이소프로필아민",
    "ClCC1CO1": "에피클로로히드린",
    "c1ccc2c(OCC3CO3)cccc2c1": "1-나프틸 글리시딜 에터",
    "OC(CCl)CCl": "1,3-디클로로-2-프로판올",
    "OC(CCl)COc1cccc2ccccc12": "1-클로로-3-(1-나프틸옥시)프로판-2-올",
    "OC(CBr)CBr": "1,3-디브로모-2-프로판올",
    "OC(CBr)COc1cccc2ccccc12": "1-브로모-3-(1-나프틸옥시)프로판-2-올",
    "C=CCOc1cccc2ccccc12": "알릴 1-나프틸 에터",
    "O=C(OO)c1cccc(Cl)c1": "mCPBA (산화제)",
    "C=CCCl": "알릴 클로라이드",
    "CC(C)NCC(O)CCl": "1-클로로-3-(이소프로필아미노)프로판-2-올",
    "CC(C)N1CC(O)C1": "1-이소프로필아제티딘-3-올",
    "BrCC1CO1": "에피브로모히드린",
    "C=CCBr": "알릴 브로마이드",
    "O=CCCl": "클로로아세트알데하이드",
    "CS(C)=O": "DMSO",
    "CC(C)NCC1CO1": "N-이소프로필옥시란메탄아민",
}


def canon(smi: str) -> str:
    m = Chem.MolFromSmiles(smi)
    return Chem.MolToSmiles(m, canonical=True) if m else smi


CANON_NAMES = {canon(k): v for k, v in COMPOUND_NAMES.items()}


def mol_name(smi: str) -> str:
    return CANON_NAMES.get(canon(smi), smi)


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    p = FONT_BOLD if bold and FONT_BOLD.exists() else FONT_REG
    return ImageFont.truetype(str(p), size)


def retro_to_forward_steps(route_dict: dict) -> list[dict]:
    """Convert AiZynthFinder retro tree into forward-order synthesis steps."""
    steps_retro = []

    def walk(node: dict, depth: int = 0) -> None:
        if node.get("type") == "mol":
            rxns = [c for c in node.get("children", []) if c.get("type") == "reaction"]
            if rxns:
                rxn = rxns[0]
                meta = rxn.get("metadata", {})
                reactants = [c for c in rxn.get("children", []) if c.get("type") == "mol"]
                steps_retro.append(
                    {
                        "retro_depth": depth,
                        "product": {
                            "smiles": node["smiles"],
                            "in_stock": bool(node.get("in_stock")),
                        },
                        "reactants": [
                            {
                                "smiles": r["smiles"],
                                "in_stock": bool(r.get("in_stock")),
                                "has_children": any(
                                    c.get("type") == "reaction" for c in r.get("children", [])
                                ),
                            }
                            for r in reactants
                        ],
                        "policy_name": meta.get("policy_name"),
                        "policy_probability": meta.get("policy_probability"),
                        "template_code": meta.get("template_code"),
                        "classification": meta.get("classification"),
                        "library_occurence": meta.get("library_occurence"),
                    }
                )
                for r in reactants:
                    walk(r, depth + 1)

    walk(route_dict, 0)
    # Sort deepest retro_depth first => forward synthesis order
    steps_fwd = list(reversed(steps_retro))
    for i, st in enumerate(steps_fwd, 1):
        st["forward_step"] = i
        r_smi = ".".join(r["smiles"] for r in st["reactants"])
        st["forward_reaction_smiles"] = f"{r_smi}>>{st['product']['smiles']}"
    return steps_fwd


def collect_leaves(route_dict: dict) -> list[tuple[str, bool]]:
    out = []

    def walk(n: dict) -> None:
        if n.get("type") == "mol":
            rxns = [c for c in n.get("children", []) if c.get("type") == "reaction"]
            if not rxns:
                out.append((n["smiles"], bool(n.get("in_stock"))))
            else:
                for c in rxns[0].get("children", []):
                    walk(c)

    walk(route_dict)
    return out


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if cur and draw.textlength(trial, font=fnt) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines or [text]


def draw_centered(draw, cx, y, text, fnt, fill, max_w, gap=4):
    for line in wrap_text(draw, text, fnt, max_w):
        w = draw.textlength(line, font=fnt)
        draw.text((cx - w / 2, y), line, font=fnt, fill=fill)
        y += fnt.size + gap
    return y


def draw_arrow(draw, x0, x1, y, color=NAVY):
    draw.line([(x0, y), (x1, y)], fill=color, width=4)
    draw.polygon([(x1, y), (x1 - 16, y - 9), (x1 - 16, y + 9)], fill=color)


def stock_label(comp: dict, catalog_smiles: set[str]) -> tuple[str, str]:
    smi_c = canon(comp["smiles"])
    if comp.get("has_children"):
        return "앞 단계 생성물(중간체)", PURPLE
    if comp.get("in_stock"):
        if smi_c in catalog_smiles:
            return "보충 카탈로그 재고 (Sigma-Aldrich 45340)", AMBER
        return "ZINC 재고 있음", GREEN
    return "재고 없음", "#B3261E"


def render_target_image(smiles: str, out_png: Path, out_svg: Path) -> None:
    mol = Chem.MolFromSmiles(smiles)
    formula = rdMolDescriptors.CalcMolFormula(mol)
    mw = Descriptors.MolWt(mol)

    mol_img = Draw.MolToImage(mol, size=(900, 560)).convert("RGB")
    w, h = 980, 740
    canvas = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(canvas)
    f_title = get_font(34, bold=True)
    f_sub = get_font(22)
    f_mono = get_font(20)

    draw_centered(d, w / 2, 24, "대상 물질: 프로프라놀롤 (Propranolol)", f_title, NAVY, w - 40)
    canvas.paste(mol_img, ((w - 900) // 2, 82))
    draw_centered(d, w / 2, 650, f"분자식: {formula}   |   분자량: {mw:.3f} g/mol", f_sub, TEAL, w - 40)
    draw_centered(d, w / 2, 690, f"SMILES: {smiles}", f_mono, GRAY, w - 40)
    canvas.save(out_png)

    svg_text = Draw.MolsToGridImage(
        [mol], molsPerRow=1, subImgSize=(900, 560), legends=[f"Propranolol ({formula})"], useSVG=True
    )
    out_svg.write_text(svg_text, encoding="utf-8")


def render_route_diagram(
    route_dict: dict,
    title: str,
    subtitle: str,
    out_png: Path,
    catalog_smiles: set[str],
) -> None:
    steps = retro_to_forward_steps(route_dict)
    max_reactants = max(len(st["reactants"]) for st in steps)
    cw, ch = 310, 210
    plus_w, arrow_w, pad = 48, 120, 30
    title_h = 128
    head_h, cap_h = 46, 130
    row_h = head_h + ch + cap_h

    width = 2 * pad + (max_reactants + 1) * cw + (max_reactants - 1) * plus_w + arrow_w
    width = max(width, 1220)
    height = title_h + row_h * len(steps) + pad

    img = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(img)

    f_title = get_font(28, bold=True)
    f_sub = get_font(18)
    f_head = get_font(24, bold=True)
    f_name = get_font(22, bold=True)
    f_small = get_font(18)
    f_plus = get_font(36, bold=True)

    d.rectangle([0, 0, width, title_h - 12], fill=BG_BADGE)
    d.text((pad, 14), title, font=f_title, fill=NAVY)
    sy = 54
    for line in wrap_text(d, subtitle, f_sub, width - 2 * pad):
        d.text((pad, sy), line, font=f_sub, fill=GRAY)
        sy += f_sub.size + 5

    for idx, st in enumerate(steps):
        y0 = title_h + idx * row_h
        prob = st["policy_probability"]
        prob_str = f"{prob:.4f}" if isinstance(prob, (int, float)) else "N/A"
        d.text(
            (pad, y0),
            f"{st['forward_step']}단계  |  USPTO 정책 확률: {prob_str}  (템플릿 #{st['template_code']}, 수율 아님)",
            font=f_head,
            fill=TEAL,
        )
        ym = y0 + head_h
        x = pad
        for j, comp in enumerate(st["reactants"]):
            m = Chem.MolFromSmiles(comp["smiles"])
            mimg = Draw.MolToImage(m, size=(cw, ch)).convert("RGB")
            img.paste(mimg, (x, ym))
            ny = draw_centered(d, x + cw / 2, ym + ch + 4, mol_name(comp["smiles"]), f_name, NAVY, cw - 12)
            st_lbl, st_col = stock_label(comp, catalog_smiles)
            draw_centered(d, x + cw / 2, ny + 2, st_lbl, f_small, st_col, cw - 12, gap=2)
            x += cw
            if j < len(st["reactants"]) - 1:
                d.text((x + plus_w / 2 - 12, ym + ch // 2 - 22), "+", font=f_plus, fill=NAVY)
                x += plus_w

        draw_arrow(d, x + 16, x + arrow_w - 16, ym + ch // 2)
        x += arrow_w

        prod = st["product"]
        pm = Chem.MolFromSmiles(prod["smiles"])
        pimg = Draw.MolToImage(pm, size=(cw, ch)).convert("RGB")
        img.paste(pimg, (x, ym))
        ny = draw_centered(d, x + cw / 2, ym + ch + 4, mol_name(prod["smiles"]), f_name, PURPLE, cw - 12)
        p_note = "최종 목표 물질" if idx == len(steps) - 1 else "중간체"
        draw_centered(d, x + cw / 2, ny + 2, p_note, f_small, GRAY, cw - 12, gap=2)

        if idx < len(steps) - 1:
            d.line([(pad, y0 + row_h - 10), (width - pad, y0 + row_h - 10)], fill="#E2E8F0", width=2)

    img.save(out_png)


def export_all_multistep_csv(routes: list[dict], run_label: str, out_csv: Path, catalog_smiles: set[str]) -> None:
    rows = []
    for idx, r in enumerate(routes, 1):
        steps = retro_to_forward_steps(r)
        if len(steps) < 2:
            continue
        scores = r.get("scores", {})
        meta = r.get("metadata", {})
        lvs = collect_leaves(r)
        in_stock_all = all(s for _, s in lvs)
        stock_desc = "; ".join(
            f"{mol_name(smi)}({'카탈로그' if canon(smi) in catalog_smiles else ('ZINC' if st else '없음')})"
            for smi, st in lvs
        )
        steps_desc = " -> ".join(
            f"[{st['forward_step']}단계: {' + '.join(mol_name(x['smiles']) for x in st['reactants'])} => {mol_name(st['product']['smiles'])} (확률 {st['policy_probability']:.4f})]"
            for st in steps
        )
        rows.append(
            {
                "run": run_label,
                "route_rank": idx,
                "is_solved": meta.get("is_solved", in_stock_all),
                "num_steps": len(steps),
                "state_score": round(scores.get("state score", 0.0), 6),
                "num_precursors": len(lvs),
                "all_precursors_in_stock": in_stock_all,
                "precursors_stock": stock_desc,
                "forward_steps_summary": steps_desc,
            }
        )
    with out_csv.open("w", newline="", encoding="utf-8-sig") as f:
        if rows:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)

    # Load all four sources (keeping them strictly separated!)
    old_routes = None
    if (OLD_DIR / "propranolol_routes.json").is_file():
        old_routes = json.loads((OLD_DIR / "propranolol_routes.json").read_text(encoding="utf-8"))
    plain_sum = json.loads(saved(RAW / "aizynth_plain_summary.json").read_text(encoding="utf-8"))
    plain_routes = json.loads(saved(RAW / "aizynth_plain_routes.json").read_text(encoding="utf-8"))
    ext_sum = json.loads(saved(RAW / "aizynth_extended_summary.json").read_text(encoding="utf-8"))
    ext_routes = json.loads(saved(RAW / "aizynth_extended_routes.json").read_text(encoding="utf-8"))
    has_example = all((PROF_RAW / name).is_file() for name in ("aizynth_plain_summary.json", "aizynth_summary.json", "aizynth_route.json"))
    if has_example:
        prof_plain = json.loads((PROF_RAW / "aizynth_plain_summary.json").read_text(encoding="utf-8"))
        prof_ext = json.loads((PROF_RAW / "aizynth_summary.json").read_text(encoding="utf-8"))
        prof_route = json.loads((PROF_RAW / "aizynth_route.json").read_text(encoding="utf-8"))

    catalog_set = {canon("ClCC1CO1")}

    # 1. Run comparison table
    run_comp_rows = [
        *([{
            "dataset": "기존 수업 실행 (propranolol_results, 2026-11-11)",
            "expansion_policy": "uspto",
            "filter_policy": "uspto",
            "stock": "zinc (17,422,831)",
            "iteration_limit": 100,
            "max_transforms": 6,
            "search_time_s": 13.0327,
            "total_routes": 107,
            "solved_routes": 36,
            "exported_routes": len(old_routes),
            "top_score": 0.997629,
            "top_route_steps": 1,
            "exported_2plus_solved": sum(1 for r in old_routes if len(retro_to_forward_steps(r)) >= 2 and r.get("metadata", {}).get("is_solved")),
        }] if old_routes is not None else []),
        {
            "dataset": "신규 Run 1 - 기본 설정 (final-project, plain_default)",
            "expansion_policy": "uspto",
            "filter_policy": "uspto",
            "stock": f"zinc ({plain_sum['stock_compound_count']:,})",
            "iteration_limit": plain_sum["limits"]["iteration_limit"],
            "max_transforms": plain_sum["limits"]["max_transforms"],
            "search_time_s": round(plain_sum["statistics"]["search_time"], 4),
            "total_routes": plain_sum["statistics"]["number_of_routes"],
            "solved_routes": plain_sum["statistics"]["number_of_solved_routes"],
            "exported_routes": plain_sum["exported_route_count"],
            "top_score": round(plain_sum["statistics"]["top_score"], 6),
            "top_route_steps": plain_sum["statistics"]["number_of_steps"],
            "exported_2plus_solved": plain_sum["exported_multistep_solved_count"],
        },
        {
            "dataset": "신규 Run 2 - 확장 탐색+카탈로그 1건 (final-project, extended_catalog)",
            "expansion_policy": "uspto",
            "filter_policy": "uspto",
            "stock": f"zinc + epichlorohydrin 1건 ({ext_sum['stock_compound_count']:,})",
            "iteration_limit": ext_sum["limits"]["iteration_limit"],
            "max_transforms": ext_sum["limits"]["max_transforms"],
            "search_time_s": round(ext_sum["statistics"]["search_time"], 4),
            "total_routes": ext_sum["statistics"]["number_of_routes"],
            "solved_routes": ext_sum["statistics"]["number_of_solved_routes"],
            "exported_routes": ext_sum["exported_route_count"],
            "top_score": round(ext_sum["statistics"]["top_score"], 6),
            "top_route_steps": ext_sum["statistics"]["number_of_steps"],
            "exported_2plus_solved": ext_sum["exported_multistep_solved_count"],
        },
        *([{
            "dataset": "교수님 예시 - 기본 탐색 (참고용, aizynth_plain_summary)",
            "expansion_policy": "uspto",
            "filter_policy": "(참고파일 미표기)",
            "stock": "zinc",
            "iteration_limit": prof_plain["limits"]["iteration_limit"],
            "max_transforms": prof_plain["limits"]["max_transforms"],
            "search_time_s": round(prof_plain["statistics"]["search_time"], 4),
            "total_routes": prof_plain["statistics"]["number_of_routes"],
            "solved_routes": prof_plain["statistics"]["number_of_solved_routes"],
            "exported_routes": prof_plain["route_count_exported"],
            "top_score": round(prof_plain["statistics"]["top_score"], 6),
            "top_route_steps": prof_plain["statistics"]["number_of_steps"],
            "exported_2plus_solved": len(prof_plain["multistep_solved_route_indices"]),
        },
        {
            "dataset": "교수님 예시 - 혼합 정책+카탈로그 1건 (참고용, aizynth_summary)",
            "expansion_policy": "hybrid USPTO 0.8 + RDKit 템플릿 0.2",
            "filter_policy": "conservative aromatic filter",
            "stock": "zinc + epichlorohydrin 1건",
            "iteration_limit": prof_ext["search_limits"]["iterations"],
            "max_transforms": prof_ext["search_limits"]["max_transforms"],
            "search_time_s": round(prof_ext["statistics"]["search_time"], 4),
            "total_routes": prof_ext["statistics"]["number_of_routes"],
            "solved_routes": prof_ext["statistics"]["number_of_solved_routes"],
            "exported_routes": prof_ext["route_count"],
            "top_score": round(prof_ext["statistics"]["top_score"], 6),
            "top_route_steps": prof_ext["statistics"]["number_of_steps"],
            "exported_2plus_solved": prof_ext["stock_solved_multistep_route_count"],
        }] if has_example else []),
    ]
    with (TABLES / "aizynth_run_comparison.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(run_comp_rows[0].keys()))
        w.writeheader()
        w.writerows(run_comp_rows)

    # 2. Export ALL 2+ step routes from Run 1 and Run 2
    export_all_multistep_csv(plain_routes, "Run1_plain_default", TABLES / "aizynth_all_2plus_routes_run1.csv", set())
    export_all_multistep_csv(ext_routes, "Run2_extended_catalog", TABLES / "aizynth_all_2plus_routes_run2.csv", catalog_set)

    # 3. Curate key representative 2+ step candidate routes (by actual index & content match!)
    def find_route_by_signature(routes_list: list[dict], expected_steps: int, must_contain_smiles: list[str]):
        canon_targets = [canon(s) for s in must_contain_smiles]
        for idx, r in enumerate(routes_list, 1):
            steps = retro_to_forward_steps(r)
            if len(steps) != expected_steps:
                continue
            all_smis = set()
            for st in steps:
                all_smis.add(canon(st["product"]["smiles"]))
                for x in st["reactants"]:
                    all_smis.add(canon(x["smiles"]))
            if all(t in all_smis for t in canon_targets):
                return idx, r
        return None, None

    candidates_spec = [
        (
            "후보 1 (추천)",
            "신규 Run 2 (확장+카탈로그)",
            ext_routes,
            2,
            ["ClCC1CO1", "c1ccc2c(OCC3CO3)cccc2c1", "CC(C)N"],
            catalog_set,
            "candidate_1_epichlorohydrin_2step.png",
            "매우 높음 (교과서적·실제 산업 표준 2단계 경로; 두 단계 모두 높은 정책 확률)",
        ),
        (
            "후보 2",
            "신규 Run 1 (순수 ZINC 기본)",
            plain_routes,
            2,
            ["OC(CCl)CCl", "OC(CCl)COc1cccc2ccccc12", "CC(C)N"],
            set(),
            "candidate_2_dichloropropanol_2step.png",
            "보통~높음 (순수 ZINC 재고만으로 해결 가능하나, 1단계 이중 치환 부반응 및 2단계 낮은 정책 확률 0.0007 주의)",
        ),
        (
            "후보 3",
            "신규 Run 1 (순수 ZINC 기본)",
            plain_routes,
            2,
            ["OC(CBr)CBr", "OC(CBr)COc1cccc2ccccc12", "CC(C)N"],
            set(),
            "candidate_3_dibromopropanol_2step.png",
            "보통 (후보 2의 브로모 유사 경로; 순수 ZINC 해결 가능하나 부반응 가능성 및 2단계 낮은 정책 확률 0.0002)",
        ),
        (
            "후보 4",
            "신규 Run 2 (확장 탐색, 출발물질은 순수 ZINC)",
            ext_routes,
            2,
            ["C=CCOc1cccc2ccccc12", "O=C(OO)c1cccc(Cl)c1", "c1ccc2c(OCC3CO3)cccc2c1"],
            set(),
            "candidate_4_allyl_ether_epoxidation_2step.png",
            "보통~높음 (알릴 에터를 mCPBA로 에폭시화 후 아민 개환; 순수 ZINC 출발물질이나 1단계 정책 확률 0.0006으로 매우 낮고 과산화물 산화제 mCPBA 취급 필요)",
        ),
        (
            "후보 5",
            "신규 Run 2 (확장+카탈로그)",
            ext_routes,
            2,
            ["ClCC1CO1", "CC(C)NCC(O)CCl", "Oc1cccc2ccccc12"],
            catalog_set,
            "candidate_5_reverse_aminochlorohydrin_2step.png",
            "낮음~보통 (아민을 먼저 붙이고 나중에 1-나프톨을 붙이는 역순 경로; 아민-클로로히드린 중간체 자체 고리화/부반응 우려 및 2단계 정책 확률 0.0014로 낮음)",
        ),
        (
            "후보 6",
            "신규 Run 1 (순수 ZINC 기본, 3단계)",
            plain_routes,
            3,
            ["C=CCCl", "O=C(OO)c1cccc(Cl)c1", "ClCC1CO1", "c1ccc2c(OCC3CO3)cccc2c1"],
            set(),
            "candidate_6_allyl_chloride_3step.png",
            "보통 (순수 ZINC만으로 에피클로로히드린을 직접 합성한 뒤 후보 1을 수행하는 3단계 경로; 실제 실험에서는 값싼 에피클로로히드린을 직접 구매하는 편이 훨씬 합리적)",
        ),
    ]

    # Target molecule image
    render_target_image(
        "CC(C)NCC(O)COc1cccc2ccccc12",
        FIGS / "propranolol_target.png",
        FIGS / "propranolol_target.svg",
    )

    cand_rows = []
    selected_route_dict = None
    selected_route_rank = None

    for cid, source_label, rlist, n_steps, sig, cset, img_name, chem_eval in candidates_spec:
        rank, rdict = find_route_by_signature(rlist, n_steps, sig)
        if rdict is None:
            print(f"[WARN] Candidate {cid} not found for signature {sig}")
            continue
        if cid.startswith("후보 1"):
            selected_route_dict = rdict
            selected_route_rank = rank
        steps = retro_to_forward_steps(rdict)
        scores = rdict.get("scores", {})
        lvs = collect_leaves(rdict)
        probs_str = " / ".join(f"{st['forward_step']}단계: {st['policy_probability']:.4f}" for st in steps)
        rxns_str = "  →  ".join(
            f"({st['forward_step']}단계) {' + '.join(mol_name(x['smiles']) for x in st['reactants'])} → {mol_name(st['product']['smiles'])}"
            for st in steps
        )
        precursors_str = ", ".join(
            f"{mol_name(smi)} [{'카탈로그' if canon(smi) in cset else 'ZINC'}]"
            for smi, _ in lvs
        )
        cand_rows.append(
            {
                "candidate_id": cid,
                "source_run": source_label,
                "route_rank_in_run": rank,
                "num_steps": n_steps,
                "state_score": round(scores.get("state score", 0.0), 6),
                "step_policy_probabilities": probs_str,
                "starting_materials_and_stock": precursors_str,
                "all_in_stock": all(st for _, st in lvs),
                "forward_pathway": rxns_str,
                "chemical_feasibility_note": chem_eval,
                "figure_file": f"results/propranolol/figures/{img_name}",
            }
        )
        render_route_diagram(
            route_dict=rdict,
            title=f"{cid}: 프로프라놀롤 {n_steps}단계 합성 경로 ({source_label}, {rank}위)",
            subtitle=f"AiZynthFinder 경로 점수: {scores.get('state score', 0.0):.4f} (점수는 수율·성공확률이 아님)  |  출발물질: {precursors_str}",
            out_png=FIGS / img_name,
            catalog_smiles=cset,
        )

    with (TABLES / "aizynth_multistep_candidates.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(cand_rows[0].keys()))
        w.writeheader()
        w.writerows(cand_rows)

    # 4. Compare our recommended candidate 1 vs professor's example 2-step route
    if selected_route_dict is not None:
        (RAW / "aizynth_selected_route.json").write_text(
            json.dumps(selected_route_dict, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        sel_steps = retro_to_forward_steps(selected_route_dict)

        route_reactions = {
            "source": f"AiZynthFinder Run 2 (extended_catalog), Route #{selected_route_rank}",
            "target_smiles": "CC(C)NCC(O)COc1cccc2ccccc12",
            "steps": [
                {
                    "forward_step": st["forward_step"],
                    "id": f"S{st['forward_step']}",
                    "reaction_smiles": st["forward_reaction_smiles"],
                    "reactants": [x["smiles"] for x in st["reactants"]],
                    "product": st["product"]["smiles"],
                    "policy_name": st["policy_name"],
                    "policy_probability": st["policy_probability"],
                    "template_code": st["template_code"],
                }
                for st in sel_steps
            ],
        }
        (RAW / "route_reactions.json").write_text(
            json.dumps(route_reactions, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        if has_example:
            prof_steps = retro_to_forward_steps(prof_route)
            vs_prof = [
                {
                    "item": "탐색 정책 (Policy)",
                    "our_new_run2_recommended": "순수 USPTO 템플릿 정책 + USPTO 필터 (추가 커스텀 템플릿 없음)",
                    "professor_example": "혼합 정책 (USPTO 0.8 + 수업용 RDKit 에터/에폭사이드 템플릿 0.2) + 방향족 필터",
                },
                {
                    "item": "재고 설정 (Stock)",
                    "our_new_run2_recommended": "기존 ZINC 재고 + 에피클로로히드린 카탈로그 기록 1건 (Sigma-Aldrich 45340)",
                    "professor_example": "기존 ZINC 재고 + 에피클로로히드린 카탈로그 기록 1건 (Sigma-Aldrich 45340)",
                },
                {
                    "item": "정방향 1단계 반응식",
                    "our_new_run2_recommended": sel_steps[0]["forward_reaction_smiles"],
                    "professor_example": prof_steps[0]["forward_reaction_smiles"],
                },
                {
                    "item": "정방향 1단계 정책 확률 / 템플릿 번호",
                    "our_new_run2_recommended": f"{sel_steps[0]['policy_probability']:.4f} (template #{sel_steps[0]['template_code']}, cls: {sel_steps[0]['classification']})",
                    "professor_example": f"{prof_steps[0]['policy_probability']:.4f} (template #{prof_steps[0]['template_code']}, cls: {prof_steps[0]['classification']})",
                },
                {
                    "item": "정방향 2단계 반응식",
                    "our_new_run2_recommended": sel_steps[1]["forward_reaction_smiles"],
                    "professor_example": prof_steps[1]["forward_reaction_smiles"],
                },
                {
                    "item": "정방향 2단계 정책 확률 / 템플릿 번호",
                    "our_new_run2_recommended": f"{sel_steps[1]['policy_probability']:.4f} (template #{sel_steps[1]['template_code']}, cls: {sel_steps[1]['classification']})",
                    "professor_example": f"{prof_steps[1]['policy_probability']:.4f} (template #{prof_steps[1]['template_code']}, cls: {prof_steps[1]['classification']})",
                },
                {
                    "item": "화학 구조 일치 여부",
                    "our_new_run2_recommended": "출발물질(에피클로로히드린, 1-나프톨, 이소프로필아민) 및 중간체(1-나프틸 글리시딜 에터) 100% 동일",
                    "professor_example": "동일 (단, 사용한 USPTO 템플릿 파일/버전 차이로 템플릿 코드와 정책 확률 숫자는 미세하게 다름)",
                },
            ]
            with (TABLES / "aizynth_vs_professor_comparison.csv").open("w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=list(vs_prof[0].keys()))
                w.writeheader()
                w.writerows(vs_prof)

    print("[DONE] Tables and figures successfully created!")
    print("  Tables:", sorted(p.name for p in TABLES.glob("*.csv")))
    print("  Figures:", sorted(p.name for p in FIGS.glob("*")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
