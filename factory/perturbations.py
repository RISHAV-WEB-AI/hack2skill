"""Automated Counterfactual Sensitivity & Visual Invariance pair generators."""

from __future__ import annotations

import copy
import os
import random
from typing import Any, Dict, List, Optional, Tuple

from .generator import THEMES, _format_question
from .renderer import render_schematic
from .schema import FaultSpec, GateNode, GateType, Netlist, RenderStyle, VisualTask
from .solver import (
    find_critical_inputs,
    has_directed_path_bfs,
    shortest_gate_depth,
    solve_recursive,
    verify_and_solve_task,
)

FLIP_GATE_MAP: Dict[GateType, GateType] = {
    "AND": "NAND",
    "NAND": "AND",
    "OR": "NOR",
    "NOR": "OR",
    "NOT": "BUF",
    "BUF": "NOT",
    "XOR": "OR",
}


def build_counterfactual_variant(
    task: VisualTask,
    images_dir: str,
) -> Dict[str, Any]:
    """Mutate ONE visual/structural element so the canonical answer deterministically flips."""
    arch = task.archetype
    orig_ans = task.answer
    ps = task.render_style.probe_source_id
    pt = task.render_style.probe_target_id

    cand_netlist: Optional[Netlist] = None
    mutation_desc = ""
    new_ans = ""
    new_trace: Dict[str, Any] = {}

    if arch == "output_state":
        # Try flipping one input pin value first
        for idx, pin in enumerate(task.netlist.input_pins):
            nl = copy.deepcopy(task.netlist)
            nl.input_pins[idx].value = 1 - nl.input_pins[idx].value
            ans, tr = verify_and_solve_task(arch, nl)
            if ans != orig_ans:
                cand_netlist = nl
                new_ans, new_trace = ans, tr
                mutation_desc = f"Flipped {pin.id} from {pin.value} to {1 - pin.value}"
                break
        # Fallback: toggle one gate type (e.g. output gate AND <-> NAND)
        if cand_netlist is None:
            for gidx, g in enumerate(task.netlist.gates):
                nl = copy.deepcopy(task.netlist)
                old_t = nl.gates[gidx].gate_type
                new_t = FLIP_GATE_MAP[old_t]
                nl.gates[gidx].gate_type = new_t
                ans, tr = verify_and_solve_task(arch, nl)
                if ans != orig_ans:
                    cand_netlist = nl
                    new_ans, new_trace = ans, tr
                    mutation_desc = f"Changed gate {g.id} from {old_t} to {new_t}"
                    break

    elif arch == "fault_diagnosis":
        # Flip an input pin or move fault to toggle observability (YES <-> NO)
        for idx, pin in enumerate(task.netlist.input_pins):
            nl = copy.deepcopy(task.netlist)
            nl.input_pins[idx].value = 1 - nl.input_pins[idx].value
            ans, tr = verify_and_solve_task(arch, nl)
            if ans != orig_ans:
                cand_netlist = nl
                new_ans, new_trace = ans, tr
                mutation_desc = f"Flipped {pin.id} to {nl.input_pins[idx].value}, toggling fault observability"
                break
        if cand_netlist is None:
            for gidx, g in enumerate(task.netlist.gates):
                if g.gate_type in ("NOT", "BUF"):
                    continue
                for new_gt in ("XOR", "AND", "OR", "NAND", "NOR"):
                    if new_gt == g.gate_type:
                        continue
                    nl = copy.deepcopy(task.netlist)
                    nl.gates[gidx].gate_type = new_gt
                    ans, tr = verify_and_solve_task(arch, nl)
                    if ans != orig_ans:
                        cand_netlist = nl
                        new_ans, new_trace = ans, tr
                        mutation_desc = f"Changed gate {g.id} from {g.gate_type} to {new_gt}, toggling fault observability"
                        break
                if cand_netlist is not None:
                    break

    elif arch == "connectivity_trace":
        assert ps is not None and pt is not None
        nl_base = copy.deepcopy(task.netlist)
        target_gate_idx = next(i for i, g in enumerate(nl_base.gates) if g.id == pt)
        # If disconnected (NO), rewire one input of pt (or layer-1 gate feeding pt) to ps
        # If connected (YES), replace references to ps with another non-path input pin
        if orig_ans == "NO":
            nl = copy.deepcopy(task.netlist)
            nl.gates[target_gate_idx].inputs[0] = ps
            ans, tr = verify_and_solve_task(arch, nl, probe_source_id=ps, probe_target_id=pt)
            if ans != orig_ans:
                cand_netlist = nl
                new_ans, new_trace = ans, tr
                mutation_desc = f"Connected wire from {ps} directly into {pt}"
        else:
            # Find another input pin that cannot reach pt (or disconnect ps from layer-1 gates)
            alt_pins = [p.id for p in nl_base.input_pins if p.id != ps]
            for alt in alt_pins:
                nl = copy.deepcopy(task.netlist)
                for g in nl.gates:
                    g.inputs = [alt if inp == ps else inp for inp in g.inputs]
                ans, tr = verify_and_solve_task(arch, nl, probe_source_id=ps, probe_target_id=pt)
                if ans != orig_ans:
                    cand_netlist = nl
                    new_ans, new_trace = ans, tr
                    mutation_desc = f"Disconnected {ps} fanout wires (rewired to {alt})"
                    break

    elif arch == "critical_input":
        # Flip one non-critical input or mutate one gate so a different single critical input emerges
        for idx, pin in enumerate(task.netlist.input_pins):
            if pin.id == orig_ans:
                continue
            nl = copy.deepcopy(task.netlist)
            nl.input_pins[idx].value = 1 - nl.input_pins[idx].value
            crit = find_critical_inputs(nl)
            if len(crit) == 1 and crit[0] != orig_ans:
                ans, tr = verify_and_solve_task(arch, nl)
                cand_netlist = nl
                new_ans, new_trace = ans, tr
                mutation_desc = f"Toggled {pin.id}, shifting unique critical input from {orig_ans} to {new_ans}"
                break
        if cand_netlist is None:
            for gidx, g in enumerate(task.netlist.gates):
                if g.gate_type in ("NOT", "BUF"):
                    continue
                for new_gt in ("AND", "OR", "NAND", "NOR", "XOR"):
                    if new_gt == g.gate_type:
                        continue
                    nl = copy.deepcopy(task.netlist)
                    nl.gates[gidx].gate_type = new_gt
                    crit = find_critical_inputs(nl)
                    if len(crit) == 1 and crit[0] != orig_ans:
                        ans, tr = verify_and_solve_task(arch, nl)
                        cand_netlist = nl
                        new_ans, new_trace = ans, tr
                        mutation_desc = f"Changed {g.id} from {g.gate_type} to {new_gt}, shifting critical input to {new_ans}"
                        break
                if cand_netlist is not None:
                    break
        if cand_netlist is None:
            # Rewire one layer-1 gate input to a different input pin
            pin_ids = [p.id for p in task.netlist.input_pins]
            for gidx, g in enumerate(task.netlist.gates):
                for port_i, cur_src in enumerate(g.inputs):
                    if cur_src not in pin_ids:
                        continue
                    for alt_pin in pin_ids:
                        if alt_pin == cur_src:
                            continue
                        nl = copy.deepcopy(task.netlist)
                        nl.gates[gidx].inputs[port_i] = alt_pin
                        crit = find_critical_inputs(nl)
                        if len(crit) == 1 and crit[0] != orig_ans:
                            ans, tr = verify_and_solve_task(arch, nl)
                            cand_netlist = nl
                            new_ans, new_trace = ans, tr
                            mutation_desc = f"Rewired {g.id} input from {cur_src} to {alt_pin}, shifting critical input to {new_ans}"
                            break
                    if cand_netlist is not None:
                        break
                if cand_netlist is not None:
                    break

    elif arch == "signal_depth":
        assert ps is not None
        tgt = pt or task.netlist.output_gate_id
        # Shortcut wire from ps directly into target gate (if depth > 1) -> depth drops to 1
        # OR insert a BUF gate on direct edge from ps -> depth increases
        nl = copy.deepcopy(task.netlist)
        tgt_gate = next(g for g in nl.gates if g.id == tgt)
        if ps not in tgt_gate.inputs:
            tgt_gate.inputs[0] = ps
            ans, tr = verify_and_solve_task(arch, nl, probe_source_id=ps, probe_target_id=tgt)
            if ans != orig_ans:
                cand_netlist = nl
                new_ans, new_trace = ans, tr
                mutation_desc = f"Added direct bypass wire from {ps} to {tgt}, changing min depth {orig_ans} -> {ans}"
        if cand_netlist is None:
            # Remove direct edge from ps to tgt if present, or route through layer-1 gate
            nl = copy.deepcopy(task.netlist)
            layer1 = [g for g in nl.gates if g.layer == 1]
            if layer1:
                nl_tgt = next(g for g in nl.gates if g.id == tgt)
                nl_tgt.inputs = [layer1[0].id if x == ps else x for x in nl_tgt.inputs]
                layer1[0].inputs[0] = ps
                if has_directed_path_bfs(nl, ps, tgt):
                    ans, tr = verify_and_solve_task(arch, nl, probe_source_id=ps, probe_target_id=tgt)
                    if ans != orig_ans:
                        cand_netlist = nl
                        new_ans, new_trace = ans, tr
                        mutation_desc = f"Rerouted {ps} through {layer1[0].id}, changing min depth {orig_ans} -> {ans}"

    if cand_netlist is None:
        return {
            "status": "skipped",
            "reason": "no_single_edit_flip_found",
            "flipped": False,
        }

    cf_id = f"{task.task_id}_cf"
    cand_netlist.netlist_id = cf_id.upper()
    cf_style = copy.deepcopy(task.render_style)
    cf_img = os.path.join(images_dir, f"{cf_id}.png")
    cf_meta = render_schematic(cand_netlist, cf_style, cf_img)
    cf_q, _, _ = _format_question(arch, cand_netlist, probe_source_id=ps, probe_target_id=pt)

    return {
        "status": "verified",
        "flipped": new_ans != orig_ans,
        "original_answer": orig_ans,
        "counterfactual_answer": new_ans,
        "mutation": mutation_desc,
        "image_path": cf_img,
        "question": cf_q,
        "render_meta": cf_meta.to_dict(),
        "solver_trace": new_trace,
    }


