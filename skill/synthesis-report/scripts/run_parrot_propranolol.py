#!/usr/bin/env python
"""Run Parrot reaction condition prediction using existing synth_env and Parrot USPTO checkpoint.

Reads reaction SMILES from final-project/results/propranolol/raw/route_reactions.json,
writes parrot_input.txt inside final-project/results/propranolol/raw/, invokes existing
Parrot/inference.py (CPU mode, --gpu -1) without modifying any files inside Parrot/,
and saves verbatim CSV output, logs, and execution metadata inside final-project.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.metadata
import json
import platform
import shlex
import subprocess
import sys
import time
from pathlib import Path
from project_paths import PROJECT, WORKSPACE, location, require_files


def git_rev(repo_dir: Path) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--route-reactions",
        type=Path,
        default=PROJECT / "results/propranolol/raw/route_reactions.json",
    )
    ap.add_argument(
        "--parrot-dir",
        type=Path,
        default=location("parrot_dir", WORKSPACE / "Parrot"),
    )
    ap.add_argument(
        "--config-rel",
        default="configs/config_inference_use_uspto.yaml",
    )
    ap.add_argument(
        "--outdir",
        type=Path,
        default=PROJECT / "results/propranolol/raw",
    )
    ap.add_argument(
        "--logdir",
        type=Path,
        default=PROJECT / "logs",
    )
    args = ap.parse_args()

    require_files(route_reactions=args.route_reactions, parrot_dir=args.parrot_dir / "inference.py", config_rel=args.parrot_dir / args.config_rel)
    python = location("parrot_python", sys.executable)
    require_files(parrot_python=python)
    route_data = json.loads(args.route_reactions.read_text(encoding="utf-8"))
    args.outdir.mkdir(parents=True, exist_ok=True)
    args.logdir.mkdir(parents=True, exist_ok=True)

    input_txt = args.outdir / "parrot_input.txt"
    output_csv = args.outdir / "parrot_raw.csv"

    rxns = [st["reaction_smiles"] for st in route_data["steps"]]
    input_txt.write_text("\n".join(rxns) + "\n", encoding="utf-8")

    cmd = [
        str(python),
        "inference.py",
        "--config_path",
        args.config_rel,
        "--input_path",
        str(input_txt.resolve()),
        "--output_path",
        str(output_csv.resolve()),
        "--num_workers",
        "1",
        "--inference_batch_size",
        "1",
        "--gpu",
        "-1",
    ]
    print(f"[INFO] Running Parrot from cwd={args.parrot_dir}")
    print(f"[INFO] Command: {' '.join(cmd)}")

    t0 = time.perf_counter()
    completed = subprocess.run(
        cmd,
        cwd=str(args.parrot_dir.resolve()),
        text=True,
        capture_output=True,
        check=False,
    )
    elapsed = round(time.perf_counter() - t0, 4)

    stdout_log = args.logdir / "parrot_stdout.log"
    stderr_log = args.logdir / "parrot_stderr.log"
    stdout_log.write_text(completed.stdout, encoding="utf-8")
    stderr_log.write_text(completed.stderr, encoding="utf-8")

    print(f"[INFO] Parrot ExitCode={completed.returncode} | elapsed={elapsed}s")
    if completed.returncode != 0:
        print("[ERROR] Parrot failed! Check logs:", stderr_log)
        print(completed.stderr[-2000:])
        return completed.returncode

    meta = {
        "executed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "wrapper_command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "parrot_command": cmd,
        "parrot_command_str": " ".join(shlex.quote(a) for a in cmd),
        "parrot_working_directory": str(args.parrot_dir.resolve()),
        "parrot_git_commit": git_rev(args.parrot_dir),
        "config_path": str((args.parrot_dir / args.config_rel).resolve()),
        "checkpoint_dir": str((args.parrot_dir / "outputs" / "Parrot_train_in_USPTO_Condition_enhance").resolve()) if args.config_rel == "configs/config_inference_use_uspto.yaml" else None,
        "predicts_temperature": False,
        "temperature_note": "Public USPTO-Condition checkpoint sets use_temperature: false (temperature prediction unsupported).",
        "python_executable": str(python),
        "python_version": platform.python_version(),
        "versions": {
            "torch": importlib.metadata.version("torch"),
            "transformers": importlib.metadata.version("transformers"),
            "pandas": importlib.metadata.version("pandas"),
        },
        "elapsed_seconds": elapsed,
        "return_code": completed.returncode,
        "input_file": str(input_txt.resolve()),
        "output_raw_csv": str(output_csv.resolve()),
        "stdout_log": str(stdout_log.resolve()),
        "stderr_log": str(stderr_log.resolve()),
    }
    meta_out = args.outdir / "parrot_execution_metadata.json"
    meta_out.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[OK] Saved Parrot raw CSV: {output_csv}")
    print(f"[OK] Saved metadata: {meta_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
