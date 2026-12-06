"""Generate a crisp 1280x720 HD walkthrough MP4 demo video of CircuitTraceBench."""

from __future__ import annotations

import os
import subprocess
import tempfile
from typing import List, Tuple

import imageio_ffmpeg
import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from PIL import Image


def _render_frame(
    out_png: str,
    header: str,
    caption: str,
    body_fn,
) -> None:
    fig = plt.figure(figsize=(12.8, 7.2), dpi=100)  # Exact 1280x720
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fig.patch.set_facecolor("#0B1220")
    ax.set_facecolor("#0B1220")

    # Top bar
    ax.add_patch(patches.Rectangle((0, 90), 100, 10, facecolor="#050811", zorder=1))
    ax.text(3.0, 95.0, "CircuitTraceBench  |  Track 2 Demo", color="#38BDF8", fontsize=13, fontweight="bold", va="center", zorder=2)
    ax.text(97.0, 95.0, header, color="#F8FAFC", fontsize=13, fontweight="bold", ha="right", va="center", zorder=2)

    # Bottom caption banner (acts as silent narration)
    ax.add_patch(patches.Rectangle((0, 0), 100, 11.5, facecolor="#0F172A", zorder=3))
    ax.plot([0, 100], [11.5, 11.5], color="#38BDF8", linewidth=1.8, zorder=4)
    ax.text(50.0, 5.75, caption, color="#F8FAFC", fontsize=12.5, fontweight="bold", ha="center", va="center", zorder=4)

    body_fn(fig, ax)
    fig.savefig(out_png, dpi=100, facecolor="#0B1220")
    plt.close(fig)


def _embed(fig: plt.Figure, img_path: str, rect: List[float]) -> None:
    if not os.path.exists(img_path):
        return
    ax_im = fig.add_axes(rect)
    with Image.open(img_path) as im:
        ax_im.imshow(im)
    ax_im.axis("off")


def _terminal_scene(ax: plt.Axes, lines: List[Tuple[str, str]], title: str = "PowerShell — D:\\hack2skill") -> None:
    ax.add_patch(patches.FancyBboxPatch((4.5, 15.0), 91.0, 71.0, boxstyle="round,pad=0.6", facecolor="#020617", edgecolor="#334155", linewidth=1.6, zorder=2))
    ax.add_patch(patches.Rectangle((4.5, 81.0), 91.0, 5.0, facecolor="#1E293B", zorder=3))
    ax.text(7.0, 83.5, title, color="#CBD5E1", fontsize=10.5, fontweight="bold", va="center", zorder=4)
    y = 76.5
    for txt, col in lines:
        ax.text(6.5, y, txt, color=col, fontsize=10.2, family="monospace", va="center", zorder=4)
        y -= 4.2


