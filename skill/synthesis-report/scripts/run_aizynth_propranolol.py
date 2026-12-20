#!/usr/bin/env python
"""Run AiZynthFinder retrosynthesis search for Propranolol using existing synth_env & aizynth_data.

Performs two transparently documented runs without modifying any original model or stock files:
  1. plain_default    : Standard USPTO expansion + USPTO filter + ZINC stock (iteration_limit=100)
  2. extended_catalog : USPTO expansion + USPTO filter + ZINC stock + 1 documented catalog entry
                        (epichlorohydrin, CAS 106-89-8, Sigma-Aldrich 45340) with iteration_limit=300

All raw outputs, statistics, settings (before/after), and versions are saved inside final-project.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
import platform
import shlex
import sys
import time
from pathlib import Path
from project_paths import PROJECT, WORKSPACE, location, require_files, require_modules

require_modules('rdkit', 'aizynthfinder')
from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, rdMolDescriptors

from aizynthfinder.aizynthfinder import AiZynthFinder
from aizynthfinder.chem import Molecule
from aizynthfinder.context.stock.queries import InMemoryInchiKeyQuery


EPICHLOROHYDRIN_INFO = {
    "name": "epichlorohydrin",
    "name_ko": "에피클로로히드린",
    "smiles": "ClCC1CO1",
    "inchi_key": "BRLQWZUYTZBJKN-UHFFFAOYSA-N",
    "cas": "106-89-8",
    "pubchem_cid": 7835,
    "catalog_source": "Sigma-Aldrich",
    "catalog_product_id": "45340",
    "note": "Original zinc_stock.hdf5 is NOT modified. Added only as a separate documented catalog entry in Experiment 2 to test whether AiZynthFinder USPTO finds epichlorohydrin-based multistep routes.",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_route_steps(node: dict, depth: int = 0) -> list[dict]:
    """Extract reaction steps from an AiZynthFinder route dictionary (retro direction)."""
    steps: list[dict] = []
    if node.get("type") == "mol":
        rxns = [c for c in node.get("children", []) if c.get("type") == "reaction"]
        if rxns:
            rxn = rxns[0]
            meta = rxn.get("metadata", {})
            reactants = [c for c in rxn.get("children", []) if c.get("type") == "mol"]
            steps.append(
                {
                    "retro_depth": depth,
                    "product_smiles": node.get("smiles"),
                    "reactants": [
                        {"smiles": r.get("smiles"), "in_stock": bool(r.get("in_stock"))}
                        for r in reactants
                    ],
                    "policy_name": meta.get("policy_name"),
                    "policy_probability": meta.get("policy_probability"),
                    "policy_probability_rank": meta.get("policy_probability_rank"),
                    "template_code": meta.get("template_code"),
                    "template_hash": meta.get("template_hash"),
                    "classification": meta.get("classification"),
                    "library_occurence": meta.get("library_occurence"),
                    "reaction_smiles_retro": rxn.get("smiles"),
                    "mapped_reaction_smiles": meta.get("mapped_reaction_smiles"),
                }
            )
            for r in reactants:
                steps.extend(extract_route_steps(r, depth + 1))
    return steps


def summarize_routes(routes_dicts: list[dict]) -> list[dict]:
    summaries = []
    for idx, r in enumerate(routes_dicts, 1):
        scores = r.get("scores", {})
        meta = r.get("metadata", {})
        steps = extract_route_steps(r)
        # Collect terminal leaf precursors
        leaves = []

        def _walk_leaves(n: dict) -> None:
            if n.get("type") == "mol":
                rxns = [c for c in n.get("children", []) if c.get("type") == "reaction"]
                if not rxns:
                    leaves.append(
                        {"smiles": n.get("smiles"), "in_stock": bool(n.get("in_stock"))}
                    )
                else:
                    for c in rxns[0].get("children", []):
                        _walk_leaves(c)

        _walk_leaves(r)
        summaries.append(
            {
                "route_rank": idx,
                "is_solved": bool(meta.get("is_solved")),
                "created_at_iteration": meta.get("created_at_iteration"),
                "state_score": scores.get("state score"),
                "number_of_reactions": scores.get("number of reactions", len(steps)),
                "number_of_precursors": scores.get("number of pre-cursors", len(leaves)),
                "number_of_precursors_in_stock": scores.get(
                    "number of pre-cursors in stock",
                    sum(1 for lv in leaves if lv["in_stock"]),
                ),
                "precursors": leaves,
                "steps_retro": steps,
            }
        )
    return summaries


def run_single_experiment(
    finder: AiZynthFinder,
    target_smiles: str,
    run_name: str,
    expansion_policies: list[str],
    filter_policies: list[str],
    stocks: list[str],
    iteration_limit: int,
    time_limit: int,
    max_transforms: int,
    return_first: bool,
    max_exported_routes: int,
) -> tuple[dict, list[dict]]:
    finder.expansion_policy.select(expansion_policies)
    finder.filter_policy.select(filter_policies)
    finder.stock.select(stocks)

    finder.config.search.iteration_limit = iteration_limit
    finder.config.search.time_limit = time_limit
    finder.config.search.max_transforms = max_transforms
    finder.config.search.return_first = return_first
    finder.config.post_processing.min_routes = max_exported_routes
    finder.config.post_processing.max_routes = max_exported_routes

    target_mol = Molecule(smiles=target_smiles)
    target_in_stock_before = target_mol in finder.stock

    finder.target_smiles = target_smiles
    t0 = time.perf_counter()
    finder.tree_search()
    finder.build_routes()
    elapsed = time.perf_counter() - t0

    stats = finder.extract_statistics()
    routes_dicts = list(
        finder.routes.dict_with_extra(include_scores=True, include_metadata=True)
    )
    route_summaries = summarize_routes(routes_dicts)

    multistep_solved = [
        r for r in route_summaries if r["is_solved"] and r["number_of_reactions"] >= 2
    ]

    summary = {
        "run_name": run_name,
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "target_smiles": target_smiles,
        "target_in_selected_stock_before_search": target_in_stock_before,
        "selected_expansion_policies": expansion_policies,
        "selected_filter_policies": filter_policies,
        "selected_stocks": stocks,
        "stock_compound_count": len(finder.stock),
        "limits": {
            "iteration_limit": iteration_limit,
            "time_limit_seconds": time_limit,
            "max_transforms": max_transforms,
            "return_first": return_first,
            "max_exported_routes": max_exported_routes,
        },
        "elapsed_seconds": round(elapsed, 4),
        "statistics": stats,
        "exported_route_count": len(routes_dicts),
        "exported_solved_route_count": sum(1 for r in route_summaries if r["is_solved"]),
        "exported_multistep_solved_count": len(multistep_solved),
        "exported_multistep_route_ranks": [r["route_rank"] for r in multistep_solved],
        "route_summaries": route_summaries,
    }
    return summary, routes_dicts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=location("aizynth_config", WORKSPACE / "aizynth_data/config.yml"),
        help="Path to existing AiZynthFinder config.yml",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=PROJECT / "results/propranolol/input.json",
        help="Path to target input.json",
    )
    parser.add_argument(
        "--outdir",
        type=Path,
        default=PROJECT / "results/propranolol",
        help="Output directory for results/propranolol",
    )
    args = parser.parse_args()

    require_files(config=args.config, input=args.input)
    config_path = args.config.resolve()
    input_path = args.input.resolve()
    outdir = args.outdir.resolve()
    raw_dir = outdir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    input_data = json.loads(input_path.read_text(encoding="utf-8"))
    target_smiles_in = input_data["smiles"]
    rdmol = Chem.MolFromSmiles(target_smiles_in)
    if rdmol is None:
        raise ValueError(f"RDKit could not parse target SMILES: {target_smiles_in}")
    canonical_smiles = Chem.MolToSmiles(rdmol, canonical=True)
    target_inchi_key = Molecule(smiles=canonical_smiles).inchi_key

    print(f"[INFO] Target: {input_data.get('name_ko')} ({input_data.get('name')})")
    print(f"[INFO] Canonical SMILES: {canonical_smiles}")
    print(f"[INFO] Formula: {rdMolDescriptors.CalcMolFormula(rdmol)}, MW: {Descriptors.MolWt(rdmol):.3f}")
    print(f"[INFO] Loading AiZynthFinder from {config_path} ...")

    finder = AiZynthFinder(configfile=str(config_path))

    # Check stock membership before searching (original ZINC untouched)
    finder.stock.select(["zinc"])
    target_in_zinc = Molecule(smiles=canonical_smiles) in finder.stock
    epi_in_zinc = Molecule(smiles=EPICHLOROHYDRIN_INFO["smiles"]) in finder.stock
    print(f"[INFO] Target in original ZINC stock: {target_in_zinc}")
    print(f"[INFO] Epichlorohydrin (ClCC1CO1) in original ZINC stock: {epi_in_zinc}")

    # ------------------------------------------------------------------
    # Experiment 1: Standard default USPTO + ZINC
    # ------------------------------------------------------------------
    print("\n[RUN 1] Starting plain_default (uspto expansion, uspto filter, zinc stock, iter=100)...")
    plain_summary, plain_routes = run_single_experiment(
        finder=finder,
        target_smiles=canonical_smiles,
        run_name="plain_default",
        expansion_policies=["uspto"],
        filter_policies=["uspto"],
        stocks=["zinc"],
        iteration_limit=100,
        time_limit=120,
        max_transforms=6,
        return_first=False,
        max_exported_routes=25,
    )
    (raw_dir / "aizynth_plain_summary.json").write_text(
        json.dumps(plain_summary, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    (raw_dir / "aizynth_plain_routes.json").write_text(
        json.dumps(plain_routes, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    ps = plain_summary["statistics"]
    print(
        f"[RUN 1 DONE] elapsed={plain_summary['elapsed_seconds']}s | "
        f"routes={ps.get('number_of_routes')} | solved={ps.get('number_of_solved_routes')} | "
        f"top_score={ps.get('top_score'):.4f} | exported={plain_summary['exported_route_count']} | "
        f"exported_2plus_solved={plain_summary['exported_multistep_solved_count']}"
    )

    # ------------------------------------------------------------------
    # Experiment 2: Extended iteration (300) + documented catalog (epichlorohydrin 1 entry)
    # Original zinc_stock.hdf5 is untouched!
    # ------------------------------------------------------------------
    catalog_txt = raw_dir / "catalog_epichlorohydrin.txt"
    catalog_txt.write_text(EPICHLOROHYDRIN_INFO["inchi_key"] + "\n", encoding="utf-8")

    catalog_meta = {
        "name": "documented_catalog_epichlorohydrin",
        "scope": "Supplier catalog identity record only; not live purchase/inventory verification. Original zinc_stock.hdf5 is unchanged.",
        "entries": [
            {
                **EPICHLOROHYDRIN_INFO,
                "not_in_original_zinc_snapshot": not epi_in_zinc,
            }
        ],
    }
    (raw_dir / "aizynth_catalog_stock.json").write_text(
        json.dumps(catalog_meta, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    finder.stock.load(InMemoryInchiKeyQuery(str(catalog_txt)), "documented_catalog")
    print("\n[RUN 2] Starting extended_catalog (uspto expansion, uspto filter, zinc + documented_catalog, iter=300)...")
    ext_summary, ext_routes = run_single_experiment(
        finder=finder,
        target_smiles=canonical_smiles,
        run_name="extended_catalog",
        expansion_policies=["uspto"],
        filter_policies=["uspto"],
        stocks=["zinc", "documented_catalog"],
        iteration_limit=300,
        time_limit=120,
        max_transforms=6,
        return_first=False,
        max_exported_routes=25,
    )
    (raw_dir / "aizynth_extended_summary.json").write_text(
        json.dumps(ext_summary, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    (raw_dir / "aizynth_extended_routes.json").write_text(
        json.dumps(ext_routes, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    es = ext_summary["statistics"]
    print(
        f"[RUN 2 DONE] elapsed={ext_summary['elapsed_seconds']}s | "
        f"routes={es.get('number_of_routes')} | solved={es.get('number_of_solved_routes')} | "
        f"top_score={es.get('top_score'):.4f} | exported={ext_summary['exported_route_count']} | "
        f"exported_2plus_solved={ext_summary['exported_multistep_solved_count']}"
    )

    # Save complete execution metadata & settings comparison
    metadata = {
        "executed_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command_argv": sys.argv,
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "working_directory": str(Path.cwd()),
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "versions": {
            "aizynthfinder": importlib.metadata.version("aizynthfinder"),
            "rdkit": rdBase.rdkitVersion,
            "onnxruntime": importlib.metadata.version("onnxruntime"),
        },
        "config_file": str(config_path),
        "config_sha256": sha256_file(config_path),
        "config_content": config_path.read_text(encoding="utf-8"),
        "target": {
            "name": input_data.get("name"),
            "name_ko": input_data.get("name_ko"),
            "canonical_smiles": canonical_smiles,
            "inchi_key": target_inchi_key,
            "molecular_formula": rdMolDescriptors.CalcMolFormula(rdmol),
            "molecular_weight": round(Descriptors.MolWt(rdmol), 3),
            "in_original_zinc_stock": target_in_zinc,
        },
        "stock_check": {
            "epichlorohydrin_smiles": EPICHLOROHYDRIN_INFO["smiles"],
            "epichlorohydrin_inchi_key": EPICHLOROHYDRIN_INFO["inchi_key"],
            "epichlorohydrin_in_original_zinc_stock": epi_in_zinc,
        },
        "settings_comparison": {
            "reason_for_run2_change": (
                "기본 ZINC 재고(zinc_stock.hdf5)에 범용 산업 출발물질인 에피클로로히드린(ClCC1CO1)이 "
                "누락되어 있는지 확인한 결과 실제로 누락되어 있었음. 기존 ZINC 파일을 수정하지 않고 "
                "문서화된 카탈로그 기록 1건(Sigma-Aldrich 45340)만 별도 보충하고 반복 횟수를 100→300회로 "
                "늘렸을 때 AiZynthFinder의 기본 USPTO 정책이 어떤 다단계 경로를 찾는지 비교하기 위해 Run 2를 수행함."
            ),
            "before_plain_default": plain_summary["limits"]
            | {
                "expansion_policies": ["uspto"],
                "filter_policies": ["uspto"],
                "stocks": ["zinc"],
            },
            "after_extended_catalog": ext_summary["limits"]
            | {
                "expansion_policies": ["uspto"],
                "filter_policies": ["uspto"],
                "stocks": ["zinc", "documented_catalog"],
            },
        },
        "outputs": {
            "plain_summary": str(raw_dir / "aizynth_plain_summary.json"),
            "plain_routes": str(raw_dir / "aizynth_plain_routes.json"),
            "extended_summary": str(raw_dir / "aizynth_extended_summary.json"),
            "extended_routes": str(raw_dir / "aizynth_extended_routes.json"),
            "catalog_stock": str(raw_dir / "aizynth_catalog_stock.json"),
        },
    }
    (raw_dir / "aizynth_execution_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\n[INFO] Metadata saved to {raw_dir / 'aizynth_execution_metadata.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
