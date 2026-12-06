"""Deterministic seeded netlist and multi-archetype visual task generator."""

from __future__ import annotations

import copy
import os
import random
from typing import Dict, List, Optional, Tuple

from .renderer import render_schematic
from .schema import (
    DifficultyTier,
    FaultSpec,
    GateNode,
    GateType,
    InputPin,
    Netlist,
    RenderStyle,
    TaskArchetype,
    VisualTask,
    VisualTheme,
)
from .solver import (
    all_paths_gate_depths,
    find_critical_inputs,
    has_directed_path_bfs,
    shortest_gate_depth,
    solve_recursive,
    verify_and_solve_task,
)

BINARY_GATES: Tuple[GateType, ...] = ("AND", "OR", "NAND", "NOR", "XOR")
UNARY_GATES: Tuple[GateType, ...] = ("NOT", "BUF")
ALL_ARCHETYPES: Tuple[TaskArchetype, ...] = (
    "output_state",
    "fault_diagnosis",
    "connectivity_trace",
    "critical_input",
    "signal_depth",
)
THEMES: Tuple[VisualTheme, ...] = ("cad_light", "blueprint_dark", "high_contrast_mono")


def _tier_params(difficulty: DifficultyTier) -> Tuple[int, int, List[int]]:
    """Return (num_inputs, num_layers, gates_per_layer_max)."""
    if difficulty == "easy":
        return 3, 2, [2, 1]
    if difficulty == "medium":
        return 4, 3, [3, 2, 1]
    return 5, 4, [4, 3, 2, 1]


def build_layered_netlist(
    seed: int,
    difficulty: DifficultyTier,
    netlist_id: str,
    allow_skip_edges: bool = False,
    two_components: bool = False,
) -> Netlist:
    """Build a deterministic, acyclic layered boolean netlist."""
    rng = random.Random(seed)
    num_inputs, num_layers, max_per_layer = _tier_params(difficulty)

    input_pins = [
        InputPin(id=f"IN_{i}", value=rng.randint(0, 1), row_order=i)
        for i in range(num_inputs)
    ]

    gates: List[GateNode] = []
    layer_nodes: Dict[int, List[str]] = {0: [p.id for p in input_pins]}
    gate_counter = 1

    # Optionally partition inputs into two disjoint groups for connectivity_trace negatives
    comp_assignment: Dict[str, int] = {}
    if two_components:
        for idx, p in enumerate(input_pins):
            comp_assignment[p.id] = 0 if idx < (num_inputs + 1) // 2 else 1

    for layer in range(1, num_layers + 1):
        is_last = layer == num_layers
        if is_last:
            count = 1 if not two_components else 2
        else:
            lo = 2
            hi = max(lo, max_per_layer[layer - 1])
            count = rng.randint(lo, hi)
            if two_components and count < 2:
                count = 2

        current_layer_ids: List[str] = []
        prev_pool = list(layer_nodes[layer - 1])
        all_prev_pool = [nid for l in range(0, layer) for nid in layer_nodes[l]]

        for row in range(count):
            gid = f"G{gate_counter}"
            gate_counter += 1
            comp_id = row % 2 if two_components else 0
            if two_components:
                comp_assignment[gid] = comp_id

            if two_components:
                cand_prev = [n for n in prev_pool if comp_assignment[n] == comp_id]
                cand_all = [n for n in all_prev_pool if comp_assignment[n] == comp_id]
                if not cand_prev:
                    cand_prev = cand_all
            else:
                cand_prev = prev_pool
                cand_all = all_prev_pool

            # Decide unary vs binary gate
            if not is_last and len(cand_all) >= 1 and rng.random() < 0.22:
                gtype: GateType = rng.choice(UNARY_GATES)
                src = rng.choice(cand_prev)
                inputs = [src]
            else:
                gtype = rng.choice(BINARY_GATES)
                if allow_skip_edges and len(cand_all) >= 2 and rng.random() < 0.35:
                    pool = cand_all
                else:
                    pool = cand_prev if len(cand_prev) >= 2 else cand_all
                if len(pool) >= 2:
                    inputs = rng.sample(pool, 2)
                else:
                    inputs = [pool[0], pool[0]]

            gates.append(
                GateNode(
                    id=gid,
                    gate_type=gtype,
                    inputs=inputs,
                    layer=layer,
                    row_order=row,
                )
            )
            current_layer_ids.append(gid)
        layer_nodes[layer] = current_layer_ids

    output_gate_id = layer_nodes[num_layers][0]
    netlist = Netlist(
        netlist_id=netlist_id,
        seed=seed,
        difficulty=difficulty,
        input_pins=input_pins,
        gates=gates,
        output_gate_id=output_gate_id,
        output_pin_id="OUT_0",
    )
    return netlist


