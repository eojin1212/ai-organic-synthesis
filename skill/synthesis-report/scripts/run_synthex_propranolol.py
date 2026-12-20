#!/usr/bin/env python
"""Safe, budget-bounded SynthEx runner for Propranolol inside final-project.

Does NOT modify files in the external SynthEx repository.
Supports:
  --dry-run   : Validates local config, external assets, RDKit SMILES, and bounded settings
                with ZERO LLM API calls (default safe check).
  --execute   : Runs the live SynthEx pipeline ONLY after explicit user approval,
                enforcing a strict hard cap on total LLM API calls (`--max-llm-calls`).

Supported backends (--backend):
  - aimy    : Existing class OpenAI-compatible gateway (https://factchat-cloud.mindlogic.ai/v1/gateway)
              using env AIMY_API_KEY / AIMY_GPT_API_KEY / OPENAI_API_KEY
  - gemini  : Official Google GenAI SDK using env GEMINI_API_KEY
  - upstage : Upstage OpenAI-compatible endpoint (https://api.upstage.ai/v1) for solar-pro4
              using env UPSTAGE_API_KEY (never printed or logged)
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import importlib.metadata
import json
import os
import platform
import shlex
import subprocess
import sys
import time
from pathlib import Path
from project_paths import PROJECT, WORKSPACE, location, require_files, require_modules

SYNTHEX_REPO = location("synthex_repo", WORKSPACE / "synthex")
sys.path.insert(0, str(SYNTHEX_REPO / "src"))
require_modules('rdkit', 'synthex')
from rdkit import Chem, rdBase

from synthex.agents import Analyst, Critic, Editor, RouteBuilder, StrategyGenerator
from synthex.config import (
    AgentConfig,
    CompletionBudget,
    CompletionConfig,
    LLMConfig,
    ManuscriptConfig,
    validate_external_assets,
)
from synthex.integrations.aizynthfinder import AiZynthFinderLeafCompleter
from synthex.integrations.gemini import GeminiClient
from synthex.llm import LLMRequest, LLMResponse
from synthex.pipeline import PipelineComponents, SynthexPipeline


FINAL = PROJECT
AIZYNTH_CFG = location("aizynth_config", WORKSPACE / "aizynth_data/config.yml")
ASSET_MANIFEST = location("asset_manifest", WORKSPACE / "aizynth_data/manifest.json")


class BoundedLLMClient:
    """Wrapper enforcing a strict hard cap on total HTTP LLM calls (retries included)."""

    def __init__(self, inner, max_calls: int) -> None:
        self._inner = inner
        self.max_calls = max_calls
        self.call_count = 0
        self.call_logs: list[dict] = []

    async def generate(self, request: LLMRequest) -> LLMResponse:
        if self.call_count >= self.max_calls:
            raise RuntimeError(
                f"LLM call circuit breaker tripped: reached max_llm_calls={self.max_calls} (retries included)"
            )
        self.call_count += 1
        idx = self.call_count
        t0 = time.perf_counter()
        try:
            resp = await self._inner.generate(request)
        except Exception as exc:
            self.call_logs.append(
                {
                    "call_index": idx,
                    "status": "error",
                    "error_type": type(exc).__name__,
                    "error_message": str(exc)[:400],
                    "elapsed_seconds": round(time.perf_counter() - t0, 3),
                }
            )
            raise
        usage = resp.usage
        self.call_logs.append(
            {
                "call_index": idx,
                "status": "ok",
                "model": resp.model,
                "input_tokens": usage.input_tokens if usage else None,
                "output_tokens": usage.output_tokens if usage else None,
                "total_tokens": usage.total_tokens if usage else None,
                "tool_calls_count": len(resp.tool_calls),
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
            }
        )
        print(
            f"  [LLM call {idx}/{self.max_calls}] ok | "
            f"in={usage.input_tokens if usage else '?'} out={usage.output_tokens if usage else '?'} "
            f"tot={usage.total_tokens if usage else '?'} | {round(time.perf_counter() - t0, 2)}s",
            flush=True,
        )
        return resp


def git_rev(repo_dir: Path) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return None


def build_bounded_config(model_name: str, strategy_count: int, edit_limit: int, editor_turns: int) -> ManuscriptConfig:
    return ManuscriptConfig(
        profile="manuscript",
        llm=LLMConfig(
            provider="gemini",
            model=model_name,
            use_vertex_ai=False,
            timeout_seconds=120.0,
            max_attempts=1,
            thinking_level=None,
        ),
        agents=AgentConfig(
            strategy_count=strategy_count,
            route_step_limit=8,
            route_proposal_attempts=2,
            edit_iteration_limit=edit_limit,
            editor_turn_limit=editor_turns,
            strategy_temperature=0.1,
            route_temperature=0.3,
            critic_temperature=0.1,
            editor_temperature=0.3,
            analyst_temperature=0.3,
            strategy_thinking_level=None,
            route_thinking_level=None,
            critic_thinking_level=None,
            editor_thinking_level=None,
            analyst_thinking_level=None,
        ),
        completion=CompletionConfig(
            enabled=True,
            aizynthfinder_config=AIZYNTH_CFG,
            stocks=["zinc"],
            expansion_policies=["uspto"],
            filter_policies=["uspto"],
            budget=CompletionBudget(
                max_transforms=6,
                iteration_limit=100,
                time_limit=60,
                return_first=True,
            ),
        ),
        external_asset_manifest=ASSET_MANIFEST,
    )


def create_llm_client(backend: str, model_name: str, timeout_s: float, max_attempts: int) -> tuple[GeminiClient, dict]:
    if backend == "aimy":
        key = os.environ.get("AIMY_API_KEY") or os.environ.get("AIMY_GPT_API_KEY") or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("AIMY_API_KEY / AIMY_GPT_API_KEY / OPENAI_API_KEY is not set.")
        base_url = "https://factchat-cloud.mindlogic.ai/v1/gateway"
        client = GeminiClient(
            model=model_name,
            api_key=key,
            timeout_seconds=timeout_s,
            max_attempts=max_attempts,
            use_openai_compat=True,
            openai_compat_base_url=base_url,
            openai_compat_model=model_name,
        )
        return client, {"backend": "aimy", "base_url": base_url, "model": model_name, "api_key_present": True}

    if backend == "upstage":
        key = os.environ.get("UPSTAGE_API_KEY")
        if not key:
            raise RuntimeError("UPSTAGE_API_KEY environment variable is not set.")
        base_url = "https://api.upstage.ai/v1"
        client = GeminiClient(
            model=model_name,
            api_key=key,
            timeout_seconds=timeout_s,
            max_attempts=max_attempts,
            use_openai_compat=True,
            openai_compat_base_url=base_url,
            openai_compat_model=model_name,
        )
        return client, {"backend": "upstage", "base_url": base_url, "model": model_name, "api_key_present": True}

    if backend == "gemini":
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY environment variable is not set.")
        client = GeminiClient(
            model=model_name,
            api_key=key,
            timeout_seconds=timeout_s,
            max_attempts=max_attempts,
            use_openai_compat=False,
        )
        return client, {"backend": "gemini", "base_url": "google-genai-native", "model": model_name, "api_key_present": True}

    raise ValueError(f"Unsupported backend: {backend}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--input",
        type=Path,
        default=FINAL / "results" / "propranolol" / "input.json",
    )
    ap.add_argument(
        "--outdir",
        type=Path,
        default=FINAL / "results" / "propranolol" / "raw" / "synthex_run",
    )
    ap.add_argument("--backend", choices=["aimy", "gemini", "upstage"], default="aimy")
    ap.add_argument("--model", default="gemini-3.1-pro-preview")
    ap.add_argument("--strategy-count", type=int, default=2)
    ap.add_argument("--edit-limit", type=int, default=1)
    ap.add_argument("--editor-turns", type=int, default=8)
    ap.add_argument("--max-llm-calls", type=int, default=20)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Validate config & assets locally with ZERO API calls.")
    mode.add_argument("--execute", action="store_true", help="Run live SynthEx pipeline (requires prior user approval).")
    args = ap.parse_args()

    require_files(input=args.input, aizynth_config=AIZYNTH_CFG, asset_manifest=ASSET_MANIFEST)
    inp = json.loads(args.input.read_text(encoding="utf-8"))
    smiles = inp["smiles"]
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid target SMILES: {smiles}")
    canon_smiles = Chem.MolToSmiles(mol, canonical=True)

    cfg = build_bounded_config(args.model, args.strategy_count, args.edit_limit, args.editor_turns)
    asset_digests = validate_external_assets(cfg)

    meta_base = {
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "mode": "dry_run" if args.dry_run else "live_execute",
        "command_str": " ".join(shlex.quote(a) for a in [sys.executable, *sys.argv]),
        "python_version": platform.python_version(),
        "synthex_version": importlib.metadata.version("synthex"),
        "synthex_git_commit": git_rev(SYNTHEX_REPO),
        "versions": {
            "google_genai": importlib.metadata.version("google-genai"),
            "openai": importlib.metadata.version("openai"),
            "pydantic": importlib.metadata.version("pydantic"),
            "aizynthfinder": importlib.metadata.version("aizynthfinder"),
            "rdkit": rdBase.rdkitVersion,
        },
        "target": {"name": inp.get("name"), "name_ko": inp.get("name_ko"), "canonical_smiles": canon_smiles},
        "backend_requested": args.backend,
        "model_requested": args.model,
        "max_llm_calls_hard_cap": args.max_llm_calls,
        "bounded_config": json.loads(cfg.model_dump_json()),
        "external_assets_validated_count": len(asset_digests),
    }

    if args.dry_run:
        args.outdir.parent.mkdir(parents=True, exist_ok=True)
        dry_path = args.outdir.parent / "synthex_preflight_check.json"
        dry_path.write_text(json.dumps(meta_base, indent=2, ensure_ascii=False), encoding="utf-8")
        print("[DRY-RUN PASS] Local SynthEx config, RDKit SMILES, and external AiZynthFinder assets validated.")
        print(f"  Target: {canon_smiles}")
        print(f"  Assets validated: {len(asset_digests)}")
        print(f"  Hard cap: max_llm_calls={args.max_llm_calls}, strategy_count={args.strategy_count}, edit_limit={args.edit_limit}")
        print(f"  ZERO external API calls were made. Saved preflight JSON: {dry_path}")
        return 0

    # Live execution path (only when --execute is explicitly invoked after approval)
    args.outdir.mkdir(parents=True, exist_ok=True)
    raw_llm, backend_info = create_llm_client(
        args.backend, args.model, cfg.llm.timeout_seconds, cfg.llm.max_attempts
    )
    bounded_llm = BoundedLLMClient(raw_llm, max_calls=args.max_llm_calls)
    leaf_completer = AiZynthFinderLeafCompleter(
        cfg.completion.aizynthfinder_config,
        budget=cfg.completion.budget,
        stocks=cfg.completion.stocks,
        expansion_policies=cfg.completion.expansion_policies,
        filter_policies=cfg.completion.filter_policies,
    )
    pipeline = SynthexPipeline(
        cfg,
        PipelineComponents(
            llm=bounded_llm,
            strategy_generator=StrategyGenerator(temperature=cfg.agents.strategy_temperature),
            route_builder=RouteBuilder(temperature=cfg.agents.route_temperature),
            critic=Critic(temperature=cfg.agents.critic_temperature),
            editor=Editor(temperature=cfg.agents.editor_temperature),
            analyst=Analyst(temperature=cfg.agents.analyst_temperature),
            leaf_completer=leaf_completer,
        ),
    )

    t0 = time.perf_counter()
    error_info = None
    manifest_dict = None
    try:
        manifest = asyncio.run(
            pipeline.run(
                canon_smiles,
                args.outdir,
                target_id=inp.get("name", "propranolol"),
            )
        )
        manifest_dict = json.loads(manifest.model_dump_json())
    except Exception as exc:
        error_info = {
            "exception_type": type(exc).__name__,
            "message": str(exc),
        }
    elapsed = round(time.perf_counter() - t0, 4)

    exec_meta = {
        **meta_base,
        "backend_info": backend_info,
        "elapsed_seconds": elapsed,
        "actual_llm_calls_attempted": bounded_llm.call_count,
        "llm_call_logs": bounded_llm.call_logs,
        "success": error_info is None,
        "error": error_info,
        "manifest_status": manifest_dict.get("status") if manifest_dict else "failed",
        "output_dir": str(args.outdir),
    }
    meta_out = args.outdir.parent / "synthex_execution_metadata.json"
    meta_out.write_text(json.dumps(exec_meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"success": exec_meta["success"], "elapsed_seconds": elapsed, "llm_calls": bounded_llm.call_count, "error": error_info}, indent=2, ensure_ascii=False))
    return 0 if error_info is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
