# Hack2skill Submission Copy & Deck Guide — Track 2 (Visual Task Factory)

---

## 1. Hack2skill Submission Form Fields

### Challenges (Dropdown)
Select: **Visual Problem & Model Evaluation** (Track 2)

### Prototype Brief (842 / 1024 characters)
```text
CircuitTraceBench is a deterministic Visual Task Factory for safety-critical digital logic and PLC interlock schematics. From a seed and scale parameter, our Python CLI synthesizes boolean DAG netlists across 5 reasoning archetypes (output evaluation, stuck-at fault impact, bridge-hop vs. solder-junction tracing, unique critical-input detection, and shortest gate depth) and 3 difficulty tiers, rendering IEEE/IEC schematics across 3 themes. Ground truth is verified independently of any VLM by dual solvers (Recursive AST vs. Kahn Topological; BFS vs. DFS). Across 30 base tasks (90 schematics with counterfactual and invariance twins), our 5-pillar audit achieves 100% validation. Evaluating gemini-2.5-flash (N=15) exposes key weaknesses: 60% Vision+Text vs. 33.3% Blind Text-Only (0% on hard), 33.3% on fault/depth tasks, and 30% invariance consistency under row permutation.
```

### Technology Stack being used (361 / 1024 characters)
```text
Python 3.12, Matplotlib (vector-precision IEEE logic gate & Manhattan wire bridge/junction rendering), Pillow (raster & pixel-variance inspection), NumPy, NetworkX, Requests, python-dotenv, unittest. Deterministic dual-solver engine (Recursive AST + Kahn Topological Sort; BFS + DFS). Supports Gemini (gemini-2.5-flash), OpenRouter, and OpenAI VLM evaluation APIs.
```

---

## 2. 10-Slide Content for `Innodata | IDEA SUBMISSION` Deck (Export as PDF <= 5 MB)

### Slide 1 — Title Slide
- **Project Title:** CircuitTraceBench: Automated Visual Task Factory for Logic & Fault Schematics
- **Track:** Track 2 — Visual Problem & Model Evaluation
- **Team Name:** Hackos
- **Team Lead:** Rishav Yadav

### Slide 2 — Problem & Real-World Impact
- **The Challenge:** Frontier VLMs struggle on exact topological tracing in engineering schematics, often confusing non-connecting wire bridges with electrical junctions or missing negation bubbles.
- **Why It Matters:** In industrial PLC interlocks, avionics, and hardware verification, schematic misreads cause safety bypasses and incorrect fault triage.
- **Our Goal:** Build a 100% deterministic, shortcut-resistant benchmark factory that tests genuine visual circuit understanding.

### Slide 3 — Opportunity & USP (Why CircuitTraceBench Stands Out)
- **Zero Model-in-the-Loop Truth:** Reference answers come from dual independent boolean/graph solvers—never generated or guessed by an LLM.
- **Built-In Anti-Shortcut Proofs:** Every base task is paired with a **Counterfactual Twin** (1 edit flips the answer) and a **Visual Invariance Twin** (theme + row permutation preserves the answer).
- **Automated Visual Quality Gate:** Bounding-box collision checks + WCAG contrast >= 4.5:1 guarantee every generated image is legible.

### Slide 4 — Key Features & 5 Task Archetypes
- `output_state`: End-to-end binary signal propagation (`0`/`1`)
- `fault_diagnosis`: Red `FAULT: SA0/SA1` observability impact (`YES`/`NO`)
- `connectivity_trace`: Filled solder-dot junctions vs. semicircular bridge hops (`YES`/`NO`)
- `critical_input`: Mathematically unique single-point-of-failure input pin (`IN_k`)
- `signal_depth`: Shortest active gate-depth counting across multi-branch topologies

### Slide 5 — End-to-End Pipeline Flow
1. **Seeded DAG Netlist Synthesis** (3 tiers: Easy 3–4 gates, Medium 5–7 gates, Hard 8–11 gates)
2. **Dual Independent Solvers** (Recursive AST + Kahn Topological; BFS + DFS)
3. **IEEE/IEC Vector Renderer** (3 themes + Manhattan bridge hops & solder junctions)
4. **Perturbation Engine** (Counterfactual flip + Invariance row-permutation twins)
5. **5-Pillar Auditor & Evaluation Harness** (Random/Majority/Blind baselines + VLM API)

*(Embed `outputs/dataset/previews/triplet_fault_diagnosis.png` or `triplet_connectivity_trace.png` here!)*

### Slide 6 — Validation Evidence & Results
- **Generated Dataset:** 30 base tasks + 30 counterfactual twins + 30 invariance twins = **90 schematics** (173 wire bridge hops, 106 solder junctions).
- **5-Pillar Audit Results:**
  - Dual-Solver Agreement: **100.0% (30/30)**
  - Collision-Free & WCAG Contrast (>= 4.5:1): **100.0% (30/30)**
  - Counterfactual Sensitivity Flip Rate: **100.0% (30/30)**
  - Visual Invariance Preservation Rate: **100.0% (30/30)**
  - Zero Text-Leakage Audit: **100.0% (30/30)**
