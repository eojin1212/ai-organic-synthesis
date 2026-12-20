#!/usr/bin/env python
"""Run ASKCOS v2 FP condition prediction against the existing Docker container `context_recommender`.

Reads reaction SMILES from final-project/results/propranolol/raw/route_reactions.json,
calls POST http://127.0.0.1:9901/api/v2/condition/FP with n_conditions=3, and saves
verbatim raw JSON responses and execution metadata inside final-project.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import platform
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from project_paths import PROJECT, require_files, executable


def post_json(url: str, payload: dict, timeout: float = 60.0) -> tuple[int, dict | list]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = resp.status
        body = resp.read().decode("utf-8")
        return status, json.loads(body)


def wait_for_service(url: str, max_wait_s: int = 45) -> None:
    """Wait until the FastAPI docs/openapi endpoint responds."""
    t0 = time.perf_counter()
    last_err = None
    while time.perf_counter() - t0 < max_wait_s:
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                if resp.status == 200:
                    return
        except Exception as e:
            last_err = str(e)
            time.sleep(2)
    raise RuntimeError(f"ASKCOS service did not become ready at {url} within {max_wait_s}s: {last_err}")


def get_docker_info(container_name: str) -> dict:
    info = {"container_name": container_name}
    try:
        out = subprocess.check_output(
            [executable("docker", "docker"), "inspect", "--format", "{{.Config.Image}}|{{.State.Status}}|{{.Id}}", container_name],
            text=True,
            stderr=subprocess.STDOUT,
        ).strip()
        parts = out.split("|")
        if len(parts) == 3:
            info["image"] = parts[0]
            info["status"] = parts[1]
            info["container_id"] = parts[2][:12]
    except Exception as e:
        info["docker_inspect_error"] = str(e)
    try:
        info["docker_version"] = subprocess.check_output([executable("docker", "docker"), "--version"], text=True).strip()
    except Exception:
        pass
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--route-reactions",
        type=Path,
        default=PROJECT / "results/propranolol/raw/route_reactions.json",
    )
    ap.add_argument(
        "--outdir",
        type=Path,
        default=PROJECT / "results/propranolol/raw",
    )
    ap.add_argument("--base-url", default="http://127.0.0.1:9901")
    ap.add_argument("--n-conditions", type=int, default=3)
    ap.add_argument("--container-name", default="context_recommender")
    args = ap.parse_args()

    require_files(route_reactions=args.route_reactions)
    executable("docker", "docker")
    route_data = json.loads(args.route_reactions.read_text(encoding="utf-8"))
    args.outdir.mkdir(parents=True, exist_ok=True)

    health_url = f"{args.base_url}/openapi.json"
    endpoint_url = f"{args.base_url}/api/v2/condition/FP"
    print(f"[INFO] Checking ASKCOS service readiness at {health_url} ...")
    wait_for_service(health_url, max_wait_s=45)
    print(f"[INFO] Service ready. Calling {endpoint_url}")

    raw_results = []
    t_total_start = time.perf_counter()
    for st in route_data["steps"]:
        payload = {
            "smiles": st["reaction_smiles"],
            "reagents": [],
            "n_conditions": args.n_conditions,
        }
        print(f"[STEP {st['forward_step']} ({st['id']})] POST {endpoint_url} smiles={st['reaction_smiles']}")
        t0 = time.perf_counter()
        status, resp_json = post_json(endpoint_url, payload, timeout=120.0)
        elapsed = round(time.perf_counter() - t0, 4)
        print(f"  HTTP {status} | elapsed={elapsed}s | candidates={len(resp_json) if isinstance(resp_json, list) else 'N/A'}")
        raw_results.append(
            {
                "forward_step": st["forward_step"],
                "step_id": st["id"],
                "endpoint": endpoint_url,
                "http_status": status,
                "elapsed_seconds": elapsed,
                "request": payload,
                "response": resp_json,
                "status": "real_inference",
            }
        )

    total_elapsed = round(time.perf_counter() - t_total_start, 4)
    raw_out = args.outdir / "askcos_raw.json"
    raw_out.write_text(json.dumps(raw_results, indent=2, ensure_ascii=False), encoding="utf-8")

    meta = {
        "executed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command_argv": sys.argv,
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "docker": get_docker_info(args.container_name),
        "model": "ASKCOS context_recommender v2 FP",
        "endpoint": endpoint_url,
        "n_conditions_requested": args.n_conditions,
        "total_elapsed_seconds": total_elapsed,
        "notes": [
            "Temperature returned by ASKCOS is in Kelvin (C = K - 273.15).",
            "Only reactants carry role='REACTANT'; added agents do not have explicit solvent/reagent/catalyst roles from the API.",
            "amt values are returned without defined physical units and are recorded raw only.",
            "score is a model ranking score (product of condition probabilities), NOT reaction yield or guaranteed success rate.",
        ],
        "output_raw_json": str(raw_out),
    }
    meta_out = args.outdir / "askcos_execution_metadata.json"
    meta_out.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[OK] Saved raw JSON: {raw_out}")
    print(f"[OK] Saved metadata: {meta_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
