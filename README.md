# CircuitTraceBench — Programmatic Visual Task Factory for Safety-Critical Logic Schematics

**Team:** Hackos (Rishav Yadav)  
**Track:** Track 2 — Visual Problem & Model Evaluation (Innodata AI Hackathon)  
**Domain:** Industrial PLC / Safety-Interlock Digital Logic Schematics  

---

## 1. Real-World Application & Why Errors Matter

In industrial automation, avionics, power-grid protection, and hardware verification, engineers inspect **digital logic & safety-interlock schematics** to trace signal propagation, verify stuck-at fault observability, distinguish **electrical solder-dot junctions** from **non-connecting wire bridge hops**, and identify single-point-of-failure inputs.

A single visual misread—confusing a wire crossover hop with a solder junction, missing an inversion bubble (`NAND`/`NOR`/`NOT`), or mis-tracing a multi-hop path—causes silent safety-interlock bypasses or erroneous fault triage. Frontier multimodal models frequently rely on spatial proximity or text-only heuristics rather than exact topological wire tracing, making schematic reasoning an ideal, high-impact visual benchmark.

---

## 2. Pipeline Architecture & Anti-Shortcut Design

```text
Seeded DAG Netlist Generator (5 Archetypes x 3 Complexity Tiers)
   │
   ├──► Dual Independent Ground-Truth Solvers (100% Agreement Required)
   │       ├─ Solver A: Recursive Memoized AST Evaluator + DFS Path Check
   │       └─ Solver B: Kahn Topological Iterative Simulator + BFS Path Check
   │
   ├──► IEEE/IEC Vector-Precision Schematic Renderer
   │       ├─ Explicit Solder-Dot Junctions vs. Semicircular Bridge Hops
   │       └─ 3 Visual Themes: cad_light | blueprint_dark | high_contrast_mono
   │
   ├──► Perturbation Engine (Per-Task Twins)
   │       ├─ Counterfactual Twin: 1 visual/structural edit -> answer MUST flip
   │       └─ Invariance Twin: theme + vertical row permutation -> answer MUST hold
   │
   ├──► 5-Pillar Automated Validation Suite (100.0% Pass Across All 30 Tasks)
   │       └─ Dual-Solver | Collision & WCAG Contrast | Counterfactual | Invariance | Zero-Leakage
   │
   └──► Evaluation & Evidence Harness
           ├─ Baselines: Uniform Random Chance + Blind Majority-Class
           └─ Live VLM APIs: Gemini / OpenRouter / OpenAI (Vision+Text vs. Blind Text-Only)
```

### 5 Distinct Task Archetypes (Meaningful Variation)
1. **`output_state`** — Trace binary inputs through mixed logic gates (`AND`, `OR`, `NAND`, `NOR`, `XOR`, `NOT`, `BUF`) to determine `OUT_0` (`0` or `1`).
2. **`fault_diagnosis`** — Given a visually marked stuck-at fault (`FAULT: SA0` / `FAULT: SA1`) on an internal gate output wire, determine if it alters `OUT_0` (`YES` or `NO`).
3. **`connectivity_trace`** — Distinguish filled solder junctions from semicircular bridge hops to determine directed connectivity between highlighted nodes (`YES` or `NO`).
4. **`critical_input`** — Identify the mathematically unique single input pin whose toggle flips `OUT_0` (e.g., `IN_2`).
5. **`signal_depth`** — Count the minimum number of logic gates along the shortest directed path between highlighted source and target nodes.

### 3 Controlled Complexity Tiers
- **Easy:** 3 inputs, 2 layers, 3–4 gates
- **Medium:** 4 inputs, 3 layers, 5–7 gates
- **Hard:** 5 inputs, 4 layers, 8–11 gates (dense wire crossings & bridge hops)

---

## 3. Verified Validation Results (`N = 30` Base Tasks = `90` Rendered Schematics)

Generated via `python -m factory.cli run-all --count 30 --seed 2026 --out outputs`:

| Validation Pillar | Verified Result |
|---|---:|
| Dual-Solver Agreement (Recursive AST vs. Kahn Topological; BFS vs. DFS) | **100.0% (30/30)** |
| Collision-Free Bounding Boxes & WCAG Contrast (>= 4.5:1) | **100.0% (30/30)** |
| Counterfactual Sensitivity Flip Rate | **100.0% (30/30)** |
| Visual Invariance Preservation Rate (Theme + Row Permutation) | **100.0% (30/30)** |
| Zero Text-Leakage Audit | **100.0% (30/30)** |
| Wire Bridge Hops / Solder Junctions Rendered (Base Set) | **173 hops / 106 junctions** |

