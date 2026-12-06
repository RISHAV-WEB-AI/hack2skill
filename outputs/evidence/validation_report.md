# CircuitTraceBench Validation & Evaluation Report

## 1. 5-Pillar Programmatic Validation Summary

- **Total Base Tasks:** 30
- **Dual-Solver Agreement Rate (Recursive AST vs. Kahn Topological / BFS vs. DFS):** 100.0%
- **Visual Legibility & Collision-Free Audit:** 100.0%
- **Counterfactual Sensitivity Flip Rate:** 100.0% (30 verified pairs)
- **Visual Invariance Preservation Rate:** 100.0% (30 verified pairs)
- **Zero Text-Leakage Audit:** 100.0%
- **Total Wire Bridge Hops Rendered:** 173
- **Total Solder Junctions Rendered:** 106

## 2. Model & Baseline Evaluation Results

| Model / Baseline | Mode | Correct / Total | Overall Accuracy | Easy | Medium | Hard |
|---|---|---:|---:|---:|---:|---:|
| Uniform Random Chance | offline_baseline | 6 / 15 | 40.0% | 60.0% | 40.0% | 20.0% |
| Blind Majority-Class | offline_baseline | 9 / 15 | 60.0% | 100.0% | 20.0% | 60.0% |
| gemini-2.5-flash (Blind Text-Only) | gemini | 5 / 15 | 33.3% | 60.0% | 40.0% | 0.0% |
| gemini-2.5-flash (Vision+Text) | gemini | 9 / 15 | 60.0% | 80.0% | 40.0% | 60.0% |

## 3. Counterfactual & Visual Invariance Pair Consistency (Live VLM)

| Model | Sample Size | Counterfactual Acc | Both-Right CF Consistency | Invariance Acc | Both-Right Invariance Consistency |
|---|---:|---:|---:|---:|---:|
| gemini-2.5-flash | 10 | 90.0% | 60.0% | 40.0% | 30.0% |