def _format_question(
    archetype: TaskArchetype,
    netlist: Netlist,
    probe_source_id: Optional[str] = None,
    probe_target_id: Optional[str] = None,
) -> Tuple[str, str, List[str]]:
    """Return (question_text, answer_type, choices)."""
    if archetype == "output_state":
        q = (
            f"Examine logic schematic {netlist.netlist_id}. Starting from the displayed binary values "
            f"on input pins ({', '.join(p.id for p in netlist.input_pins)}), trace all logic gates "
            f"(remember: filled dots are electrical junctions; semicircular hops are non-connecting wire bridges) "
            f"to output pin {netlist.output_pin_id}. What is the binary logic value (0 or 1) at {netlist.output_pin_id}? "
            f"Reply with only 0 or 1."
        )
        return q, "binary", ["0", "1"]

    if archetype == "fault_diagnosis":
        assert netlist.fault is not None
        sa = netlist.fault.stuck_at
        tgt = netlist.fault.target_node_id
        q = (
            f"Examine logic schematic {netlist.netlist_id}. A red fault marker indicates a stuck-at-{sa} "
            f"(SA{sa}) fault on the output wire of gate {tgt}, forcing its output to {sa}. "
            f"Under the displayed input pin values, does this fault cause output {netlist.output_pin_id} "
            f"to differ from its fault-free value? Reply with only YES or NO."
        )
        return q, "yes_no", ["YES", "NO"]

    if archetype == "connectivity_trace":
        q = (
            f"Examine logic schematic {netlist.netlist_id}. Following directed signal wires from left to right "
            f"(remember: filled dots are electrical junctions; semicircular hops are non-connecting wire crossovers), "
            f"is there a directed electrical signal path from {probe_source_id} to gate {probe_target_id} "
            f"(both highlighted with dashed purple/magenta borders)? Reply with only YES or NO."
        )
        return q, "yes_no", ["YES", "NO"]

    if archetype == "critical_input":
        pins = ", ".join(p.id for p in netlist.input_pins)
        q = (
            f"Examine logic schematic {netlist.netlist_id}. Under the displayed input values ({pins}), "
            f"exactly ONE input pin is critical: toggling that single input pin while holding all other inputs fixed "
            f"will flip the output value at {netlist.output_pin_id}. Which input pin is it? "
            f"Reply with only the pin label (e.g., IN_0)."
        )
        return q, "pin_label", [p.id for p in netlist.input_pins]

    if archetype == "signal_depth":
        tgt = probe_target_id or netlist.output_gate_id
        q = (
            f"Examine logic schematic {netlist.netlist_id}. Count the minimum number of logic gates "
            f"along a directed signal path from input pin {probe_source_id} (highlighted) to gate {tgt} "
            f"(driving {netlist.output_pin_id}), counting both the first gate fed by {probe_source_id} and {tgt} itself. "
            f"Reply with only an integer."
        )
        return q, "integer", ["1", "2", "3", "4", "5", "6"]

    raise ValueError(f"Unknown archetype: {archetype}")