### Model & Baseline Evaluation (`N = 15` Balanced Subset: 5 Archetypes × 3 Tiers)
- **Uniform Random Chance:** `6 / 15` (**40.0%**) — Easy `60.0%`, Medium `40.0%`, Hard `20.0%`
- **Blind Majority-Class:** `9 / 15` (**60.0%**) — Easy `100.0%`, Medium `20.0%`, Hard `60.0%`
- **`gemini-2.5-flash` (Blind Text-Only, No Image):** `5 / 15` (**33.3%**) — Easy `60.0%`, Medium `40.0%`, **Hard `0.0%`**
- **`gemini-2.5-flash` (Vision+Text):** `9 / 15` (**60.0%**) — Easy `80.0%`, Medium `40.0%`, **Hard `60.0%`**
  - Strongest on `connectivity_trace` (**100.0%**), `critical_input` (**66.7%**), `output_state` (**66.7%**)
  - Weakest on `fault_diagnosis` (**33.3%**) and `signal_depth` (**33.3%**)
- **Pair Consistency (`N = 10` Matched Pairs on `gemini-2.5-flash`):**
  - Counterfactual Variant Acc: **90.0%** | Both-Right Counterfactual Consistency: **60.0%**
  - Visual Invariance Variant Acc: **40.0%** | Both-Right Invariance Consistency: **30.0%** *(row permutation + theme shift breaks spatial-order heuristics)*

*(See [validation_report.md](outputs/evidence/validation_report.md), [validation_summary.png](outputs/evidence/charts/validation_summary.png), [benchmark_accuracy.png](outputs/evidence/charts/benchmark_accuracy.png), and [pair_consistency.png](outputs/evidence/charts/pair_consistency.png).)*

---

## 4. Quickstart & Reproduction

```bash
pip install -r requirements.txt

# 1. Run unit tests (dual-solver, collision audit, counterfactual flip, invariance, determinism)
python -m unittest discover -s tests -v

# 2. Generate 30 base tasks + 30 counterfactual + 30 invariance twins, validate, and evaluate baselines
python -m factory.cli run-all --count 30 --seed 2026 --out outputs
```

### Live Frontier VLM Evaluation (Optional API Key)
Create a `.env` file (see `.env.example`) with `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, or `OPENAI_API_KEY`, then run:

```bash
python -m factory.cli evaluate --out outputs --provider gemini --model gemini-2.5-flash
```

This automatically evaluates both **Vision+Text** and **Blind Text-Only (No Image)** modes and updates `outputs/evidence/evaluation_results.json`, `outputs/evidence/validation_report.md`, and `outputs/evidence/charts/benchmark_accuracy.png`.

---

## 5. Repository Structure

```text
├── factory/
│   ├── schema.py          # Typed Netlist, RenderStyle, BoundingBox, and VisualTask schemas
│   ├── generator.py       # Deterministic seeded DAG & 5-archetype task generator
│   ├── solver.py          # Dual independent solvers (Recursive AST + Kahn Topological; BFS + DFS)
│   ├── renderer.py        # IEEE/IEC schematic renderer with bridge hops, solder dots & 3 themes
│   ├── perturbations.py   # Counterfactual mutator & visual invariance transformer
│   ├── validator.py       # 5-pillar automated validation & WCAG/collision auditor
│   ├── evaluator.py       # Frontier VLM REST evaluator + Random/Majority/Blind baselines
│   ├── charts.py          # Validation, benchmark accuracy, and triplet preview renderers
│   └── cli.py             # CLI entry point (generate, validate, evaluate, run-all)
├── tests/
│   └── test_factory.py    # Automated unittest suite
└── outputs/
    ├── dataset/           # manifest.json, 90 rendered PNG schematics, and triplet previews
    └── evidence/          # validation_report.json, validation_report.md, evaluation_results.json, charts/
```

---

## 6. Tools & Models Declared
- **Core Stack:** Python 3.12, Matplotlib (vector-precision IEEE gate & Manhattan wire rendering), Pillow, NumPy, NetworkX, Requests, `python-dotenv`, `unittest`.
- **Supported VLM Evaluation Endpoints:** Google Gemini (`gemini-2.5-flash`), OpenRouter, OpenAI (`gpt-4o-mini`).
- **AI Assistance Disclosure:** Pipeline code and documentation were authored with Antigravity AI coding assistance; all task generation, netlist solving, rendering, collision checks, counterfactual flips, and invariance checks execute deterministically in pure Python without LLM involvement.