def build_demo_video(out_mp4: str = "d:/hack2skill/CircuitTraceBench_Demo.mp4") -> None:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    scenes: List[Tuple[str, float]] = []

    with tempfile.TemporaryDirectory() as tmp:
        def add_scene(name: str, dur: float, header: str, caption: str, fn) -> None:
            p = os.path.join(tmp, f"{len(scenes):02d}_{name}.png")
            _render_frame(p, header, caption, fn)
            scenes.append((p, dur))

        # 1. Title Card
        def s_intro(fig, ax):
            ax.text(50, 66, "CircuitTraceBench", color="#FFFFFF", fontsize=34, fontweight="bold", ha="center", va="center")
            ax.text(50, 55, "Automated Visual Task Factory for Safety-Critical Logic Schematics", color="#FB923C", fontsize=16, fontweight="bold", ha="center", va="center")
            ax.text(50, 42, "Team Hackos (Rishav Yadav)  |  Innodata AI Hackathon — Track 2", color="#CBD5E1", fontsize=14, ha="center", va="center")
            ax.text(50, 31, "90 Validated Schematics  •  Dual Independent Solvers  •  100% 5-Pillar Audit  •  Live Gemini 2.5 Flash Eval", color="#38BDF8", fontsize=12, fontweight="bold", ha="center", va="center")

        add_scene("intro", 6.0, "Overview", "Welcome to CircuitTraceBench — a deterministic Visual Task Factory built for Track 2.", s_intro)

        # 2. Problem & Real-World Motivation
        def s_problem(fig, ax):
            ax.add_patch(patches.FancyBboxPatch((5, 20), 42, 62, boxstyle="round,pad=0.8", facecolor="#111C33", edgecolor="#38BDF8", linewidth=1.4))
            ax.text(7, 76, "Why Engineering Schematics Matter", color="#38BDF8", fontsize=15, fontweight="bold", va="center")
            pts = (
                "• Used in PLC interlocks, avionics & RTL verification\n\n"
                "• One misread wire crossover bridge vs. solder dot\n"
                "  causes silent safety-interlock bypasses\n\n"
                "• Frontier VLMs rely on spatial heuristics & fail\n"
                "  under layout permutations or multi-hop tracing\n\n"
                "• Zero LLM involvement in ground truth: answers come\n"
                "  from dual independent boolean/graph solvers"
            )
            ax.text(7, 47, pts, color="#E2E8F0", fontsize=11.5, va="center", linespacing=1.45)
            _embed(fig, "d:/hack2skill/outputs/dataset/images/ctb_026_fault_diagnosis_hard.png", [0.50, 0.19, 0.46, 0.63])

        add_scene("problem", 9.0, "Problem & Domain", "Schematics require true topological vision—bridge hops vs. solder dots cannot be guessed from text.", s_problem)

        # 3. Repo Structure & Pipeline
        def s_arch(fig, ax):
            blocks = [
                ("generator.py", "5 Archetypes\n3 Difficulty Tiers"),
                ("solver.py", "Recursive AST vs\nKahn Topological"),
                ("renderer.py", "IEEE Gates, Hops\n& 3 Themes"),
                ("perturbations.py", "Counterfactual &\nInvariance Twins"),
                ("validator.py", "Collisions, WCAG\n& Zero-Leakage"),
                ("evaluator.py", "Baselines + Live\nGemini VLM"),
            ]
            for i, (t, sub) in enumerate(blocks):
                bx = 3.5 + i * 16.0
                ax.add_patch(patches.FancyBboxPatch((bx, 54), 14.0, 22, boxstyle="round,pad=0.6", facecolor="#172554", edgecolor="#60A5FA", linewidth=1.4))
                ax.text(bx + 7.0, 69, t, color="#93C5FD", fontsize=10.5, fontweight="bold", ha="center", va="center")
                ax.text(bx + 7.0, 60, sub, color="#F1F5F9", fontsize=9.5, ha="center", va="center")
                if i < 5:
                    ax.annotate("", xy=(bx + 15.8, 65), xytext=(bx + 14.2, 65), arrowprops=dict(arrowstyle="->", color="#38BDF8", lw=2.0))
            ax.add_patch(patches.FancyBboxPatch((4, 18), 92, 28, boxstyle="round,pad=0.8", facecolor="#0F172A", edgecolor="#334155", linewidth=1.2))
            arch_txt = (
                "5 Distinct Task Archetypes:\n"
                "  1. output_state (Binary gate propagation)      2. fault_diagnosis (Stuck-at SA0/SA1 fault impact)\n"
                "  3. connectivity_trace (Bridge vs. junction)   4. critical_input (Unique single-point-of-failure pin)\n"
                "  5. signal_depth (Shortest active gate depth across skip-layer branches)"
            )
            ax.text(6.5, 32, arch_txt, color="#E2E8F0", fontsize=11.5, va="center", linespacing=1.55)

        add_scene("arch", 9.0, "Factory Architecture", "Modular Python CLI spanning seeded DAG synthesis, dual solvers, vector rendering, and 5-pillar audits.", s_arch)

        # 4. Terminal Step 1: Unit Tests (animated typing + result)
        add_scene(
            "term_test_1",
            2.5,
            "Step 1: Automated Unit Tests",
            "Running the automated unittest suite to verify determinism, solver equivalence, and zero collisions.",
            lambda f, a: _terminal_scene(a, [("PS D:\\hack2skill> python -m unittest discover -s tests -v", "#38BDF8"), ("_", "#94A3B8")]),
        )
        add_scene(
            "term_test_2",
            6.5,
            "Step 1: Automated Unit Tests",
            "Both end-to-end test suites pass in 1.89s across all 5 archetypes.",
            lambda f, a: _terminal_scene(
                a,
                [
                    ("PS D:\\hack2skill> python -m unittest discover -s tests -v", "#38BDF8"),
                    ("test_all_archetypes_generate_and_validate ... ok", "#4ADE80"),
                    ("test_determinism_same_seed_same_answer ... ok", "#4ADE80"),
                    ("", "#FFFFFF"),
                    ("----------------------------------------------------------------------", "#94A3B8"),
                    ("Ran 2 tests in 1.891s", "#E2E8F0"),
                    ("OK", "#4ADE80"),
                ],
            ),
        )

        # 5. Terminal Step 2: Full Generation + Validation
        add_scene(
            "term_gen_1",
            2.5,
            "Step 2: Generate & Validate 90 Schematics",
            "Executing run-all to generate 30 base tasks + 30 counterfactual + 30 invariance twins.",
            lambda f, a: _terminal_scene(a, [("PS D:\\hack2skill> python -m factory.cli run-all --count 30 --seed 2026 --out outputs", "#38BDF8"), ("Generating...", "#94A3B8")]),
        )
        add_scene(
            "term_gen_2",
            8.5,
            "Step 2: Generate & Validate 90 Schematics",
            "100.0% pass across Dual-Solver, Visual Audit, Counterfactual Flip, and Invariance Preservation.",
            lambda f, a: _terminal_scene(
                a,
                [
                    ("PS D:\\hack2skill> python -m factory.cli run-all --count 30 --seed 2026 --out outputs", "#38BDF8"),
                    ("[1/3] Generating 30 base visual tasks (seed=2026)...", "#E2E8F0"),
                    ("[2/3] Synthesizing counterfactual & invariance pairs...", "#E2E8F0"),
                    ("[3/3] Wrote manifest to outputs\\dataset\\manifest.json (30 base tasks + triplets).", "#E2E8F0"),
                    ("[validate] Running 5-pillar programmatic validation on 30 tasks...", "#E2E8F0"),
                    ("[validate] Dual-Solver=100.0% | Visual=100.0% | Counterfactual=100.0% | Invariance=100.0%", "#4ADE80"),
                    ("", "#FFFFFF"),
                    ("  -> Bridge hops rendered: 173  |  Solder junctions rendered: 106", "#FBBF24"),
                    ("  -> Zero bounding-box collisions across all 90 PNG schematics", "#FBBF24"),
                ],
            ),
        )

        # 6. Hard Schematic Inspection
        def s_hard(fig, ax):
            _embed(fig, "d:/hack2skill/outputs/dataset/images/ctb_026_fault_diagnosis_hard.png", [0.05, 0.14, 0.90, 0.73])

        add_scene("hard_sample", 9.0, "Generated Hard-Tier Schematic", "Inspecting ctb_026_fault_diagnosis_hard: IEEE gates, 12 bridge hops, 2 solder dots, and red SA0 fault.", s_hard)

        # 7. Triplet Previews (Connectivity, Fault, Critical Input)
        add_scene(
            "trip_conn",
            9.5,
            "Triplet Proof: Connectivity Trace",
            "Base (YES) -> Counterfactual wire disconnect (NO) -> Theme + Vertical Row Permutation (still YES).",
            lambda f, a: _embed(f, "d:/hack2skill/outputs/dataset/previews/triplet_connectivity_trace.png", [0.03, 0.14, 0.94, 0.72]),
        )
        add_scene(
            "trip_fault",
            9.5,
            "Triplet Proof: Fault Diagnosis",
            "Counterfactual input flip toggles fault observability (NO -> YES); row permutation preserves NO.",
            lambda f, a: _embed(f, "d:/hack2skill/outputs/dataset/previews/triplet_fault_diagnosis.png", [0.03, 0.14, 0.94, 0.72]),
        )
        add_scene(
            "trip_crit",
            9.5,
            "Triplet Proof: Critical Input",
            "Single-point-of-failure pin shifts on counterfactual edit and stays exact even when IN_rows permute.",
            lambda f, a: _embed(f, "d:/hack2skill/outputs/dataset/previews/triplet_critical_input.png", [0.03, 0.14, 0.94, 0.72]),
        )

        # 8. 5-Pillar Validation Chart
        add_scene(
            "val_chart",
            9.0,
            "5-Pillar Validation Summary",
            "All 30 base tasks (90 images) pass Dual-Solver, Collision/WCAG, Counterfactual, Invariance, and Zero-Leakage.",
            lambda f, a: _embed(f, "d:/hack2skill/outputs/evidence/charts/validation_summary.png", [0.08, 0.14, 0.84, 0.72]),
        )

        # 9. Terminal Step 3: Live Gemini 2.5 Flash Evaluation
        add_scene(
            "term_eval",
            10.0,
            "Step 3: Live Gemini 2.5 Flash Evaluation",
            "Live API eval proves image necessity: Blind Text-Only gets 0% on Hard vs 60% with Vision+Text.",
            lambda f, a: _terminal_scene(
                a,
                [
                    ("PS D:\\hack2skill> python -u -m factory.cli evaluate --out outputs --max-eval 15", "#38BDF8"),
                    ("[evaluate] Running blind text-only ablation: gemini/gemini-2.5-flash (No Image)...", "#E2E8F0"),
                    ("  -> Blind Text-Only: 5/15 (33.3%)  |  Easy: 60%  |  Medium: 40%  |  Hard: 0.0%", "#F87171"),
                    ("[evaluate] Running live VLM evaluation: gemini/gemini-2.5-flash (Vision+Text)...", "#E2E8F0"),
                    ("  -> Vision+Text:     9/15 (60.0%)  |  Easy: 80%  |  Medium: 40%  |  Hard: 60.0%", "#4ADE80"),
                    ("     - Strongest: connectivity_trace (100.0%), critical_input (66.7%)", "#93C5FD"),
                    ("     - Weakest:   fault_diagnosis (33.3%), signal_depth (33.3%)", "#FBBF24"),
                    ("[evaluate] Running counterfactual & invariance consistency check (N=10 pairs)...", "#E2E8F0"),
                    ("  -> Counterfactual Acc: 90.0% (60% pair) | Invariance Acc: 40.0% (30% pair)", "#FBBF24"),
                ],
            ),
        )

        # 10. Benchmark Accuracy & Invariance Collapse Charts
        def s_eval_charts(fig, ax):
            _embed(fig, "d:/hack2skill/outputs/evidence/charts/benchmark_accuracy.png", [0.02, 0.16, 0.58, 0.68])
            _embed(fig, "d:/hack2skill/outputs/evidence/charts/pair_consistency.png", [0.61, 0.18, 0.37, 0.63])

        add_scene(
            "eval_charts",
            12.0,
            "Frontier Model Strengths & Weaknesses",
            "gemini-2.5-flash drops to 30% invariance pair consistency when input rows permute—exposing spatial shortcuts.",
            s_eval_charts,
        )

        # 11. Closing Summary
        def s_close(fig, ax):
            ax.text(50, 68, "CircuitTraceBench — Ready for Reproduction", color="#FFFFFF", fontsize=26, fontweight="bold", ha="center", va="center")
            ax.text(50, 56, "Public GitHub: https://github.com/RISHAV-WEB-AI/hack2skill", color="#38BDF8", fontsize=16, fontweight="bold", ha="center", va="center")
            ax.text(50, 44, "Reproduce Everything:  python -m factory.cli run-all --count 30 --seed 2026 --out outputs", color="#4ADE80", fontsize=13, family="monospace", ha="center", va="center")
            ax.text(50, 30, "Team Hackos (Rishav Yadav)  •  Track 2: Visual Problem & Model Evaluation", color="#FB923C", fontsize=14, fontweight="bold", ha="center", va="center")

        add_scene("closing", 7.0, "Deliverables", "All source code, 90 validated schematics, charts, and submission PDF are live on GitHub. Thank you!", s_close)

        concat_txt = os.path.join(tmp, "frames.txt")
        with open(concat_txt, "w", encoding="utf-8") as f:
            for p, dur in scenes:
                p_norm = p.replace("\\", "/")
                f.write(f"file '{p_norm}'\n")
                f.write(f"duration {dur}\n")
            f.write(f"file '{scenes[-1][0].replace(chr(92), '/')}'\n")

        cmd = [
            ffmpeg_exe,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_txt,
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-r",
            "24",
            "-movflags",
            "+faststart",
            out_mp4,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


if __name__ == "__main__":
    build_demo_video()
