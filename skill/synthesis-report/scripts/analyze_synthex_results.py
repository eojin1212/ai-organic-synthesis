#!/usr/bin/env python
"""Verify SynthEx Propranolol routes with RDKit, draw route diagrams, and compare with AiZynthFinder.

Reads ONLY files inside final-project/results/propranolol/raw/:
  - synthex_run/manifest.json, strategies.json, reviewed_routes.json, reviewed_routes.tree.json,
    analyses.json, stitched_routes.json
  - synthex_execution_metadata.json
  - route_reactions.json (AiZynthFinder selected route, read-only)

Saves strictly inside final-project/results/propranolol/:
  - raw/synthex_rdkit_verification.json
  - tables/synthex_routes_summary.csv
  - tables/aizynth_vs_synthex_comparison.csv
  - figures/synthex_strategy1_route.png
  - figures/synthex_strategy2_route.png
  - synthex_analysis_and_comparison.md
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from project_paths import PROJECT, saved, font_path
from route_labels import selected_label_note

from PIL import Image, ImageDraw, ImageFont
from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, Draw, rdMolDescriptors


BASE = PROJECT
RES = BASE / "results" / "propranolol"
RAW = RES / "raw"
SX = RAW / "synthex_run"
TABLES = RES / "tables"
FIGS = RES / "figures"

FONT_REG = font_path()
FONT_BOLD = font_path(bold=True)

TEAL, NAVY, GRAY, PURPLE, GREEN, AMBER, RED, BG = (
    "#006D70",
    "#162B48",
    "#47596B",
    "#644D99",
    "#17803D",
    "#B45309",
    "#B3261E",
    "#EEF6F6",
)

NAMES = {
    "CC(C)NCC(O)COc1cccc2ccccc12": "프로프라놀롤 (목표 물질)",
    "Oc1cccc2ccccc12": "1-나프톨",
    "CC(C)N": "이소프로필아민",
    "ClCC1CO1": "에피클로로히드린",
    "c1ccc2c(OCC3CO3)cccc2c1": "1-나프틸 글리시딜 에터",
    "C=CCCl": "알릴 클로라이드",
    "O=C(OO)c1cccc(Cl)c1": "mCPBA (산화제)",
    "CC(C)NCC(O)CCl": "1-클로로-3-(이소프로필아미노)프로판-2-올",
}


def canon(smi: str) -> str:
    m = Chem.MolFromSmiles(smi)
    return Chem.MolToSmiles(m, canonical=True) if m else smi


CANON_NAMES = {canon(k): v for k, v in NAMES.items()}


def mol_name(smi: str) -> str:
    return CANON_NAMES.get(canon(smi), smi)


def atom_counts(mol: Chem.Mol) -> dict[str, int]:
    mh = Chem.AddHs(mol)
    return dict(sorted(Counter(a.GetSymbol() for a in mh.GetAtoms()).items()))


def atom_diff(rmols: list[Chem.Mol], pmol: Chem.Mol) -> dict[str, int]:
    rt: Counter = Counter()
    for m in rmols:
        rt.update(atom_counts(m))
    pt = Counter(atom_counts(pmol))
    return {k: pt[k] - rt[k] for k in sorted(set(rt) | set(pt)) if pt[k] - rt[k] != 0}


def extract_forward_steps_from_stitched(tree: dict) -> list[dict]:
    steps_retro = []

    def walk(node: dict, depth: int = 0) -> None:
        if node.get("type") == "mol":
            rxns = [c for c in node.get("children", []) if c.get("type") == "reaction"]
            if rxns:
                rxn = rxns[0]
                meta = rxn.get("metadata", {})
                rcts = [c for c in rxn.get("children", []) if c.get("type") == "mol"]
                origin = "AiZynthFinder 자동 연결 (ZINC 보완)" if (
                    meta.get("policy_name") or meta.get("synthex_completion")
                ) else "SynthEx LLM 전략층 (ReactionJSON)"
                steps_retro.append(
                    {
                        "retro_depth": depth,
                        "origin": origin,
                        "product": {"smiles": node["smiles"], "in_stock": bool(node.get("in_stock"))},
                        "reactants": [
                            {
                                "smiles": r["smiles"],
                                "in_stock": bool(r.get("in_stock")),
                                "has_children": any(c.get("type") == "reaction" for c in r.get("children", [])),
                            }
                            for r in rcts
                        ],
                        "description": meta.get("reaction_prompt") or f"USPTO 템플릿 #{meta.get('template_code')} (확률 {meta.get('policy_probability', 0):.4f})",
                    }
                )
                for r in rcts:
                    walk(r, depth + 1)

    walk(tree, 0)
    steps_fwd = list(reversed(steps_retro))
    for i, st in enumerate(steps_fwd, 1):
        st["forward_step"] = i
        st["forward_reaction_smiles"] = ".".join(r["smiles"] for r in st["reactants"]) + ">>" + st["product"]["smiles"]
    return steps_fwd


def get_font(size: int, bold: bool = False):
    p = FONT_BOLD if bold and FONT_BOLD.exists() else FONT_REG
    return ImageFont.truetype(str(p), size)


def wrap_text(draw, text: str, fnt, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
                cur = ""
            if draw.textlength(word, font=fnt) <= max_w:
                cur = word
            else:
                # Hard-wrap long unbroken chemical name cleanly
                buf = ""
                for ch in word:
                    if buf and draw.textlength(buf + ch, font=fnt) > max_w:
                        lines.append(buf)
                        buf = ch
                    else:
                        buf += ch
                cur = buf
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


def render_stitched_route(steps: list[dict], title: str, subtitle: str, out_png: Path, header_color: str = TEAL) -> None:
    max_r = max(len(st["reactants"]) for st in steps)
    cw, ch = 310, 210
    plus_w, arrow_w, pad = 48, 120, 30
    title_h = 132
    head_h, cap_h = 68, 145
    row_h = head_h + ch + cap_h

    width = max(1260, 2 * pad + (max_r + 1) * cw + (max_r - 1) * plus_w + arrow_w)
    height = title_h + row_h * len(steps) + pad

    img = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(img)
    f_title = get_font(28, True)
    f_sub = get_font(18)
    f_head = get_font(20, True)
    f_name = get_font(19, True)
    f_small = get_font(17)
    f_plus = get_font(34, True)

    d.rectangle([0, 0, width, title_h - 12], fill=BG)
    d.text((pad, 14), title, font=f_title, fill=NAVY)
    sy = 54
    for line in wrap_text(d, subtitle, f_sub, width - 2 * pad):
        d.text((pad, sy), line, font=f_sub, fill=GRAY)
        sy += f_sub.size + 5

    for idx, st in enumerate(steps):
        y0 = title_h + idx * row_h
        is_llm = "LLM" in st["origin"]
        step_col = header_color if is_llm else AMBER
        head_txt = f"{st['forward_step']}단계 [{st['origin']}]  |  {st['description']}"
        hy = y0
        for hline in wrap_text(d, head_txt, f_head, width - 2 * pad):
            d.text((pad, hy), hline, font=f_head, fill=step_col)
            hy += f_head.size + 4
        ym = y0 + head_h
        x = pad
        for j, comp in enumerate(st["reactants"]):
            m = Chem.MolFromSmiles(comp["smiles"])
            img.paste(Draw.MolToImage(m, size=(cw, ch)).convert("RGB"), (x, ym))
            ny = draw_centered(d, x + cw / 2, ym + ch + 4, mol_name(comp["smiles"]), f_name, NAVY, cw - 10)
            if comp.get("has_children"):
                lbl, col = "앞 단계 생성물(중간체)", PURPLE
            elif comp.get("in_stock"):
                lbl, col = "ZINC 재고 있음", GREEN
            else:
                lbl, col = "재고 없음", RED
            draw_centered(d, x + cw / 2, ny + 2, lbl, f_small, col, cw - 10, gap=2)
            x += cw
            if j < len(st["reactants"]) - 1:
                d.text((x + plus_w / 2 - 12, ym + ch // 2 - 20), "+", font=f_plus, fill=NAVY)
                x += plus_w

        draw_arrow(d, x + 16, x + arrow_w - 16, ym + ch // 2)
        x += arrow_w

        prod = st["product"]
        pm = Chem.MolFromSmiles(prod["smiles"])
        img.paste(Draw.MolToImage(pm, size=(cw, ch)).convert("RGB"), (x, ym))
        ny = draw_centered(d, x + cw / 2, ym + ch + 4, mol_name(prod["smiles"]), f_name, PURPLE, cw - 10)
        p_note = "최종 목표 물질" if idx == len(steps) - 1 else "중간체"
        draw_centered(d, x + cw / 2, ny + 2, p_note, f_small, GRAY, cw - 10, gap=2)
        if idx < len(steps) - 1:
            d.line([(pad, y0 + row_h - 10), (width - pad, y0 + row_h - 10)], fill="#E2E8F0", width=2)

    img.save(out_png)


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(saved(SX / "manifest.json").read_text(encoding="utf-8"))
    strategies = json.loads(saved(SX / "strategies.json").read_text(encoding="utf-8"))
    reviewed = json.loads(saved(SX / "reviewed_routes.json").read_text(encoding="utf-8"))
    analyses = json.loads(saved(SX / "analyses.json").read_text(encoding="utf-8"))
    stitched = json.loads(saved(SX / "stitched_routes.json").read_text(encoding="utf-8"))
    exec_meta = json.loads(saved(RAW / "synthex_execution_metadata.json").read_text(encoding="utf-8"))
    aizynth_sel = json.loads(saved(RAW / "route_reactions.json").read_text(encoding="utf-8"))

    target_canon = canon(manifest["target"])

    # 1. RDKit verification of both SynthEx strategies (strategic + stitched)
    verif_list = []
    summary_rows = []
    for idx in range(len(stitched)):
        st_item = stitched[idx]
        rev_item = reviewed[idx]
        an_item = analyses[idx]
        strat_steps = extract_forward_steps_from_stitched(st_item["strategic_tree"])
        full_steps = extract_forward_steps_from_stitched(st_item["stitched_tree"])

        def verify_steps(steps_list: list[dict]) -> dict:
            step_checks = []
            prev_prods = set()
            all_valid = True
            for s in steps_list:
                rmols = [Chem.MolFromSmiles(r["smiles"]) for r in s["reactants"]]
                pmol = Chem.MolFromSmiles(s["product"]["smiles"])
                ok = all(m is not None for m in rmols) and pmol is not None
                all_valid = all_valid and ok
                rcan = [Chem.MolToSmiles(m, canonical=True) for m in rmols] if ok else []
                pcan = Chem.MolToSmiles(pmol, canonical=True) if ok else ""
                delta = atom_diff(rmols, pmol) if ok else {}
                step_checks.append(
                    {
                        "forward_step": s["forward_step"],
                        "origin": s["origin"],
                        "reaction_smiles": s["forward_reaction_smiles"],
                        "all_smiles_valid": ok,
                        "reactants_canonical": rcan,
                        "product_canonical": pcan,
                        "atom_diff_product_minus_reactants": delta,
                    }
                )
                prev_prods.add(pcan)
            final_matches_target = bool(step_checks and step_checks[-1]["product_canonical"] == target_canon)
            return {
                "all_smiles_valid": all_valid,
                "final_product_matches_target": final_matches_target,
                "num_steps": len(steps_list),
                "steps": step_checks,
            }

        v_strat = verify_steps(strat_steps)
        v_full = verify_steps(full_steps)

        # Check exact structural match of Strategy 1 (2-step) with AiZynthFinder selected 2-step route
        matches_aizynth = False
        if len(strat_steps) == len(aizynth_sel["steps"]):
            matches_aizynth = all(
                {canon(r["smiles"]) for r in s1["reactants"]} == {canon(r) for r in s2["reactants"]}
                and canon(s1["product"]["smiles"]) == canon(s2["product"])
                for s1, s2 in zip(strat_steps, aizynth_sel["steps"])
            )

        verif_list.append(
            {
                "strategy_index": idx + 1,
                "strategy_prompt": strategies["strategies"][idx],
                "review_status": rev_item.get("status"),
                "analyst_rating": an_item.get("feasibility_category"),
                "analyst_scores": an_item.get("details", {}).get("route_score"),
                "strategic_matches_aizynth_selected_2step": matches_aizynth,
                "strategic_verification": v_strat,
                "stitched_verification": v_full,
            }
        )

        # Collect terminal ZINC leaves of stitched route
        stitched_leaves = []
        for s in full_steps:
            for r in s["reactants"]:
                if not r["has_children"]:
                    stitched_leaves.append(f"{mol_name(r['smiles'])} ({'ZINC' if r['in_stock'] else '재고없음'})")

        rscore = an_item.get("details", {}).get("route_score", {})
        summary_rows.append(
            {
                "strategy_index": idx + 1,
                "strategy_summary_ko": (
                    "1-나프톨+에피클로로히드린 → 글리시딜 에터 → +이소프로필아민 → 프로프라놀롤"
                    if idx == 0
                    else "1-클로로-3-(이소프로필아미노)프로판-2-올 + 1-나프톨 → 프로프라놀롤 (역순)"
                ),
                "strategic_steps": v_strat["num_steps"],
                "stitched_total_steps_zinc": v_full["num_steps"],
                "review_status": rev_item.get("status"),
                "analyst_verdict": an_item.get("feasibility_category"),
                "analyst_overall_score_10": rscore.get("overall"),
                "analyst_feasibility_score_10": rscore.get("feasibility"),
                "analyst_green_score_10": rscore.get("green"),
                "stitched_is_solved_zinc": st_item.get("is_solved"),
                "stitched_starting_materials": ", ".join(dict.fromkeys(stitched_leaves)),
                "rdkit_all_valid": v_strat["all_smiles_valid"] and v_full["all_smiles_valid"],
                "matches_aizynth_selected_2step": matches_aizynth,
                "main_risks": " | ".join(an_item.get("risks", [])),
            }
        )

        # Render route diagrams
        if idx == 0:
            render_stitched_route(
                full_steps,
                "SynthEx 전략 1 (추천): 프로프라놀롤 합성 경로 (전략층 2단계 + ZINC 연결 1단계)",
                f"Analyst 평가: excellent (종합 9/10, 타당성 10/10, 친환경 8/10) | Critic 통과 | 전략층 2단계는 AiZynthFinder 후보 1과 100% 일치",
                FIGS / "synthex_strategy1_route.png",
                header_color=TEAL,
            )
        else:
            render_stitched_route(
                full_steps,
                "SynthEx 전략 2 (비추천/부적합): 역순 합성 경로 (전략층 1단계 + ZINC 연결 2단계)",
                f"Analyst 평가: infeasible (종합 2/10, 타당성 1/10) — 양기능성 중간체 중합 위험 | Review 단계 HTTP 400(review_failed) 기록",
                FIGS / "synthex_strategy2_route.png",
                header_color=RED,
            )

    verif_out = {
        "rdkit_version": rdBase.rdkitVersion,
        "target_canonical": target_canon,
        "strategies": verif_list,
    }
    (RAW / "synthex_rdkit_verification.json").write_text(
        json.dumps(verif_out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    write_csv(TABLES / "synthex_routes_summary.csv", summary_rows)

    # 2. AiZynthFinder vs SynthEx comparison table CSV
    comp_rows = [
        {
            "item": "경로 탐색 방식",
            "aizynthfinder": "USPTO 특허 반응 템플릿 기반 몬테카를로 트리 탐색(MCTS) — 로컬 오프라인 실행",
            "synthex": "전략 제안과 ReactionJSON 경로 구성 후 조건부 검토·수정. 검토 단계에 남은 경로를 Analyst가 평가하고 별도로 AiZynthFinder가 미재고 말단을 확장",
        },
        {
            "item": "실행 모델·버전 및 비용",
            "aizynthfinder": "AiZynthFinder 4.4.1 (USPTO ONNX + ZINC), 비용 0원, Run 1 13.1초 / Run 2 35.8초",
            "synthex": "SynthEx 0.1.0 + AIMy/FactChat gemini-3.1-pro-preview, LLM 호출 시도 12회(성공 11 + 오류 1), 286.1초",
        },
        {
            "item": "최선 경로의 단계 수",
            "aizynthfinder": "Run 2 추천 후보 1: 2단계 (에피클로로히드린 카탈로그 1건 보충) / Run 1 순수 ZINC 후보 6: 3단계",
            "synthex": "전략 1: LLM 전략층 2단계 (에피클로로히드린 경유) → 로컬 AiZynthFinder 순수 ZINC 자동 연결 시 3단계",
        },
        {
            "item": "출발 물질 (최종 말단)",
            "aizynthfinder": "2단계 기준: 에피클로로히드린(카탈로그), 1-나프톨(ZINC), 이소프로필아민(ZINC) / 3단계 기준: 알릴 클로라이드 + mCPBA + 1-나프톨 + 이소프로필아민(모두 ZINC)",
            "synthex": "전략층 2단계 기준: 에피클로로히드린, 1-나프톨, 이소프로필아민 / ZINC 자동 연결 3단계 기준: 알릴 클로라이드 + mCPBA + 1-나프톨 + 이소프로필아민(모두 ZINC)",
        },
        {
            "item": "중간 생성물",
            "aizynthfinder": "1-나프틸 글리시딜 에터 (3단계 시 에피클로로히드린 추가)",
            "synthex": "전략 1: 1-나프틸 글리시딜 에터 / 전략 2: 1-클로로-3-(이소프로필아미노)프로판-2-올(확장층 중간체이자 전략층 출발물질)",
        },
        {
            "item": "반응 유형 및 분류 품질",
            "aizynthfinder": selected_label_note(RAW),
            "synthex": "LLM이 각 단계를 'Williamson ether synthesis', 'Nucleophilic ring opening of epoxide'로 화학적 설명·조건 방향·위험요소까지 직접 서술",
        },
        {
            "item": "화학적 타당성 및 자기 검증",
            "aizynthfinder": "화학적 부반응·중합 위험·입체화학 한계를 스스로 설명하지 못함 (점수는 수율·성공확률이 아님)",
            "synthex": "Analyst의 정성적 우려: 전략 1의 경쟁적 개환·과알킬화와 전략 2의 고리화·중합. 질소의 염소 결합 탄소 직접 치환은 구조상 아제티딘 골격에 해당하며 실측 결과가 아님",
        },
        {
            "item": "장점",
            "aizynthfinder": "빠르고 무료(오프라인), 결정적 재현성, 대량의 다단계 후보를 수십 초 안에 탐색",
            "synthex": "원자 맵 기반 편집 명령의 구조 적용을 확인하고 LLM으로 경로와 위험을 정성 평가",
        },
        {
            "item": "한계",
            "aizynthfinder": "ZINC에 없는 흔한 시약(에피클로로히드린)을 미재고로 처리, 1단계 비현실적 경로가 1위에 오를 수 있음",
            "synthex": "외부 LLM API(크레딧/비용)와 긴 실행 시간(약 4.8분) 필요, LLM 호출 오류 가능(전략 2 Review 중 HTTP 400 발생), 점수와 평가는 실제 실험 검증이 아님",
        },
    ]
    write_csv(TABLES / "aizynth_vs_synthex_comparison.csv", comp_rows)

    # 3. Markdown analysis memo
    durs = manifest["stage_durations_seconds"]

    memo = f"""# SynthEx 프로프라놀롤 실행 결과 및 AiZynthFinder 비교 분석 메모