def build_invariance_variant(
    task: VisualTask,
    images_dir: str,
) -> Dict[str, Any]:
    """Render an invariance twin (different theme + permuted vertical rows + line width) preserving answer."""
    alt_themes = [t for t in THEMES if t != task.render_style.theme]
    new_theme = alt_themes[task.seed % len(alt_themes)]
    inv_id = f"{task.task_id}_inv"

    nl_copy = copy.deepcopy(task.netlist)
    nl_copy.netlist_id = inv_id.upper()

    inv_style = RenderStyle(
        theme=new_theme,
        row_permutation_seed=task.seed + 77,
        wire_spacing_jitter=0.45,
        line_width=2.3,
        show_input_values=task.render_style.show_input_values,
        probe_source_id=task.render_style.probe_source_id,
        probe_target_id=task.render_style.probe_target_id,
    )
    inv_img = os.path.join(images_dir, f"{inv_id}.png")
    inv_meta = render_schematic(nl_copy, inv_style, inv_img)

    inv_ans, inv_trace = verify_and_solve_task(
        task.archetype,
        nl_copy,
        probe_source_id=inv_style.probe_source_id,
        probe_target_id=inv_style.probe_target_id,
    )

    return {
        "status": "verified",
        "preserved": inv_ans == task.answer,
        "original_answer": task.answer,
        "invariance_answer": inv_ans,
        "transform": f"theme={task.render_style.theme}->{new_theme}, row_perm_seed={inv_style.row_permutation_seed}, lw=2.3",
        "image_path": inv_img,
        "render_meta": inv_meta.to_dict(),
        "solver_trace": inv_trace,
    }
