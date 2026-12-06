"""Publication-quality validation & evaluation charts and visual triplet previews."""

from __future__ import annotations

import os
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from .schema import VisualTask


def render_validation_chart(validation_report: Dict[str, Any], out_path: str) -> None:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    metrics = [
        ("Dual-Solver\nAgreement", validation_report["dual_solver_agreement_rate"] * 100),
        ("Collision-Free &\nWCAG Contrast", validation_report["visual_legibility_pass_rate"] * 100),
        ("Counterfactual\nFlip Rate", validation_report["counterfactual_flip_rate"] * 100),
        ("Visual Invariance\nPreservation", validation_report["invariance_preservation_rate"] * 100),
        ("Zero Text\nLeakage", validation_report["zero_leakage_rate"] * 100),
    ]
    labels = [m[0] for m in metrics]
    vals = [m[1] for m in metrics]

    fig, ax = plt.subplots(figsize=(9.5, 4.6), dpi=180)
    colors = ["#1D4ED8", "#059669", "#7C3AED", "#0284C7", "#0F766E"]
    bars = ax.bar(labels, vals, color=colors, width=0.55, edgecolor="#0F172A", linewidth=0.8)
    ax.set_ylim(0, 114)
    ax.set_ylabel("Pass Rate (%)", fontweight="bold")
    ax.set_title(
        f"CircuitTraceBench 5-Pillar Automated Validation (N = {validation_report['total_tasks']} Tasks)",
        fontweight="bold",
        pad=12,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)

    for bar, v in zip(bars, vals):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            v + 2.0,
            f"{v:.1f}%",
            ha="center",
            va="bottom",
            fontweight="bold",
            fontsize=10,
        )

    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def render_consistency_chart(consistency_reports: List[Dict[str, Any]], out_path: str) -> None:
    if not consistency_reports:
        return
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cr = consistency_reports[0]
    labels = [
        "Counterfactual\nVariant Acc",
        "Counterfactual\nPair Consistency",
        "Visual Invariance\nVariant Acc",
        "Visual Invariance\nPair Consistency",
    ]
    vals = [
        cr["counterfactual_accuracy"] * 100,
        cr["counterfactual_pair_consistency"] * 100,
        cr["invariance_accuracy"] * 100,
        cr["invariance_pair_consistency"] * 100,
    ]
    colors = ["#7C3AED", "#5B21B6", "#0284C7", "#0369A1"]
    fig, ax = plt.subplots(figsize=(8.6, 4.4), dpi=180)
    bars = ax.bar(labels, vals, color=colors, width=0.52, edgecolor="#0F172A", linewidth=0.8)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Score (%)", fontweight="bold")
    ax.set_title(
        f"{cr['model']}: Counterfactual & Invariance Consistency (N = {cr['sample_size']} Pairs)",
        fontweight="bold",
        pad=12,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    for bar, v in zip(bars, vals):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            v + 2.0,
            f"{v:.1f}%",
            ha="center",
            va="bottom",
            fontweight="bold",
            fontsize=10,
        )
    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def render_evaluation_chart(eval_reports: List[Dict[str, Any]], out_path: str) -> None:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    archetypes = ["output_state", "fault_diagnosis", "connectivity_trace", "critical_input", "signal_depth"]
    arch_labels = ["Output\nState", "Fault\nDiagnosis", "Bridge vs\nJunction", "Critical\nInput", "Shortest\nDepth"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=180)
    x = np.arange(len(archetypes))
    n_models = len(eval_reports)
    width = 0.72 / max(1, n_models)
    palette = ["#64748B", "#94A3B8", "#2563EB", "#059669", "#7C3AED"]

    for i, rep in enumerate(eval_reports):
        accs = [rep["by_archetype"].get(a, {}).get("accuracy", 0.0) * 100 for a in archetypes]
        offset = (i - (n_models - 1) / 2.0) * width
        ax1.bar(x + offset, accs, width=width, label=rep["model"], color=palette[i % len(palette)], edgecolor="#0F172A", linewidth=0.6)

    ax1.set_xticks(x)
    ax1.set_xticklabels(arch_labels)
    ax1.set_ylim(0, 110)
    ax1.set_ylabel("Accuracy (%)", fontweight="bold")
    ax1.set_title("Accuracy by Visual Reasoning Archetype", fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.set_axisbelow(True)
    ax1.legend(fontsize=8, loc="upper right")

    diffs = ["easy", "medium", "hard"]
    xd = np.arange(len(diffs))
    for i, rep in enumerate(eval_reports):
        accs = [rep["by_difficulty"].get(d, {}).get("accuracy", 0.0) * 100 for d in diffs]
        offset = (i - (n_models - 1) / 2.0) * width
        ax2.bar(xd + offset, accs, width=width, label=rep["model"], color=palette[i % len(palette)], edgecolor="#0F172A", linewidth=0.6)

    ax2.set_xticks(xd)
    ax2.set_xticklabels(["Easy\n(3-4 gates)", "Medium\n(5-7 gates)", "Hard\n(8-11 gates)"])
    ax2.set_ylim(0, 110)
    ax2.set_ylabel("Accuracy (%)", fontweight="bold")
    ax2.set_title("Accuracy by Schematic Complexity Tier", fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.set_axisbelow(True)

    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def render_consistency_chart(consistency_reports: List[Dict[str, Any]], out_path: str) -> None:
    if not consistency_reports:
        return
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cr = consistency_reports[0]
    labels = [
        "Counterfactual\nVariant Acc",
        "Counterfactual\nPair Consistency",
        "Visual Invariance\nVariant Acc",
        "Visual Invariance\nPair Consistency",
    ]
    vals = [
        cr["counterfactual_accuracy"] * 100,
        cr["counterfactual_pair_consistency"] * 100,
        cr["invariance_accuracy"] * 100,
        cr["invariance_pair_consistency"] * 100,
    ]
    colors = ["#7C3AED", "#5B21B6", "#0284C7", "#0369A1"]
    fig, ax = plt.subplots(figsize=(8.6, 4.4), dpi=180)
    bars = ax.bar(labels, vals, color=colors, width=0.52, edgecolor="#0F172A", linewidth=0.8)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Score (%)", fontweight="bold")
    ax.set_title(
        f"{cr['model']}: Counterfactual & Invariance Consistency (N = {cr['sample_size']} Pairs)",
        fontweight="bold",
        pad=12,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    for bar, v in zip(bars, vals):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            v + 2.0,
            f"{v:.1f}%",
            ha="center",
            va="bottom",
            fontweight="bold",
            fontsize=10,
        )
    plt.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def render_triplet_preview(task: VisualTask, out_path: str) -> None:
    """Create a side-by-side preview of Base vs Counterfactual vs Invariance images."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cf = task.counterfactual_pair or {}
    inv = task.invariance_pair or {}
    paths = [
        ("Base Schematic", task.image_path, f"Ans: {task.answer}"),
        ("Counterfactual Flip", cf.get("image_path"), f"Ans: {cf.get('counterfactual_answer', 'N/A')} ({cf.get('mutation', '')[:42]})"),
        ("Visual Invariance Twin", inv.get("image_path"), f"Ans: {inv.get('invariance_answer', 'N/A')} (Theme+Row Perm)"),
    ]
    valid = [(title, p, sub) for title, p, sub in paths if p and os.path.exists(p)]
    if not valid:
        return

    fig, axes = plt.subplots(1, len(valid), figsize=(6.0 * len(valid), 4.8), dpi=160)
    if len(valid) == 1:
        axes = [axes]
    for ax, (title, p, sub) in zip(axes, valid):
        with Image.open(p) as im:
            ax.imshow(im)
        ax.set_title(f"{title}\n{sub}", fontsize=9.5, fontweight="bold")
        ax.axis("off")

    plt.suptitle(f"Task {task.task_id} — Triplet Verification", fontsize=11.5, fontweight="bold")
    plt.tight_layout()
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
