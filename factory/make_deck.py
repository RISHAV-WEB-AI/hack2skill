"""Generate a submission-ready 11-slide PDF deck matching the Innodata AI Hackathon format."""

from __future__ import annotations

import os
from typing import List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image


W, H = 13.333, 7.5  # 16:9 widescreen inches


def _new_slide(title: str | None = None) -> Tuple[plt.Figure, plt.Axes]:
    fig = plt.figure(figsize=(W, H), dpi=150)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Official-style black top header bar
    ax.add_patch(patches.Rectangle((0, 90.5), 100, 9.5, facecolor="#05070B", edgecolor="none", zorder=1))
    ax.text(3.0, 95.2, "Innodata", color="#38BDF8", fontsize=14, fontweight="bold", va="center", zorder=2)
    ax.text(12.2, 95.2, "|", color="#64748B", fontsize=14, va="center", zorder=2)
    ax.text(13.6, 95.2, "H2S", color="#FFFFFF", fontsize=14, fontweight="bold", va="center", zorder=2)
    ax.text(97.0, 95.2, "Innodata AI Hackathon", color="#FFFFFF", fontsize=14, fontweight="bold", ha="right", va="center", zorder=2)

    # Official-style blue-to-orange gradient bottom bar
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    from matplotlib.colors import LinearSegmentedColormap

    cmap = LinearSegmentedColormap.from_list("innodata_bar", ["#1D7AFC", "#6B7280", "#E07A22"])
    ax.imshow(grad, aspect="auto", cmap=cmap, extent=(0, 100, 0, 3.2), zorder=1)

    if title:
        ax.text(4.0, 84.0, title, color="#0F172A", fontsize=18, fontweight="bold", va="center", zorder=2)
        ax.plot([4.0, 96.0], [80.5, 80.5], color="#E2E8F0", linewidth=1.2, zorder=2)
    return fig, ax


def _add_bullets(ax: plt.Axes, items: List[Tuple[str, str]], x: float = 4.5, y_start: float = 75.0, step: float = 12.5, fontsize: float = 11.5, max_w_chars: int = 92) -> None:
    import textwrap

    y = y_start
    for lead, body in items:
        ax.add_patch(patches.Circle((x, y - 0.2), radius=0.45, facecolor="#1D4ED8", zorder=3))
        if lead:
            ax.text(x + 1.5, y, lead, color="#0F172A", fontsize=fontsize + 0.5, fontweight="bold", va="center")
            y -= 3.7
        wrapped = textwrap.wrap(body, width=max_w_chars)
        for line in wrapped:
            ax.text(x + 1.5, y, line, color="#334155", fontsize=fontsize - 0.3, va="center")
            y -= 3.5
        y -= max(2.0, step - 3.7 - 3.5 * len(wrapped))


def _place_image(fig: plt.Figure, img_path: str, rect: List[float], caption: str = "") -> None:
    if not os.path.exists(img_path):
        return
    ax_im = fig.add_axes(rect)
    with Image.open(img_path) as im:
        ax_im.imshow(im)
    ax_im.axis("off")
    if caption:
        ax_im.set_title(caption, fontsize=9.5, fontweight="bold", color="#1E293B", pad=4)