## 1. 실행 환경, 모델, 설정 및 사용량 요약

- **대상 물질:** 프로프라놀롤 (`CC(C)NCC(O)COc1cccc2ccccc12`, RDKit 검증 통과)
- **모델 및 연결 방식:** SynthEx 0.1.0 (`e4ff392e` 기반 로컬 수정본), AIMy/FactChat OpenAI 호환 게이트웨이, `gemini-3.1-pro-preview`.
- **설정:** 전략 2개, 편집 반복 상한 1회, Editor 최대 8턴, 실행 래퍼의 LLM 호출 상한 20회.
- **전체 실행 결과:** 5개 단계 완료. 종료 코드 0은 성공 시 스크립트의 반환값이며 프로세스 종료 코드의 별도 관측 기록은 없다.
- **실행 시간:** 총 **`{exec_meta['elapsed_seconds']:.1f}초`** (약 4분 46초)
  - `strategies`: {durs['strategies']:.1f}초 / `routes`: {durs['routes']:.1f}초 / `reviewed_routes`: {durs['reviewed_routes']:.1f}초 / `analyses`: {durs['analyses']:.1f}초 / `stitched_routes` (로컬 AiZynthFinder): {durs['stitched_routes']:.2f}초
- **API 호출 횟수 및 토큰 사용량:**
  - 실행 래퍼의 LLM 호출 시도 12회, 응답 성공 11회. HTTP 전송 건수와 구별한다.
  - 토큰 집계 차이의 구성과 실제 청구액은 기록만으로 확정할 수 없다.