- **Live Frontier VLM Evaluation (`gemini-2.5-flash`, `N = 15` balanced subset):**
  - **Vision+Text:** **60.0%** (`9/15` — Easy `80%`, Medium `40%`, Hard `60%`) vs. **Blind Text-Only:** **33.3%** (`5/15`, **`0.0%` on Hard**)
  - **Failure Taxonomy:** Strong on `connectivity_trace` (`100%`), weak on `fault_diagnosis` (`33.3%`) & `signal_depth` (`33.3%`)
  - **Pair Consistency (`N = 10`):** Counterfactual Acc **90.0%** (`60%` pair) vs. **Visual Invariance Acc 40.0% (`30%` pair)**

*(Embed `outputs/evidence/charts/validation_summary.png`, `outputs/evidence/charts/benchmark_accuracy.png`, and `outputs/evidence/charts/pair_consistency.png` here!)*

### Slide 7 — System Architecture
- Modular Python package (`factory/`):
  - `schema.py` → `generator.py` → `solver.py` → `renderer.py` → `perturbations.py` → `validator.py` → `evaluator.py` → `charts.py` → `cli.py`
- Full deterministic reproducibility from `--seed` + automated `unittest` suite (`tests/test_factory.py`).

### Slide 8 — Technology Stack
- **Language & Core:** Python 3.12, `unittest`
- **Rendering & Image Audit:** Matplotlib (`PathPatch`, `Arc`, `FancyBboxPatch`), Pillow, NumPy
- **Graph & Solver Engine:** Custom Recursive AST + Kahn Topological Simulator, BFS + DFS
- **VLM Evaluation:** REST API adapters for Gemini (`gemini-2.5-flash`), OpenRouter, OpenAI (`gpt-4o-mini`)

### Slide 9 — Practical Impact, Scalability & Cost
- **Near-Zero Generation Cost:** 90 high-res validated schematic images generated locally on CPU in ~15 seconds at \$0 API cost.
- **Infinite Scaling:** Any `--count N` and `--seed S` generates fresh, non-contaminated test splits on demand.
- **Direct Industry Transfer:** Extensible to IEC-61131 ladder diagrams, P&ID piping schematics, and PCB routing inspection.

### Slide 10 — Deliverables & Verification Links
- **Public GitHub Repository:** `<PASTE_YOUR_GITHUB_REPO_URL>`
- **Demo Video Link:** `<PASTE_YOUR_UNLISTED_YOUTUBE_OR_LOOM_URL>`
- **Key Artifacts Included:** `factory/`, `tests/`, `outputs/dataset/manifest.json`, `outputs/evidence/validation_report.md`, `outputs/evidence/charts/`

---

## 3. 3-Minute Demo Video Script (Screen Recording Checklist)

### Preparation Before Recording
- Open terminal in `d:\hack2skill`.
- Have `outputs/dataset/previews/triplet_connectivity_trace.png`, `outputs/dataset/images/ctb_026_fault_diagnosis_hard.png`, and `outputs/evidence/charts/validation_summary.png` open in image tabs/previewer so you can switch smoothly.

### Script (Target: ~3 minutes)
- **0:00 – 0:30 | Problem & Approach:**
  - Show `README.md` architecture diagram.
  - Explain: *"We built CircuitTraceBench for Track 2—a deterministic Visual Task Factory generating safety-critical digital logic schematics. Errors in reading bridge hops vs. solder junctions or stuck-at faults matter in real hardware & PLC engineering, and frontier VLMs can't solve these via text shortcuts."*
- **0:30 – 1:15 | Live Pipeline Execution:**
  - Run in terminal:
    ```bash
    python -m unittest discover -s tests -v
    python -m factory.cli run-all --count 30 --seed 2026 --out outputs
    ```
  - Point out the live console output: `Dual-Solver=100.0% | Visual=100.0% | Counterfactual=100.0% | Invariance=100.0%`.
- **1:15 – 2:15 | Visual Inspection of Generated Triplets:**
  - Open `outputs/dataset/images/ctb_026_fault_diagnosis_hard.png` — highlight IEEE gates, inversion bubbles, 12 bridge hops, solder dots, and the red `FAULT: SA0` badge.
  - Open `outputs/dataset/previews/triplet_connectivity_trace.png` — show Base (`YES`) vs. Counterfactual single-wire edit (`NO`) vs. Visual Invariance twin (`blueprint`/`cad_light` theme + permuted vertical pin rows, still `YES`).
- **2:15 – 3:00 | Validation & Evaluation Evidence:**
  - Open `outputs/evidence/validation_report.md` and `outputs/evidence/charts/validation_summary.png` + `benchmark_accuracy.png`.
  - Highlight: *"Every answer is cross-checked by two independent solvers, 100% collision-free, 100% counterfactual-sensitive, and 100% invariant—with chance/majority baselines at 30%/50% proving visual necessity. If a Gemini or OpenAI API key is set in `.env`, the `evaluate` command also logs live VLM vs. Blind Text-Only performance automatically."*