def build_deck(out_pdf: str) -> None:
    os.makedirs(os.path.dirname(out_pdf) or ".", exist_ok=True)
    with PdfPages(out_pdf) as pdf:
        # SLIDE 1: Title Slide (Innodata Hero Style)
        fig = plt.figure(figsize=(W, H), dpi=150)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.axis("off")
        ax.add_patch(patches.Rectangle((0, 44), 100, 56, facecolor="#06162E", zorder=1))
        ax.add_patch(patches.FancyBboxPatch((62, 50), 34, 42, boxstyle="round,pad=0.6", facecolor="#0D284D", edgecolor="#38BDF8", linewidth=1.2, zorder=2))
        ax.text(5.0, 91.0, "Innodata  |  H2S", color="#38BDF8", fontsize=15, fontweight="bold", va="center", zorder=3)
        ax.text(5.0, 77.0, "Innodata AI Hackathon", color="#FFFFFF", fontsize=28, fontweight="bold", va="center", zorder=3)
        ax.text(5.0, 66.0, "CircuitTraceBench: Automated Visual Task Factory", color="#FB923C", fontsize=16, fontweight="bold", va="center", zorder=3)
        ax.text(5.0, 56.0, "Build the engines that benchmark the future of AI.", color="#CBD5E1", fontsize=13, va="center", zorder=3)
        _place_image(fig, "d:/hack2skill/outputs/dataset/images/ctb_026_fault_diagnosis_hard.png", [0.635, 0.515, 0.31, 0.39])
        # Bottom white metadata card
        ax.text(5.0, 33.0, "Team Name :", color="#0F172A", fontsize=15, fontweight="bold", va="center")
        ax.text(28.0, 33.0, "Hackos", color="#1D4ED8", fontsize=15, fontweight="bold", va="center")
        ax.text(5.0, 23.0, "Team Leader Name :", color="#0F172A", fontsize=15, fontweight="bold", va="center")
        ax.text(28.0, 23.0, "Rishav Yadav", color="#334155", fontsize=15, va="center")
        ax.text(5.0, 13.0, "Problem Statement :", color="#0F172A", fontsize=15, fontweight="bold", va="center")
        ax.text(28.0, 13.0, "Track 2 — Visual Problem & Model Evaluation (Safety-Critical Logic Schematics)", color="#334155", fontsize=14, va="center")
        grad = np.linspace(0, 1, 256).reshape(1, -1)
        from matplotlib.colors import LinearSegmentedColormap
        cmap = LinearSegmentedColormap.from_list("innodata_bar", ["#1D7AFC", "#6B7280", "#E07A22"])
        ax.imshow(grad, aspect="auto", cmap=cmap, extent=(0, 100, 0, 3.2), zorder=1)
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 2: Brief about the Idea
        fig, ax = _new_slide("Brief about the Idea:")
        ax.add_patch(patches.FancyBboxPatch((4.0, 44.0), 92.0, 31.0, boxstyle="round,pad=1.0", facecolor="#F8FAFC", edgecolor="#CBD5E1", linewidth=1.2))
        ax.text(6.5, 69.5, "CircuitTraceBench — Deterministic Visual Task Factory", color="#1D4ED8", fontsize=15, fontweight="bold", va="center")
        brief = (
            "We built a reusable, deterministic Python pipeline that synthetically generates IEEE/IEC digital logic\n"
            "and PLC safety-interlock schematics paired with unambiguous visual reasoning tasks and mathematically\n"
            "verified reference answers—requiring zero manual authoring and zero model-in-the-loop ground truth.\n\n"
            "Why It Matters: In industrial automation, avionics, and hardware verification, confusing a non-connecting\n"
            "wire crossover bridge with an electrical solder junction—or missing an inversion bubble—causes silent\n"
            "safety-interlock bypasses and misdiagnosed hardware faults."
        )
        ax.text(6.5, 55.5, brief, color="#1E293B", fontsize=12.5, va="center", linespacing=1.55)
        cards = [
            ("5", "Visual Reasoning\nArchetypes"),
            ("3", "Complexity Tiers\n(3–11 Logic Gates)"),
            ("90", "Validated Schematics\n(30 Base + 60 Twins)"),
            ("100%", "5-Pillar Automated\nValidation Pass"),
        ]
        for idx, (num, lbl) in enumerate(cards):
            cx = 4.0 + idx * 23.5
            ax.add_patch(patches.FancyBboxPatch((cx, 12.0), 21.5, 24.0, boxstyle="round,pad=0.8", facecolor="#EFF6FF", edgecolor="#3B82F6", linewidth=1.2))
            ax.text(cx + 10.75, 27.5, num, color="#1D4ED8", fontsize=24, fontweight="bold", ha="center", va="center")
            ax.text(cx + 10.75, 18.0, lbl, color="#1E293B", fontsize=11, fontweight="bold", ha="center", va="center")
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 3: Opportunity & USP
        fig, ax = _new_slide("Opportunity & USP of the Proposed Solution")
        _add_bullets(
            ax,
            [
                ("Zero Model-in-the-Loop Truth", "Reference answers are computed by two independent deterministic solvers (Recursive AST + Kahn Topological Sort; BFS + DFS)—eliminating LLM hallucination in labels."),
                ("Anti-Shortcut Counterfactual Twins", "For every base schematic, our factory mutates ONE visual element (input, gate type, wire tap, or path) and proves the answer deterministically flips (30/30 = 100%)."),
                ("Visual Invariance Twins", "Every task is re-rendered under a new color theme (cad_light, blueprint_dark, high_contrast_mono) and permuted input/gate rows while proving the answer stays invariant (30/30 = 100%)."),
                ("Automated Visual Quality Gate", "Every rendered PNG passes exact bounding-box overlap checks (0 collisions) and WCAG contrast >= 4.5:1 before entering the benchmark."),
                ("Real-World Frontier Failure Discovery", "Exposes where VLMs rely on spatial shortcuts: gemini-2.5-flash drops from 90% counterfactual accuracy to 30% pair consistency under row permutation."),
            ],
            y_start=73.0,
            step=12.5,
            fontsize=11.5,
            max_w_chars=96,
        )
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 4: List of features
        fig, ax = _new_slide("List of Features Offered by the Solution")
        _add_bullets(
            ax,
            [
                ("output_state", "Trace binary inputs through mixed gates (AND, OR, NAND, NOR, XOR, NOT, BUF) to OUT_0."),
                ("fault_diagnosis", "Isolate red FAULT: SA0/SA1 badges on internal wires and judge output observability (YES/NO)."),
                ("connectivity_trace", "Distinguish filled solder-dot junctions from semicircular bridge hops across crossing wires."),
                ("critical_input", "Identify the unique single-point-of-failure input pin whose toggle flips OUT_0."),
                ("signal_depth", "Count shortest directed gate depth across multi-branch skip-layer topologies."),
            ],
            x=4.5,
            y_start=73.0,
            step=12.0,
            fontsize=11.0,
            max_w_chars=48,
        )
        _place_image(fig, "d:/hack2skill/outputs/dataset/images/ctb_026_fault_diagnosis_hard.png", [0.49, 0.12, 0.48, 0.64], "Generated Hard-Tier Schematic (12 Bridge Hops, 2 Junctions, Fault Badge)")
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 5: Process flow diagram
        fig, ax = _new_slide("Process Flow Diagram & Triplet Generation")
        steps = [
            ("1. Seeded DAG", "5 Archetypes x\n3 Tiers (3–11 gates)"),
            ("2. Dual Solvers", "Recursive AST vs\nKahn Topological"),
            ("3. IEEE Renderer", "Bridge Hops, Dots\n& 3 Visual Themes"),
            ("4. Twin Engine", "Counterfactual Flip\n+ Row Invariance"),
            ("5. 5-Pillar Audit", "Collisions, WCAG,\nZero-Leakage"),
            ("6. VLM Eval", "Vision+Text vs\nBlind Text-Only"),
        ]
        for i, (st, sub) in enumerate(steps):
            bx = 3.5 + i * 16.0
            ax.add_patch(patches.FancyBboxPatch((bx, 58.0), 13.8, 17.0, boxstyle="round,pad=0.6", facecolor="#EFF6FF", edgecolor="#1D4ED8", linewidth=1.2))
            ax.text(bx + 6.9, 69.5, st, color="#1D4ED8", fontsize=10.5, fontweight="bold", ha="center", va="center")
            ax.text(bx + 6.9, 62.5, sub, color="#334155", fontsize=9.0, ha="center", va="center")
            if i < len(steps) - 1:
                ax.annotate("", xy=(bx + 15.8, 66.5), xytext=(bx + 14.0, 66.5), arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=2.0))
        _place_image(fig, "d:/hack2skill/outputs/dataset/previews/triplet_connectivity_trace.png", [0.04, 0.08, 0.92, 0.45], "Automated Triplet Verification: Base (YES) vs Counterfactual Flip (NO) vs Visual Invariance Twin (YES)")
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 6: CLI & Validation Evidence
        fig, ax = _new_slide("CLI Workflow & 5-Pillar Validation Evidence")
        ax.add_patch(patches.FancyBboxPatch((4.0, 56.0), 42.0, 20.0, boxstyle="round,pad=0.8", facecolor="#0F172A", edgecolor="#334155", linewidth=1.0))
        cli_txt = (
            "$ python -m unittest discover -s tests -v\n"
            "  Ran 2 tests in 1.89s -> OK\n\n"
            "$ python -m factory.cli run-all --count 30 --seed 2026\n"
            "  Dual-Solver=100.0% | Visual=100.0%\n"
            "  Counterfactual=100.0% | Invariance=100.0%\n\n"
            "$ python -m factory.cli evaluate --max-eval 15\n"
            "  Blind Text-Only: 5/15 (33.3%, 0% Hard)\n"
            "  Vision+Text (2.5-flash): 9/15 (60.0%)"
        )
        ax.text(5.5, 66.0, cli_txt, color="#E2E8F0", fontsize=8.8, family="monospace", va="center")
        ax.add_patch(patches.FancyBboxPatch((4.0, 12.0), 42.0, 39.0, boxstyle="round,pad=0.8", facecolor="#F8FAFC", edgecolor="#CBD5E1", linewidth=1.0))
        stats_txt = (
            "Dataset & Audit Metrics (Seed 2026):\n"
            "• 30 Base + 30 CF + 30 Invariance = 90 PNGs\n"
            "• 173 wire bridge hops & 106 solder junctions\n"
            "• 0 bounding-box collisions across all 90 images\n"
            "• Min WCAG contrast ratio >= 4.5:1\n"
            "• Live gemini-2.5-flash findings (N=15):\n"
            "   - Strong: connectivity_trace (100.0%)\n"
            "   - Weak: fault_diagnosis & signal_depth (33.3%)\n"
            "   - Invariance Pair Consistency: 30.0% (N=10)"
        )
        ax.text(5.5, 31.5, stats_txt, color="#1E293B", fontsize=10.5, va="center", linespacing=1.45)
        _place_image(fig, "d:/hack2skill/outputs/evidence/charts/validation_summary.png", [0.48, 0.14, 0.49, 0.61], "100% Pass Across All 5 Automated Validation Pillars")
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 7: Architecture & Empirical Model Results
        fig, ax = _new_slide("Architecture & Live Frontier Model Evaluation")
        ax.text(4.5, 76.5, "Modular Pipeline: schema.py -> generator.py -> solver.py -> renderer.py -> perturbations.py -> validator.py -> evaluator.py", color="#1D4ED8", fontsize=10.5, fontweight="bold", va="center")
        _place_image(fig, "d:/hack2skill/outputs/evidence/charts/benchmark_accuracy.png", [0.03, 0.10, 0.57, 0.59], "Vision+Text (60%) vs Blind Text-Only (33.3%; 0% Hard)")
        _place_image(fig, "d:/hack2skill/outputs/evidence/charts/pair_consistency.png", [0.61, 0.14, 0.37, 0.52], "Invariance Collapse Under Row Permutation")
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 8: Technologies Used
        fig, ax = _new_slide("Technologies to be used in the solution:")
        _add_bullets(
            ax,
            [
                ("Core Language & Testing", "Python 3.12 with standard-library unittest verification suite (tests/test_factory.py) and modular CLI (factory/cli.py)."),
                ("Vector Schematic Engine", "Matplotlib (PathPatch, Arc, FancyBboxPatch) for IEEE/IEC gate glyphs, orthogonal Manhattan routing, bridge hops, and solder dots."),
                ("Image & Contrast Auditing", "Pillow & NumPy for raster integrity checks, pixel-variance verification, and WCAG luminance contrast auditing."),
                ("Dual Independent Solvers", "Pure Python Recursive Memoized AST evaluator cross-checked against Kahn Topological Sort + BFS/DFS graph traversal."),
                ("Frontier VLM Evaluation APIs", "Requests + python-dotenv REST adapters supporting Google Gemini (gemini-2.5-flash), OpenRouter, and OpenAI (gpt-4o-mini)."),
            ],
            y_start=72.0,
            step=12.5,
            fontsize=11.5,
            max_w_chars=96,
        )
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 9: Estimated Implementation Cost
        fig, ax = _new_slide("Estimated Implementation Cost:")
        _add_bullets(
            ax,
            [
                ("Synthetic Task Generation Cost ($0)", "All 90 high-resolution schematics, netlists, counterfactual pairs, invariance twins, and 5-pillar audits run 100% locally on CPU in ~15 seconds using open-source Python libraries."),
                ("Zero Infrastructure Overhead", "Requires no GPUs, no Docker container builds, and no paid third-party rendering services."),
                ("Minimal VLM Evaluation Cost", "Evaluating 15 tasks across Vision+Text, Blind Text-Only, and 10 Counterfactual/Invariance pairs uses ~50 lightweight API calls (pennies or free-tier Gemini API quota)."),
                ("Infinite Non-Contaminated Scaling", "Changing --seed and --count generates fresh evaluation splits on demand at virtually zero marginal cost."),
            ],
            y_start=71.0,
            step=14.0,
            fontsize=12.0,
            max_w_chars=94,
        )
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 10: Hackathon Deliverables & Links
        fig, ax = _new_slide("Hackathon Deliverables & Verification Links:")
        _add_bullets(
            ax,
            [
                ("Public GitHub Repository", "https://github.com/RISHAV-WEB-AI/hack2skill (contains factory/, tests/, outputs/, README.md, SUBMISSION_COPY.md)."),
                ("Generated Dataset Packages", "90 validated PNG schematics + manifest.json covering 5 archetypes x 3 difficulty tiers + counterfactual & invariance twins."),
                ("Validation & Model Logs", "outputs/evidence/validation_report.md, validation_report.json, evaluation_results.json, and 3 summary charts."),
                ("Live Prototype Proof", "100.0% 5-pillar programmatic validation pass; gemini-2.5-flash live Vision+Text (60.0%) vs Blind Text-Only (33.3%) and Pair Consistency (30.0% invariance)."),
                ("Reproducibility", "Single-command reproduction: python -m factory.cli run-all --count 30 --seed 2026 --out outputs."),
            ],
            y_start=72.0,
            step=12.5,
            fontsize=11.5,
            max_w_chars=94,
        )
        pdf.savefig(fig)
        plt.close(fig)

        # SLIDE 11: Thank You Slide
        fig = plt.figure(figsize=(W, H), dpi=150)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.axis("off")
        ax.add_patch(patches.Rectangle((0, 0), 100, 100, facecolor="#06162E", zorder=1))
        ax.text(8.0, 86.0, "Innodata  |  H2S", color="#38BDF8", fontsize=16, fontweight="bold", va="center", zorder=2)
        ax.text(8.0, 68.0, "Innodata\nAI Hackathon", color="#FFFFFF", fontsize=34, fontweight="bold", va="center", zorder=2)
        ax.text(8.0, 48.0, "Build the engines that\nbenchmark the future of AI.", color="#FB923C", fontsize=15, fontweight="bold", va="center", zorder=2)
        ax.add_patch(patches.FancyBboxPatch((8.0, 22.0), 28.0, 13.0, boxstyle="round,pad=0.6,rounding_size=5.0", facecolor="none", edgecolor="#FFFFFF", linewidth=2.2, zorder=2))
        ax.text(22.0, 28.5, "Thank you", color="#FFFFFF", fontsize=24, fontweight="bold", ha="center", va="center", zorder=3)
        ax.text(8.0, 10.0, "Team Hackos (Rishav Yadav)  |  https://github.com/RISHAV-WEB-AI/hack2skill", color="#94A3B8", fontsize=12, va="center", zorder=2)
        _place_image(fig, "d:/hack2skill/outputs/dataset/previews/triplet_fault_diagnosis.png", [0.47, 0.23, 0.49, 0.52])
        pdf.savefig(fig)
        plt.close(fig)


if __name__ == "__main__":
    build_deck("d:/hack2skill/CircuitTraceBench_Idea_Submission.pdf")
