#!/usr/bin/env python
"""Run inference with the existing DRFP + RandomForest model (AstraZeneca ELN) without retraining.

1. Re-verifies the existing drfp_az_rf_model.joblib checkpoint on the full Fold 1 held-out test set
   (225 unseen AstraZeneca ELN C-N coupling reactions) + 3 representative controls + mean baseline.
2. Runs out-of-domain diagnostic inference on the two Propranolol synthesis steps from route_reactions.json,
   recording active DRFP bits, tree-level std dev, and nearest training Tanimoto similarity while
   strictly separating raw diagnostic numbers from valid yield predictions (marked non-applicable).

All outputs are saved inside final-project/results/propranolol/raw/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
import pickle
import platform
import shlex
import subprocess
import sys
import time
from pathlib import Path
from project_paths import PROJECT, WORKSPACE, location, require_files, require_modules

DRFP_REPO = location("drfp_repo", WORKSPACE / "external_repos/drfp")
# Match exact DRFP import path used when drfp_az_rf_model.joblib was trained in run_drfp_az.py
sys.path.insert(0, str(DRFP_REPO / "src"))

require_modules('joblib', 'numpy', 'pandas', 'drfp', 'sklearn')
import joblib
import numpy as np
import pandas as pd
from drfp import DrfpEncoder
import drfp as drfp_mod
from sklearn.metrics import mean_absolute_error, r2_score


FINAL = PROJECT
AZ_DIR = location("az_dir", DRFP_REPO / "data/az")
CKPT_PATH = location("drfp_checkpoint", WORKSPACE / "yield_prediction_results/drfp_az_rf_model.joblib")
CLASS_RES_JSON = location("drfp_class_results", WORKSPACE / "yield_prediction_results/drfp_az_results.json")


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


def tanimoto_top_k(query_fp: np.ndarray, train_fps: np.ndarray, train_smiles: list[str], train_yields: np.ndarray, k: int = 3) -> list[dict]:
    q = query_fp.astype(bool)
    t = train_fps.astype(bool)
    inter = np.logical_and(t, q).sum(axis=1)
    union = np.logical_or(t, q).sum(axis=1)
    sims = np.divide(inter, union, out=np.zeros_like(inter, dtype=float), where=union > 0)
    top_idx = np.argsort(sims)[::-1][:k]
    return [
        {
            "tanimoto_similarity": round(float(sims[i]), 4),
            "training_reaction_smiles": train_smiles[i],
            "training_yield_percent": round(float(train_yields[i]), 2),
        }
        for i in top_idx
    ]


def rf_predict_with_std(model, fp_2d: np.ndarray) -> tuple[float, float]:
    tree_preds = np.array([est.predict(fp_2d)[0] for est in model.estimators_], dtype=np.float64)
    return float(tree_preds.mean()), float(tree_preds.std())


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
    require_files(route_reactions=args.route_reactions, drfp_checkpoint=CKPT_PATH, drfp_class_results=CLASS_RES_JSON, az_csv=AZ_DIR / "az_no_rdkit.csv", az_split=AZ_DIR / "train_test_idxs.pickle")
    args.outdir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    print(f"[INFO] Loading existing DRFP RandomForest checkpoint: {CKPT_PATH}")
    model = joblib.load(CKPT_PATH)
    class_prev = json.loads(CLASS_RES_JSON.read_text(encoding="utf-8"))

    az_csv = AZ_DIR / "az_no_rdkit.csv"
    az_splits_pkl = AZ_DIR / "train_test_idxs.pickle"
    df = pd.read_csv(az_csv)
    df["smiles"] = (
        df["reactant_smiles"]
        + "."
        + df["solvent_smiles"]
        + "."
        + df["base_smiles"]
        + ">>"
        + df["product_smiles"]
    )
    with az_splits_pkl.open("rb") as f:
        split_idxs = pickle.load(f)

    train_ids = list(split_idxs["train_idx"][1])
    test_ids = list(split_idxs["test_idx"][1])

    print(f"[INFO] Encoding {len(df)} AstraZeneca ELN reactions (2048-bit, radius=3, rings=True, H=True)...")
    X_all = np.asarray(
        DrfpEncoder.encode(
            df["smiles"].tolist(),
            n_folded_length=2048,
            radius=3,
            rings=True,
            include_hydrogens=True,
        ),
        dtype=np.float32,
    )
    y_all = df["yield"].to_numpy(dtype=np.float32)

    X_train, y_train = X_all[train_ids], y_all[train_ids]
    X_test, y_test = X_all[test_ids], y_all[test_ids]
    train_smiles_list = df.iloc[train_ids]["smiles"].tolist()

    # 1. Full Fold 1 held-out test re-evaluation (using existing saved model, NO retraining!)
    y_pred_test = model.predict(X_test)
    re_r2 = float(r2_score(y_test, y_pred_test))
    re_mae = float(mean_absolute_error(y_test, y_pred_test))
    mean_baseline_pred = float(y_train.mean())
    mean_baseline_mae = float(mean_absolute_error(y_test, np.full_like(y_test, mean_baseline_pred)))

    print(
        f"[CONTROL FULL] Fold 1 Held-out (n={len(y_test)}): "
        f"R2={re_r2:.4f}, MAE={re_mae:.2f}%p (Mean-Baseline MAE={mean_baseline_mae:.2f}%p)"
    )

    # 2. Re-verify the 3 representative unseen test controls from class results
    controls = []
    print("\n[CONTROL 3] Re-running 3 representative AstraZeneca ELN held-out controls:")
    for ex in class_prev["examples"]:
        rxn_smi = ex["reaction_smiles"]
        fp = np.asarray(
            DrfpEncoder.encode(
                [rxn_smi],
                n_folded_length=2048,
                radius=3,
                rings=True,
                include_hydrogens=True,
            ),
            dtype=np.float32,
        )
        pred_mean, pred_std = rf_predict_with_std(model, fp)
        true_y = float(ex["experimental_yield_pct"])
        abs_err = abs(pred_mean - true_y)
        rec = {
            "control_id": f"AZ_ELN_ID_{ex['az_record_id']}",
            "az_record_id": ex["az_record_id"],
            "reaction_smiles": rxn_smi,
            "active_drfp_bits": int(fp[0].sum()),
            "true_yield_percent": true_y,
            "predicted_yield_percent": round(pred_mean, 2),
            "tree_std_pp": round(pred_std, 2),
            "absolute_error_pp": round(abs_err, 2),
            "class_previous_predicted_percent": ex["predicted_yield_pct"],
            "in_training_domain": True,
        }
        controls.append(rec)
        print(
            f"  {rec['control_id']}: true={true_y:.2f}% | pred={rec['predicted_yield_percent']:.2f}% "
            f"(±{rec['tree_std_pp']:.2f}%p) | abs_err={rec['absolute_error_pp']:.2f}%p | bits={rec['active_drfp_bits']}/2048"
        )

    # 3. Propranolol 2-step out-of-domain diagnostic inference
    route = json.loads(args.route_reactions.read_text(encoding="utf-8"))
    step_classes = {
        1: "에피클로로히드린과 1-나프톨의 글리시딜 아릴 에터 형성 (페놀성 O-알킬화)",
        2: "말단 에폭사이드의 아민 친핵성 개환 반응 (베타-아미노 알코올 형성)",
    }
    route_step_results = []
    print("\n[PROPRANOLOL] Running out-of-domain diagnostic inference on 2 route steps:")
    for st in route["steps"]:
        step_no = st["forward_step"]
        rxn_smi = st["reaction_smiles"]
        fp = np.asarray(
            DrfpEncoder.encode(
                [rxn_smi],
                n_folded_length=2048,
                radius=3,
                rings=True,
                include_hydrogens=True,
            ),
            dtype=np.float32,
        )
        pred_mean, pred_std = rf_predict_with_std(model, fp)
        nearest = tanimoto_top_k(fp[0], X_train, train_smiles_list, y_train, k=3)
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
            "raw_diagnostic_output_percent": round(pred_mean, 2),
            "tree_prediction_std_pp": round(pred_std, 2),
            "active_drfp_bits": int(fp[0].sum()),
            "drfp_total_bits": 2048,
            "max_training_tanimoto_similarity": nearest[0]["tanimoto_similarity"],
            "nearest_training_reactions": nearest,
            "applicability_reason_ko": (
                "DRFP 자체는 반응 구조를 2048개 이진 숫자로 바꾸는 지문 도구이며, 수율 예측은 "
                "AstraZeneca ELN의 팔라듐 촉매 C-N 커플링 반응(반응물·리간드·용매·염기 포함)으로 학습된 "
                "Random Forest 모델이 수행한다. 프로프라놀롤의 이 단계는 반응 유형이 다르고(학습 데이터와의 최대 Tanimoto 유사도 "
                f"{nearest[0]['tanimoto_similarity']:.4f}), 용매·염기 등 조건 성분도 빠져 있어(입력 정보 부족) "
                "원시 출력을 신뢰 가능한 수율로 사용할 수 없다."
            ),
        }
        route_step_results.append(rec)
        print(
            f"  Step {step_no} ({st['id']}): raw_diagnostic={rec['raw_diagnostic_output_percent']:.2f}% "
            f"(tree_std={rec['tree_prediction_std_pp']:.2f}%p) | active_bits={rec['active_drfp_bits']}/2048 | "
            f"max_tanimoto={rec['max_training_tanimoto_similarity']:.4f} | applicable={rec['applicable_as_yield_prediction']}"
        )

    elapsed = round(time.perf_counter() - t0, 4)

    heldout_obj = {
        "dataset": "AstraZeneca ELN C-N coupling dataset (az_no_rdkit.csv)",
        "dataset_path": str(az_csv),
        "dataset_sha256": sha256_file(az_csv),
        "split_file": str(az_splits_pkl),
        "split_fold_index": 1,
        "train_samples": len(train_ids),
        "test_samples": len(test_ids),
        "fingerprint_config": {
            "n_folded_length": 2048,
            "radius": 3,
            "rings": True,
            "include_hydrogens": True,
        },
        "regressor": {
            "type": "RandomForestRegressor",
            "n_estimators": int(model.n_estimators),
            "random_state": int(model.random_state),
            "checkpoint": str(CKPT_PATH),
            "checkpoint_sha256": sha256_file(CKPT_PATH),
            "retrained": False,
        },
        "existing_class_reported_metrics": {
            "source_file": str(CLASS_RES_JSON),
            "test_r2": class_prev["test_r2"],
            "test_mae_pp": class_prev["test_mae_pct"],
        },
        "reexecuted_heldout_metrics": {
            "test_r2": round(re_r2, 4),
            "test_mae_pp": round(re_mae, 2),
            "mean_baseline_prediction_percent": round(mean_baseline_pred, 2),
            "mean_baseline_mae_pp": round(mean_baseline_mae, 2),
        },
        "reexecuted_controls_3": controls,
    }
    out_heldout = args.outdir / "drfp_heldout_metrics.json"
    out_heldout.write_text(json.dumps(heldout_obj, indent=2, ensure_ascii=False), encoding="utf-8")

    route_obj = {
        "model": "DRFP (2048-bit, radius=3, rings=True, H=True) + existing RandomForestRegressor (1000 trees)",
        "official_github": "https://github.com/reymond-group/drfp",
        "drfp_local_commit": git_rev(DRFP_REPO),
        "drfp_module_file": str(drfp_mod.__file__),
        "drfp_role_explanation_ko": (
            "DRFP(Differential Reaction Fingerprint)는 화학 반응 전후에 생기고 사라지는 부분 구조의 차이를 "
            "2048칸짜리 0과 1 숫자 지문으로 변환하는 표현 도구이며, 실제 수율(%) 숫자를 예측하는 모델은 "
            "이 지문을 입력받는 Random Forest 회귀 모델이다."
        ),
        "training_data_source": "AstraZeneca ELN C-N coupling dataset (az_no_rdkit.csv, Fold 1: train 525 / test 225)",
        "training_reaction_class": "AstraZeneca ELN Buchwald-Hartwig / Pd-catalyzed C-N coupling",
        "input_format": "반응물(아민·아릴 할라이드·리간드) . 용매 . 염기 >> 생성물 (Reaction SMILES → 2048-bit DRFP)",
        "output_format": "Random Forest 1000개 결정나무 예측값의 평균(예측 수율 %) 및 나무 간 표준편차(%p)",
        "heldout_summary": heldout_obj["reexecuted_heldout_metrics"],
        "route_step_results": route_step_results,
        "applicable_route_step_count": 0,
        "overall_route_yield_calculated": False,
        "overall_route_yield_reason": "신뢰 가능한 단계별 수율이 확보되지 않아 전체 합성 수율을 계산하지 않음.",
        "elapsed_seconds": elapsed,
    }
    out_route = args.outdir / "drfp_route_results.json"
    out_route.write_text(json.dumps(route_obj, indent=2, ensure_ascii=False), encoding="utf-8")

    meta = {
        "executed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command_argv": sys.argv,
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "versions": {
            "drfp_installed_pkg": importlib.metadata.version("drfp"),
            "drfp_loaded_from": str(drfp_mod.__file__),
            "drfp_module_version": getattr(drfp_mod, "__version__", "unknown"),
            "scikit_learn": importlib.metadata.version("scikit-learn"),
            "joblib": importlib.metadata.version("joblib"),
            "numpy": importlib.metadata.version("numpy"),
            "pandas": importlib.metadata.version("pandas"),
        },
        "checkpoint_retrained": False,
        "checkpoint_path": str(CKPT_PATH),
        "elapsed_seconds": elapsed,
        "output_route_json": str(out_route),
        "output_heldout_json": str(out_heldout),
    }
    out_meta = args.outdir / "drfp_execution_metadata.json"
    out_meta.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[OK] Saved: {out_route}")
    print(f"[OK] Saved: {out_heldout}")
    print(f"[OK] Saved: {out_meta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
