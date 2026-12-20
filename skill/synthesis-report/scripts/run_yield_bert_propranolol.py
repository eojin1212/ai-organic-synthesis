#!/usr/bin/env python
"""Run inference with the existing Yield-BERT checkpoint (Buchwald-Hartwig HTE) without retraining.

1. Verifies the existing checkpoint on in-domain held-out controls from Dreher & Doyle FullCV_01.
2. Runs out-of-domain diagnostic inference on the two Propranolol synthesis steps from route_reactions.json,
   strictly separating raw diagnostic numbers from valid yield predictions (marked non-applicable).

All outputs are saved inside final-project/results/propranolol/raw/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
import platform
import shlex
import subprocess
import sys
import time
from pathlib import Path
from project_paths import PROJECT, WORKSPACE, location, require_files, require_modules

RXN_YIELDS_REPO = location("rxn_yields_repo", WORKSPACE / "external_repos/rxn_yields")
sys.path.insert(0, str(RXN_YIELDS_REPO))
require_modules('numpy', 'pandas', 'torch', 'rxn_yields', 'rxnfp', 'transformers')
import numpy as np
import pandas as pd
import torch
from rxn_yields.data import generate_buchwald_hartwig_rxns
from rxnfp.tokenization import SmilesTokenizer
from transformers import BertForSequenceClassification


FINAL = PROJECT
CKPT_DIR = location("yieldbert_checkpoint", WORKSPACE / "yield_prediction_results/yield_bert_buchwald_hartwig_ckpt")
CLASS_RES_JSON = location("yieldbert_class_results", WORKSPACE / "yield_prediction_results/yield_bert_bh_results.json")
BH_XLSX = location("bh_xlsx", WORKSPACE / "external_repos/drfp/data/Dreher_and_Doyle_input_data.xlsx")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def git_rev(repo_dir: Path) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def predict_single(
    model: BertForSequenceClassification,
    tokenizer: SmilesTokenizer,
    rxn_smiles: str,
    mean_y: float,
    std_y: float,
    device: torch.device,
    max_len: int = 300,
) -> dict:
    tokens_no_special = tokenizer.tokenize(rxn_smiles)
    unk_tok = tokenizer.unk_token or "[UNK]"
    unk_tokens = [t for t in tokens_no_special if t == unk_tok]
    enc = tokenizer(rxn_smiles, truncation=True, max_length=max_len, add_special_tokens=True)
    truncated = len(tokens_no_special) + 2 > max_len

    input_ids = torch.tensor([enc["input_ids"]], dtype=torch.long, device=device)
    attn_mask = torch.tensor([enc["attention_mask"]], dtype=torch.long, device=device)
    model.eval()
    with torch.no_grad():
        norm_val = float(model(input_ids=input_ids, attention_mask=attn_mask).logits.squeeze().cpu().item())

    raw_unclipped = norm_val * std_y + mean_y
    raw_clipped = float(np.clip(raw_unclipped, 0.0, 100.0))
    return {
        "normalized_model_output": round(norm_val, 6),
        "raw_unclipped_percent": round(raw_unclipped, 4),
        "raw_clipped_percent": round(raw_clipped, 4),
        "token_count_without_special_tokens": len(tokens_no_special),
        "unknown_token_count": len(unk_tokens),
        "unknown_tokens": unk_tokens,
        "input_truncated": truncated,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--route-reactions",
        type=Path,
        default=FINAL / "results" / "propranolol" / "raw" / "route_reactions.json",
    )
    ap.add_argument(
        "--outdir",
        type=Path,
        default=FINAL / "results" / "propranolol" / "raw",
    )
    args = ap.parse_args()
    require_files(route_reactions=args.route_reactions, scaler=CKPT_DIR / "yield_scaler.json", vocab=CKPT_DIR / "vocab.txt", config=CKPT_DIR / "config.json", bh_xlsx=BH_XLSX, yieldbert_class_results=CLASS_RES_JSON)
    if not any(CKPT_DIR.glob("*.bin")) and not any(CKPT_DIR.glob("*.safetensors")):
        raise SystemExit("Missing Yield-BERT weights. Check yieldbert_checkpoint in .local-paths.json.")
    args.outdir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[INFO] Device: {device}")
    print(f"[INFO] Loading existing Yield-BERT checkpoint: {CKPT_DIR}")

    scaler = json.loads((CKPT_DIR / "yield_scaler.json").read_text(encoding="utf-8"))
    mean_y = float(scaler["mean"])
    std_y = float(scaler["std"])

    tokenizer = SmilesTokenizer(str(CKPT_DIR / "vocab.txt"))
    model = BertForSequenceClassification.from_pretrained(str(CKPT_DIR)).to(device)
    model.eval()

    # 1. Re-verify on the 3 diverse in-domain held-out controls from class results
    class_prev = json.loads(CLASS_RES_JSON.read_text(encoding="utf-8"))
    class_controls = []
    print("\n[CONTROL 1] Re-running 3 diverse held-out Buchwald-Hartwig controls from class test split:")
    for ex in class_prev["examples"]:
        pred = predict_single(model, tokenizer, ex["reaction_smiles"], mean_y, std_y, device)
        true_y = float(ex["experimental_yield_pct"])
        abs_err = abs(pred["raw_clipped_percent"] - true_y)
        rec = {
            "control_id": f"BH_class_{ex['example_id']}",
            "control_group": "class_diverse_heldout_3",
            "aryl_halide": ex["aryl_halide"],
            "reaction_smiles": ex["reaction_smiles"],
            "true_yield_percent": true_y,
            "predicted_yield_percent": round(pred["raw_clipped_percent"], 2),
            "absolute_error_pp": round(abs_err, 2),
            "class_previous_predicted_percent": ex["predicted_yield_pct"],
            "token_count_without_special_tokens": pred["token_count_without_special_tokens"],
            "unknown_token_count": pred["unknown_token_count"],
            "input_truncated": pred["input_truncated"],
            "in_training_domain": True,
        }
        class_controls.append(rec)
        print(
            f"  {rec['control_id']}: true={true_y:.2f}% | pred={rec['predicted_yield_percent']:.2f}% | "
            f"abs_err={rec['absolute_error_pp']:.2f}%p (unk={pred['unknown_token_count']})"
        )

    # 2. Additional same-substrate held-out controls (same aryl halide IC1=NC=CC=C1, differing conditions)
    print("\n[CONTROL 2] Running 3 same-substrate held-out controls (IC1=NC=CC=C1, condition sensitivity):")
    df = pd.read_excel(BH_XLSX, sheet_name="FullCV_01")
    test_df = df.iloc[2767:].copy().reset_index(drop=True)
    test_df["rxn"] = generate_buchwald_hartwig_rxns(test_df)
    sub_df = test_df[test_df["Aryl halide"] == "IC1=NC=CC=C1"].sort_values("Output", ascending=False).reset_index(drop=True)
    same_sub_controls = []
    if len(sub_df) >= 3:
        picks = [int(len(sub_df) * 0.15), int(len(sub_df) * 0.50), int(len(sub_df) * 0.85)]
        for idx_label, row_idx in zip(["A", "B", "C"], picks):
            row = sub_df.iloc[row_idx]
            rxn_s = str(row["rxn"])
            true_y = float(row["Output"])
            pred = predict_single(model, tokenizer, rxn_s, mean_y, std_y, device)
            abs_err = abs(pred["raw_clipped_percent"] - true_y)
            rec = {
                "control_id": f"BH_same_sub_{idx_label}",
                "control_group": "same_substrate_condition_sensitivity",
                "aryl_halide": str(row["Aryl halide"]),
                "ligand": str(row["Ligand"]),
                "base": str(row["Base"]),
                "additive": str(row["Additive"]),
                "reaction_smiles": rxn_s,
                "true_yield_percent": round(true_y, 2),
                "predicted_yield_percent": round(pred["raw_clipped_percent"], 2),
                "absolute_error_pp": round(abs_err, 2),
                "token_count_without_special_tokens": pred["token_count_without_special_tokens"],
                "unknown_token_count": pred["unknown_token_count"],
                "input_truncated": pred["input_truncated"],
                "in_training_domain": True,
            }
            same_sub_controls.append(rec)
            print(
                f"  {rec['control_id']}: true={rec['true_yield_percent']:.2f}% | "
                f"pred={rec['predicted_yield_percent']:.2f}% | abs_err={rec['absolute_error_pp']:.2f}%p"
            )

    # 3. Propranolol 2-step out-of-domain diagnostic inference
    route = json.loads(args.route_reactions.read_text(encoding="utf-8"))
    route_step_results = []
    print("\n[PROPRANOLOL] Running out-of-domain diagnostic inference on 2 route steps:")
    step_classes = {
        1: "에피클로로히드린과 1-나프톨의 글리시딜 아릴 에터 형성 (페놀성 O-알킬화)",
        2: "말단 에폭사이드의 아민 친핵성 개환 반응 (베타-아미노 알코올 형성)",
    }
    for st in route["steps"]:
        step_no = st["forward_step"]
        rxn_smi = st["reaction_smiles"]
        pred = predict_single(model, tokenizer, rxn_smi, mean_y, std_y, device)
        rec = {
            "forward_step": step_no,
            "step_id": st["id"],
            "forward_reaction_smiles": rxn_smi,
            "verified_reaction_class_ko": step_classes[step_no],
            "model_input_variant": "structure_only_reactants_to_product",
            "execution_status": "모델 실행 성공",
            "domain_status": "학습 범위 외 예측",
            "input_completeness_status": "입력 정보 부족",
            "reliability_status": "신뢰 가능한 수율 산정 불가",
            "matches_training_reaction_class": False,
            "conditions_present_in_input": False,
            "applicable_as_yield_prediction": False,
            "reported_yield_percent": None,
            "raw_diagnostic_output_percent": round(pred["raw_clipped_percent"], 2),
            "raw_unclipped_percent": pred["raw_unclipped_percent"],
            "normalized_model_output": pred["normalized_model_output"],
            "token_count_without_special_tokens": pred["token_count_without_special_tokens"],
            "unknown_token_count": pred["unknown_token_count"],
            "unknown_tokens": pred["unknown_tokens"],
            "input_truncated": pred["input_truncated"],
            "applicability_reason_ko": (
                "기존 Yield-BERT 체크포인트는 팔라듐 촉매·리간드·염기·첨가제가 모두 포함된 "
                "Buchwald-Hartwig C-N 커플링 반응으로만 학습되었다. 프로프라놀롤의 이 단계는 "
                "반응 유형이 완전히 다르고(학습 범위 외), 입력에도 반응물과 생성물만 있어 조건 성분이 빠져 있다(입력 정보 부족). "
                "따라서 모델이 반환한 원시 수치는 진단값일 뿐 신뢰 가능한 수율로 사용할 수 없다."
            ),
        }
        route_step_results.append(rec)
        print(
            f"  Step {step_no} ({st['id']}): raw_diagnostic={rec['raw_diagnostic_output_percent']:.2f}% | "
            f"applicable={rec['applicable_as_yield_prediction']} | unk={pred['unknown_token_count']}"
        )

    elapsed = round(time.perf_counter() - t0, 4)

    result_obj = {
        "model": "Yield-BERT (existing class checkpoint fine-tuned from rxnfp bert_pretrained on Buchwald-Hartwig FullCV_01)",
        "official_github": "https://github.com/rxn4chemistry/rxn_yields",
        "rxn_yields_local_commit": git_rev(RXN_YIELDS_REPO),
        "checkpoint_dir": str(CKPT_DIR),
        "checkpoint_config_sha256": sha256_file(CKPT_DIR / "config.json"),
        "training_data_source": "Dreher & Doyle Buchwald-Hartwig HTE dataset (Dreher_and_Doyle_input_data.xlsx, sheet=FullCV_01)",
        "training_data_sha256": sha256_file(BH_XLSX),
        "training_reaction_class": "Pd-catalyzed Buchwald-Hartwig C-N cross-coupling",
        "input_format": "아릴 할라이드 . 아민(4-메틸아닐린) . Pd 촉매 . 리간드 . 염기 . 첨가제 >> 생성물 (Reaction SMILES)",
        "output_format": "정규화된 연속 회귀값 1개 → 학습 평균(32.71%)·표준편차(27.16%)로 역변환한 예측 수율(%)",
        "scaler": scaler,
        "existing_class_heldout_metrics": {
            "source_file": str(CLASS_RES_JSON),
            "train_samples": class_prev["train_samples"],
            "test_samples": class_prev["test_samples"],
            "best_epoch": class_prev["best_epoch"],
            "test_r2": class_prev["test_r2"],
            "test_mae_pp": class_prev["test_mae_pct"],
        },
        "reexecuted_in_domain_controls_diverse": class_controls,
        "reexecuted_in_domain_controls_same_substrate": same_sub_controls,
        "route_step_results": route_step_results,
        "applicable_route_step_count": 0,
        "overall_route_yield_calculated": False,
        "overall_route_yield_reason": "신뢰 가능한 단계별 수율이 확보되지 않아 전체 합성 수율을 계산하지 않음.",
        "elapsed_seconds": elapsed,
    }
    out_res = args.outdir / "yieldbert_route_results.json"
    out_res.write_text(json.dumps(result_obj, indent=2, ensure_ascii=False), encoding="utf-8")

    meta = {
        "executed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command_argv": sys.argv,
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "device": str(device),
        "versions": {
            "rxn_yields": importlib.metadata.version("rxn_yields"),
            "rxnfp": importlib.metadata.version("rxnfp"),
            "torch": importlib.metadata.version("torch"),
            "transformers": importlib.metadata.version("transformers"),
            "pandas": importlib.metadata.version("pandas"),
        },
        "checkpoint_retrained": False,
        "checkpoint_dir": str(CKPT_DIR),
        "elapsed_seconds": elapsed,
        "output_json": str(out_res),
    }
    out_meta = args.outdir / "yieldbert_execution_metadata.json"
    out_meta.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[OK] Saved: {out_res}")
    print(f"[OK] Saved: {out_meta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