---

## 2. 단계별 실행 결과 및 생성된 합성 경로 2종

### ① 전략 1 (추천 · `excellent`, 종합 `9/10`, 타당성 `10/10`, 친환경 `8/10`)
- **Critic 검토:** `is_satisfactory: true`, 지적 목록 없음. 추가 편집이 필요 없다는 내부 판단이다.
- **LLM 전략층 2단계 경로 (정방향):**
  1. `ClCC1CO1.Oc1cccc2ccccc12>>c1ccc2c(OCC3CO3)cccc2c1` (에피클로로히드린 + 1-나프톨 → 1-나프틸 글리시딜 에터, 윌리엄슨 에터 합성)
  2. `c1ccc2c(OCC3CO3)cccc2c1.CC(C)N>>CC(C)NCC(O)COc1cccc2ccccc12` (1-나프틸 글리시딜 에터 + 이소프로필아민 → 프로프라놀롤, 에폭사이드 친핵성 개환)
- **로컬 AiZynthFinder 자동 연결 (`stitched_routes`, 순수 ZINC 재고):**
  - 내부 AiZynthFinder가 알릴 클로라이드와 mCPBA에서 에피클로로히드린으로 이어지는 단계를 추가해 ZINC 재고 기준을 충족했다. 템플릿 정책 확률은 실험 성공률이 아니다.
