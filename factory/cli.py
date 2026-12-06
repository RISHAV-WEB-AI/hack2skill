"""Unified CLI for CircuitTraceBench Visual Task Factory."""

from __future__ import annotations

import argparse
import json
import os
from typing import Any, Dict, List

from dotenv import load_dotenv

from .charts import render_consistency_chart, render_evaluation_chart, render_triplet_preview, render_validation_chart
from .evaluator import (
    detect_available_provider,
    evaluate_baseline_majority,
    evaluate_baseline_random,
    evaluate_pair_consistency,
    evaluate_vlm_provider,
)
from .generator import generate_dataset
from .perturbations import build_counterfactual_variant, build_invariance_variant
from .schema import Netlist, RenderMetadata, RenderStyle, VisualTask
from .validator import validate_dataset


def _serialize_tasks(tasks: List[VisualTask], manifest_path: str) -> None:
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    payload = {
        "benchmark": "CircuitTraceBench",
        "version": "0.1.0",
        "total_tasks": len(tasks),
        "tasks": [t.to_dict() for t in tasks],
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def _load_tasks(manifest_path: str) -> List[VisualTask]:
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    tasks: List[VisualTask] = []
    for item in data["tasks"]:
        nl = Netlist.from_dict(item["netlist"])
        rs = RenderStyle(**item["render_style"])
        rm_raw = item.get("render_meta")
        rm = None
        if rm_raw:
            from .schema import BoundingBox

            rm = RenderMetadata(
                image_path=rm_raw["image_path"],
                width_px=rm_raw["width_px"],
                height_px=rm_raw["height_px"],
                crossing_count=rm_raw["crossing_count"],
                bridge_hop_count=rm_raw["bridge_hop_count"],
                solder_junction_count=rm_raw["solder_junction_count"],
                boxes=[BoundingBox(**b) for b in rm_raw["boxes"]],
                min_contrast_ratio=rm_raw["min_contrast_ratio"],
            )
        tasks.append(
            VisualTask(
                task_id=item["task_id"],
                archetype=item["archetype"],
                difficulty=item["difficulty"],
                seed=item["seed"],
                question=item["question"],
                answer=item["answer"],
                answer_type=item["answer_type"],
                choices=item["choices"],
                netlist=nl,
                render_style=rs,
                image_path=item["image_path"],
                render_meta=rm,
                solver_trace=item.get("solver_trace", {}),
                counterfactual_pair=item.get("counterfactual_pair"),
                invariance_pair=item.get("invariance_pair"),
            )
        )
    return tasks


def _write_validation_markdown(
    report: Dict[str, Any],
    eval_reports: List[Dict[str, Any]],
    md_path: str,
    consistency_reports: List[Dict[str, Any]] | None = None,
) -> None:
    os.makedirs(os.path.dirname(md_path), exist_ok=True)
    lines = [
        "# CircuitTraceBench Validation & Evaluation Report",
        "",
        "## 1. 5-Pillar Programmatic Validation Summary",
        "",
        f"- **Total Base Tasks:** {report['total_tasks']}",
        f"- **Dual-Solver Agreement Rate (Recursive AST vs. Kahn Topological / BFS vs. DFS):** {report['dual_solver_agreement_rate'] * 100:.1f}%",
        f"- **Visual Legibility & Collision-Free Audit:** {report['visual_legibility_pass_rate'] * 100:.1f}%",
        f"- **Counterfactual Sensitivity Flip Rate:** {report['counterfactual_flip_rate'] * 100:.1f}% ({report['counterfactual_verified_count']} verified pairs)",
        f"- **Visual Invariance Preservation Rate:** {report['invariance_preservation_rate'] * 100:.1f}% ({report['invariance_verified_count']} verified pairs)",
        f"- **Zero Text-Leakage Audit:** {report['zero_leakage_rate'] * 100:.1f}%",
        f"- **Total Wire Bridge Hops Rendered:** {report['total_bridge_hops_rendered']}",
        f"- **Total Solder Junctions Rendered:** {report['total_solder_junctions_rendered']}",
        "",
        "## 2. Model & Baseline Evaluation Results",
        "",
        "| Model / Baseline | Mode | Correct / Total | Overall Accuracy | Easy | Medium | Hard |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for er in eval_reports:
        easy = er["by_difficulty"].get("easy", {}).get("accuracy", 0.0) * 100
        med = er["by_difficulty"].get("medium", {}).get("accuracy", 0.0) * 100
        hard = er["by_difficulty"].get("hard", {}).get("accuracy", 0.0) * 100
        lines.append(
            f"| {er['model']} | {er['mode']} | {er['correct']} / {er['total']} | {er['accuracy']*100:.1f}% | {easy:.1f}% | {med:.1f}% | {hard:.1f}% |"
        )
    if consistency_reports:
        lines.extend(
            [
                "",
                "## 3. Counterfactual & Visual Invariance Pair Consistency (Live VLM)",
                "",
                "| Model | Sample Size | Counterfactual Acc | Both-Right CF Consistency | Invariance Acc | Both-Right Invariance Consistency |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for cr in consistency_reports:
            lines.append(
                f"| {cr['model']} | {cr['sample_size']} | {cr['counterfactual_accuracy']*100:.1f}% | "
                f"{cr['counterfactual_pair_consistency']*100:.1f}% | {cr['invariance_accuracy']*100:.1f}% | "
                f"{cr['invariance_pair_consistency']*100:.1f}% |"
            )
    lines.append("")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def cmd_generate(args: argparse.Namespace) -> List[VisualTask]:
    dataset_dir = os.path.join(args.out, "dataset")
    images_dir = os.path.join(dataset_dir, "images")
    previews_dir = os.path.join(dataset_dir, "previews")
    os.makedirs(images_dir, exist_ok=True)
    os.makedirs(previews_dir, exist_ok=True)

    print(f"[1/3] Generating {args.count} base visual tasks (seed={args.seed})...")
    tasks = generate_dataset(count=args.count, base_seed=args.seed, output_dir=dataset_dir)

    print("[2/3] Synthesizing counterfactual & invariance pairs...")
    seen_arch = set()
    for t in tasks:
        t.counterfactual_pair = build_counterfactual_variant(t, images_dir=images_dir)
        t.invariance_pair = build_invariance_variant(t, images_dir=images_dir)
        if t.archetype not in seen_arch:
            seen_arch.add(t.archetype)
            render_triplet_preview(t, os.path.join(previews_dir, f"triplet_{t.archetype}.png"))

    manifest_path = os.path.join(dataset_dir, "manifest.json")
    _serialize_tasks(tasks, manifest_path)
    print(f"[3/3] Wrote manifest to {manifest_path} ({len(tasks)} base tasks + triplets).")
    return tasks


def cmd_validate(args: argparse.Namespace, tasks: List[VisualTask] | None = None) -> Dict[str, Any]:
    manifest_path = os.path.join(args.out, "dataset", "manifest.json")
    if tasks is None:
        tasks = _load_tasks(manifest_path)

    print(f"[validate] Running 5-pillar programmatic validation on {len(tasks)} tasks...")
    report = validate_dataset(tasks)
    ev_dir = os.path.join(args.out, "evidence")
    os.makedirs(ev_dir, exist_ok=True)
    rep_path = os.path.join(ev_dir, "validation_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    render_validation_chart(report, os.path.join(ev_dir, "charts", "validation_summary.png"))
    print(
        f"[validate] Dual-Solver={report['dual_solver_agreement_rate']*100:.1f}% | "
        f"Visual={report['visual_legibility_pass_rate']*100:.1f}% | "
        f"Counterfactual={report['counterfactual_flip_rate']*100:.1f}% | "
        f"Invariance={report['invariance_preservation_rate']*100:.1f}%"
    )
    return report


def cmd_evaluate(
    args: argparse.Namespace,
    tasks: List[VisualTask] | None = None,
    val_report: Dict[str, Any] | None = None,
) -> List[Dict[str, Any]]:
    manifest_path = os.path.join(args.out, "dataset", "manifest.json")
    if tasks is None:
        tasks = _load_tasks(manifest_path)

    ev_dir = os.path.join(args.out, "evidence")
    os.makedirs(ev_dir, exist_ok=True)

    eval_subset = tasks[: args.max_eval] if args.max_eval else tasks
    eval_reports: List[Dict[str, Any]] = [
        evaluate_baseline_random(eval_subset, seed=args.seed),
        evaluate_baseline_majority(eval_subset),
    ]

    prov_info = None
    if args.provider and args.model:
        key_env = {
            "gemini": "GEMINI_API_KEY",
            "openrouter": "OPENROUTER_API_KEY",
            "openai": "OPENAI_API_KEY",
        }[args.provider]
        api_key = os.environ.get(key_env, "")
        if api_key:
            prov_info = (args.provider, args.model, api_key)
    else:
        prov_info = detect_available_provider()

    eval_path = os.path.join(ev_dir, "evaluation_results.json")
    consistency_reports: List[Dict[str, Any]] = []
    if prov_info is not None:
        provider, default_model, api_key = prov_info
        if args.model:
            models_to_run = [m.strip() for m in args.model.split(",") if m.strip()]
        elif provider == "gemini":
            models_to_run = ["gemini-2.5-flash"]
        else:
            models_to_run = [default_model]

        print(f"[evaluate] Running blind text-only ablation: {provider}/{models_to_run[0]} (No Image)...", flush=True)
        eval_reports.append(
            evaluate_vlm_provider(
                eval_subset, provider=provider, model=models_to_run[0], api_key=api_key, blind_text_only=True
            )
        )
        with open(eval_path, "w", encoding="utf-8") as f:
            json.dump({"results": eval_reports, "pair_consistency": consistency_reports}, f, indent=2)

        for mod in models_to_run:
            print(f"[evaluate] Running live VLM evaluation: {provider}/{mod} (Vision+Text)...", flush=True)
            vlm_rep = evaluate_vlm_provider(
                eval_subset, provider=provider, model=mod, api_key=api_key, blind_text_only=False
            )
            eval_reports.append(vlm_rep)
            with open(eval_path, "w", encoding="utf-8") as f:
                json.dump({"results": eval_reports, "pair_consistency": consistency_reports}, f, indent=2)
            if mod == models_to_run[0] and provider == "gemini" and not args.skip_pairs:
                print(f"[evaluate] Running counterfactual & invariance consistency check on {mod} (N=10 pairs)...", flush=True)
                consistency_reports.append(
                    evaluate_pair_consistency(eval_subset, vlm_rep, provider=provider, model=mod, api_key=api_key, sample_size=10)
                )
                with open(eval_path, "w", encoding="utf-8") as f:
                    json.dump({"results": eval_reports, "pair_consistency": consistency_reports}, f, indent=2)
    else:
        print("[evaluate] No VLM API key found in .env/env; recorded deterministic offline baselines.", flush=True)

    with open(eval_path, "w", encoding="utf-8") as f:
        json.dump({"results": eval_reports, "pair_consistency": consistency_reports}, f, indent=2)

    render_evaluation_chart(eval_reports, os.path.join(ev_dir, "charts", "benchmark_accuracy.png"))
    if consistency_reports:
        render_consistency_chart(consistency_reports, os.path.join(ev_dir, "charts", "pair_consistency.png"))
    if val_report is None:
        rep_path = os.path.join(ev_dir, "validation_report.json")
        if os.path.exists(rep_path):
            with open(rep_path, "r", encoding="utf-8") as f:
                val_report = json.load(f)
    if val_report is not None:
        _write_validation_markdown(
            val_report, eval_reports, os.path.join(ev_dir, "validation_report.md"), consistency_reports=consistency_reports
        )

    for er in eval_reports:
        print(f"  -> {er['model']}: {er['correct']}/{er['total']} ({er['accuracy']*100:.1f}%)")
    return eval_reports


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CircuitTraceBench Visual Task Factory CLI")
    sub = p.add_subparsers(dest="command", required=True)

    for name in ("generate", "run-all"):
        sp = sub.add_parser(name)
        sp.add_argument("--count", type=int, default=30, help="Number of base visual tasks to generate")
        sp.add_argument("--seed", type=int, default=2026, help="Base deterministic PRNG seed")
        sp.add_argument("--out", type=str, default="outputs", help="Output directory")
        sp.add_argument("--provider", type=str, choices=["gemini", "openrouter", "openai"], default=None)
        sp.add_argument("--model", type=str, default=None)
        sp.add_argument("--max-eval", type=int, default=None)
        sp.add_argument("--skip-pairs", action="store_true")

    vp = sub.add_parser("validate")
    vp.add_argument("--out", type=str, default="outputs")

    ep = sub.add_parser("evaluate")
    ep.add_argument("--out", type=str, default="outputs")
    ep.add_argument("--seed", type=int, default=2026)
    ep.add_argument("--provider", type=str, choices=["gemini", "openrouter", "openai"], default=None)
    ep.add_argument("--model", type=str, default=None)
    ep.add_argument("--max-eval", type=int, default=None)
    ep.add_argument("--skip-pairs", action="store_true")

    return p


def main() -> None:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "generate":
        cmd_generate(args)
    elif args.command == "validate":
        cmd_validate(args)
    elif args.command == "evaluate":
        cmd_evaluate(args)
    elif args.command == "run-all":
        tasks = cmd_generate(args)
        val_rep = cmd_validate(args, tasks=tasks)
        cmd_evaluate(args, tasks=tasks, val_report=val_rep)


if __name__ == "__main__":
    main()
