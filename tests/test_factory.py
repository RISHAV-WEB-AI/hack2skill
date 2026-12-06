"""Unit tests verifying determinism, dual-solver equivalence, counterfactual flips, and invariance."""

from __future__ import annotations

import os
import tempfile
import unittest

from factory.generator import ALL_ARCHETYPES, generate_task
from factory.perturbations import build_counterfactual_variant, build_invariance_variant
from factory.solver import solve_iterative_topological, solve_recursive
from factory.validator import audit_text_shortcut, audit_visual_legibility


class TestCircuitTraceBench(unittest.TestCase):
    def test_all_archetypes_generate_and_validate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for idx, arch in enumerate(ALL_ARCHETYPES):
                task = generate_task(
                    task_index=idx,
                    archetype=arch,
                    difficulty="medium",
                    base_seed=1000,
                    images_dir=tmp,
                )
                # Dual solver equivalence
                a_out, a_tr = solve_recursive(task.netlist, apply_fault=True)
                b_out, b_tr = solve_iterative_topological(task.netlist, apply_fault=True)
                self.assertEqual(a_out, b_out)
                self.assertEqual(a_tr, b_tr)

                # Visual collision & contrast audit
                vis = audit_visual_legibility(task)
                self.assertTrue(vis["passed"], f"{arch} failed visual audit: {vis}")
                self.assertEqual(vis["collision_count"], 0)

                # Zero text leakage
                sc = audit_text_shortcut(task)
                self.assertTrue(sc["passed"])

                # Counterfactual sensitivity flip
                cf = build_counterfactual_variant(task, images_dir=tmp)
                self.assertEqual(cf["status"], "verified", f"{arch} counterfactual not verified: {cf}")
                self.assertTrue(cf["flipped"], f"{arch} counterfactual did not flip")
                self.assertNotEqual(cf["original_answer"], cf["counterfactual_answer"])

                # Visual invariance preservation
                inv = build_invariance_variant(task, images_dir=tmp)
                self.assertEqual(inv["status"], "verified")
                self.assertTrue(inv["preserved"])
                self.assertEqual(inv["original_answer"], inv["invariance_answer"])
                self.assertTrue(os.path.exists(inv["image_path"]))

    def test_determinism_same_seed_same_answer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            t1 = generate_task(0, "output_state", "hard", base_seed=555, images_dir=tmp1)
            t2 = generate_task(0, "output_state", "hard", base_seed=555, images_dir=tmp2)
            self.assertEqual(t1.answer, t2.answer)
            self.assertEqual(t1.question, t2.question)
            self.assertEqual(t1.netlist.to_dict(), t2.netlist.to_dict())


if __name__ == "__main__":
    unittest.main()