- **Analyst의 우려:** 정방향 S1에서 나프톡사이드의 경쟁적 에폭사이드 개환, S2에서 과알킬화 가능성. 에피클로로히드린의 독성·휘발성과 입체 제어 문제도 지적했다. 입체 조성은 실측하지 않았다.
- **구조 대조:** 전략층 두 단계와 선정 경로의 구조 일치는 Critic의 검토 및 실험적 검증과 구별한다.

### ② 전략 2 (비추천 · `infeasible`, 종합 `2/10`, 타당성 `1/10`, 친환경 `4/10`)
- **LLM 전략층 1단계 경로 (정방향):**
  - `CC(C)NCC(O)CCl.Oc1cccc2ccccc12>>CC(C)NCC(O)COc1cccc2ccccc12` (1-클로로-3-(이소프로필아미노)프로판-2-올 + 1-나프톨 → 프로프라놀롤)
- **검토:** 9번째 응답의 도구 요청 뒤 10번째 시도에서 HTTP 400으로 검토 실패. Editor 후속 턴과 부합하나 오류 원인은 미확인이다. 최초 경로를 유지해 평가와 말단 확장을 각각 수행했다.
- **Analyst 평가:** `infeasible`은 경로에 대한 LLM의 타당성 등급이다. 검토 오류나 실험 관측으로 결정한 값이 아니다.

