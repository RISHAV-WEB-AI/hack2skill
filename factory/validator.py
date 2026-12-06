"""5-pillar programmatic validation suite for CircuitTraceBench tasks."""

from __future__ import annotations

import os
from typing import Any, Dict, List

import numpy as np
from PIL import Image

from .schema import VisualTask
from .solver import verify_and_solve_task


def audit_visual_legibility(task: VisualTask) -> Dict[str, Any]:
    """Verify zero bounding-box collisions, WCAG contrast >= 4.5, and crisp raster output."""
    meta = task.render_meta
    if meta is None:
        return {"passed": False, "reason": "missing_render_metadata"}

    collisions: List[str] = []
    boxes = meta.boxes
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            if boxes[i].overlaps(boxes[j], margin=0.1):
                collisions.append(f"{boxes[i].label}<->{boxes[j].label}")

    if not os.path.exists(task.image_path):
        return {"passed": False, "reason": "image_missing"}

    with Image.open(task.image_path) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.float32)
        pixel_std = float(arr.std())
        w, h = im.size

    contrast_ok = meta.min_contrast_ratio >= 4.5
    raster_ok = w >= 600 and h >= 400 and pixel_std > 8.0
    passed = len(collisions) == 0 and contrast_ok and raster_ok

    return {
        "passed": passed,
        "collision_count": len(collisions),
        "collisions": collisions,
        "min_contrast_ratio": meta.min_contrast_ratio,
        "contrast_ok": contrast_ok,
        "width_px": w,
        "height_px": h,
        "pixel_std": round(pixel_std, 2),
        "crossing_count": meta.crossing_count,
        "bridge_hop_count": meta.bridge_hop_count,
        "solder_junction_count": meta.solder_junction_count,
    }


def audit_text_shortcut(task: VisualTask) -> Dict[str, Any]:
    """Check that question text does not leak the canonical answer."""
    q_lower = task.question.lower()
    ans = task.answer.strip()
    leaks_answer = False
    if task.archetype == "critical_input":
        # Pin labels are listed as options in the prompt; ensure none is singled out
        leaks_answer = f"answer is {ans.lower()}" in q_lower
    elif task.archetype == "output_state":
        leaks_answer = f"value is {ans.lower()}" in q_lower
    else:
        leaks_answer = f"answer is {ans.lower()}" in q_lower

    return {
        "passed": not leaks_answer,
        "leaks_answer": leaks_answer,
        "chance_baseline": round(1.0 / max(1, len(task.choices)), 4),
    }


def validate_dataset(tasks: List[VisualTask]) -> Dict[str, Any]:
    """Run all 5 validation pillars across every task and produce an aggregate report."""
    per_task: List[Dict[str, Any]] = []

    dual_solver_pass = 0
    visual_audit_pass = 0
    counterfactual_pass = 0
    counterfactual_total = 0
    invariance_pass = 0
    invariance_total = 0
    no_leakage_pass = 0

    for task in tasks:
        # 1. Re-run dual independent solver verification
        ans_check, _ = verify_and_solve_task(
            task.archetype,
            task.netlist,
            probe_source_id=task.render_style.probe_source_id,
            probe_target_id=task.render_style.probe_target_id,
        )
        solver_ok = ans_check == task.answer
        if solver_ok:
            dual_solver_pass += 1

        # 2. Visual legibility & collision check
        vis = audit_visual_legibility(task)
        if vis["passed"]:
            visual_audit_pass += 1

        # 3. Counterfactual flip check
        cf = task.counterfactual_pair or {}
        cf_ok = bool(cf.get("status") == "verified" and cf.get("flipped") is True)
        if cf.get("status") == "verified":
            counterfactual_total += 1
            if cf_ok:
                counterfactual_pass += 1

        # 4. Invariance check
        inv = task.invariance_pair or {}
        inv_ok = bool(inv.get("status") == "verified" and inv.get("preserved") is True)
        if inv.get("status") == "verified":
            invariance_total += 1
            if inv_ok:
                invariance_pass += 1

        # 5. Text shortcut / zero leakage check
        shortcut = audit_text_shortcut(task)
        if shortcut["passed"]:
            no_leakage_pass += 1

        per_task.append(
            {
                "task_id": task.task_id,
                "archetype": task.archetype,
                "difficulty": task.difficulty,
                "answer": task.answer,
                "dual_solver_ok": solver_ok,
                "visual_audit": vis,
                "counterfactual_flipped": cf_ok,
                "invariance_preserved": inv_ok,
                "no_text_leakage": shortcut["passed"],
            }
        )

    n = len(tasks)
    summary = {
        "total_tasks": n,
        "dual_solver_agreement_rate": round(dual_solver_pass / max(1, n), 4),
        "visual_legibility_pass_rate": round(visual_audit_pass / max(1, n), 4),
        "counterfactual_flip_rate": round(counterfactual_pass / max(1, counterfactual_total), 4),
        "counterfactual_verified_count": counterfactual_total,
        "invariance_preservation_rate": round(invariance_pass / max(1, invariance_total), 4),
        "invariance_verified_count": invariance_total,
        "zero_leakage_rate": round(no_leakage_pass / max(1, n), 4),
        "total_bridge_hops_rendered": sum(
            (t.render_meta.bridge_hop_count if t.render_meta else 0) for t in tasks
        ),
        "total_solder_junctions_rendered": sum(
            (t.render_meta.solder_junction_count if t.render_meta else 0) for t in tasks
        ),
        "per_task": per_task,
    }
    return summary