def generate_task(
    task_index: int,
    archetype: TaskArchetype,
    difficulty: DifficultyTier,
    base_seed: int,
    images_dir: str,
    theme: Optional[VisualTheme] = None,
) -> VisualTask:
    """Generate and verify a single VisualTask + render its base image."""
    chosen_theme = theme or THEMES[task_index % len(THEMES)]
    task_id = f"ctb_{task_index:03d}_{archetype}_{difficulty}"
    want_parity = task_index % 2

    for attempt in range(80):
        seed = base_seed + task_index * 1000 + attempt
        rng = random.Random(seed)
        allow_skip = archetype in ("signal_depth", "connectivity_trace")
        two_comp = archetype == "connectivity_trace" and want_parity == 1

        netlist = build_layered_netlist(
            seed=seed,
            difficulty=difficulty,
            netlist_id=task_id.upper(),
            allow_skip_edges=allow_skip,
            two_components=two_comp,
        )

        probe_source_id: Optional[str] = None
        probe_target_id: Optional[str] = None
        show_inputs = True

        if archetype == "output_state":
            out_val, _ = solve_recursive(netlist, apply_fault=False)
            if out_val != want_parity:
                continue

        elif archetype == "fault_diagnosis":
            _, clean_trace = solve_recursive(netlist, apply_fault=False)
            internal_gates = [g for g in netlist.gates if g.id != netlist.output_gate_id]
            rng.shuffle(internal_gates)
            matched = False
            want_diff = want_parity == 0
            for g in internal_gates:
                netlist.fault = FaultSpec(target_node_id=g.id, stuck_at=1 - clean_trace[g.id])
                ans, _ = verify_and_solve_task("fault_diagnosis", netlist)
                if (ans == "YES") == want_diff:
                    matched = True
                    break
            if not matched:
                continue

        elif archetype == "connectivity_trace":
            show_inputs = False
            pins = list(netlist.input_pins)
            gates = list(netlist.gates)
            rng.shuffle(pins)
            rng.shuffle(gates)
            want_conn = want_parity == 0
            matched = False
            # Prefer targets in later layers so wires must traverse crossings
            candidates_g = [g for g in gates if g.layer >= 2] or gates
            for p in pins:
                for g in candidates_g:
                    conn = has_directed_path_bfs(netlist, p.id, g.id)
                    if conn == want_conn:
                        probe_source_id = p.id
                        probe_target_id = g.id
                        matched = True
                        break
                if matched:
                    break
            if not matched:
                continue

        elif archetype == "critical_input":
            crit = find_critical_inputs(netlist)
            if len(crit) != 1:
                continue

        elif archetype == "signal_depth":
            show_inputs = False
            pins = list(netlist.input_pins)
            rng.shuffle(pins)
            matched = False
            for p in pins:
                d = shortest_gate_depth(netlist, p.id, netlist.output_gate_id)
                depths = all_paths_gate_depths(netlist, p.id, netlist.output_gate_id)
                if d is not None and d >= 2 and (len(set(depths)) >= 2 or difficulty == "easy"):
                    probe_source_id = p.id
                    probe_target_id = netlist.output_gate_id
                    matched = True
                    break
            if not matched:
                continue

        answer, solver_trace = verify_and_solve_task(
            archetype, netlist, probe_source_id=probe_source_id, probe_target_id=probe_target_id
        )
        question, answer_type, choices = _format_question(
            archetype, netlist, probe_source_id=probe_source_id, probe_target_id=probe_target_id
        )
        style = RenderStyle(
            theme=chosen_theme,
            row_permutation_seed=0,
            wire_spacing_jitter=0.0,
            line_width=1.8,
            show_input_values=show_inputs,
            probe_source_id=probe_source_id,
            probe_target_id=probe_target_id,
        )
        img_path = os.path.join(images_dir, f"{task_id}.png")
        render_meta = render_schematic(netlist, style, img_path)

        return VisualTask(
            task_id=task_id,
            archetype=archetype,
            difficulty=difficulty,
            seed=seed,
            question=question,
            answer=answer,
            answer_type=answer_type,
            choices=choices,
            netlist=netlist,
            render_style=style,
            image_path=img_path,
            render_meta=render_meta,
            solver_trace=solver_trace,
        )

    raise RuntimeError(f"Failed to synthesize valid task for {archetype}/{difficulty} after 80 attempts")


def generate_dataset(
    count: int = 30,
    base_seed: int = 2026,
    output_dir: str = "outputs/dataset",
) -> List[VisualTask]:
    """Generate a balanced benchmark dataset across all 5 archetypes and 3 difficulty tiers."""
    images_dir = os.path.join(output_dir, "images")
    os.makedirs(images_dir, exist_ok=True)
    tiers: Tuple[DifficultyTier, ...] = ("easy", "medium", "hard")

    tasks: List[VisualTask] = []
    for idx in range(count):
        archetype = ALL_ARCHETYPES[idx % len(ALL_ARCHETYPES)]
        difficulty = tiers[(idx // len(ALL_ARCHETYPES)) % len(tiers)]
        task = generate_task(
            task_index=idx,
            archetype=archetype,
            difficulty=difficulty,
            base_seed=base_seed,
            images_dir=images_dir,
        )
        tasks.append(task)
    return tasks