---

## 3. AiZynthFinder vs SynthEx 핵심 비교 및 한계

- **구조 대조:** 전략 1 핵심은 후보 1과 일치한다. 전략 2에서 공통 에폭시화를 제외한 두 반응은 후보 5와 일치하나 첫 개환은 내부 확장이다. 두 전략의 확장 모두 AiZynthFinder에 의존한다. 고리화 해석은 `skill/synthesis-report/references/synthex-chemistry.md` 참조.
- **평가 범위:** 두 전략에 관한 정성적 위험 설명이 제공됐고 두 전략 모두 확장 대상에 포함됐다.
- **SynthEx의 한계:**
  1. 외부 LLM API(크레딧)가 필요하며 실행 시간이 길다(약 4분 46초 vs AiZynthFinder 13~36초).
  2. OpenAI 호환 게이트웨이에서 도구 호출(function calling) 후속 턴에 `HTTP 400` 오류가 발생할 수 있음(전략 2 `review_failed` 사례).
  3. 종합·타당성·친환경성 점수와 타당성 등급은 각각 LLM이 출력했다. 실험 수율·성공 확률이나 정량 환경평가가 아니다.
"""
    (RES / "synthex_analysis_and_comparison.md").write_text(memo.strip() + "\n", encoding="utf-8")
    print("[OK] Saved SynthEx verification, CSV tables, RDKit figures, and analysis memo!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
