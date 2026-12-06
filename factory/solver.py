"""Dual independent solvers for boolean netlists, faults, connectivity, and depth.

Two independent algorithms (recursive memoized AST evaluation vs. Kahn topological
iterative simulation; DFS vs. BFS/adjacency traversal) compute and cross-check every
reference answer to guarantee 100% deterministic, model-independent ground truth.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, List, Optional, Set, Tuple

from .schema import GateNode, GateType, Netlist, TaskArchetype


def eval_gate(gate_type: GateType, values: List[int]) -> int:
    """Evaluate a single boolean logic gate."""
    if gate_type == "BUF":
        if len(values) != 1:
            raise ValueError(f"BUF expects 1 input, got {len(values)}")
        return int(bool(values[0]))
    if gate_type == "NOT":
        if len(values) != 1:
            raise ValueError(f"NOT expects 1 input, got {len(values)}")
        return int(not bool(values[0]))
    if gate_type == "AND":
        return int(all(bool(v) for v in values))
    if gate_type == "NAND":
        return int(not all(bool(v) for v in values))
    if gate_type == "OR":
        return int(any(bool(v) for v in values))
    if gate_type == "NOR":
        return int(not any(bool(v) for v in values))
    if gate_type == "XOR":
        acc = 0
        for v in values:
            acc ^= int(bool(v))
        return acc
    raise ValueError(f"Unknown gate type: {gate_type}")


def solve_recursive(netlist: Netlist, apply_fault: bool = True) -> Tuple[int, Dict[str, int]]:
    """Solver A: Top-down recursive memoized AST evaluator."""
    input_map = {p.id: p.value for p in netlist.input_pins}
    gate_map: Dict[str, GateNode] = {g.id: g for g in netlist.gates}
    memo: Dict[str, int] = {}
    visiting: Set[str] = set()

    def _eval(node_id: str) -> int:
        if node_id in memo:
            return memo[node_id]
        if node_id in visiting:
            raise ValueError(f"Cycle detected at node {node_id}")
        if node_id in input_map:
            val = input_map[node_id]
        elif node_id in gate_map:
            visiting.add(node_id)
            gate = gate_map[node_id]
            in_vals = [_eval(src) for src in gate.inputs]
            val = eval_gate(gate.gate_type, in_vals)
            visiting.remove(node_id)
        else:
            raise KeyError(f"Unknown node id: {node_id}")

        if apply_fault and netlist.fault and netlist.fault.target_node_id == node_id:
            val = netlist.fault.stuck_at
        memo[node_id] = val
        return val

    for p in netlist.input_pins:
        _eval(p.id)
    for g in netlist.gates:
        _eval(g.id)

    out_val = _eval(netlist.output_gate_id)
    return out_val, memo


def solve_iterative_topological(
    netlist: Netlist, apply_fault: bool = True
) -> Tuple[int, Dict[str, int]]:
    """Solver B: Bottom-up Kahn topological sort iterative netlist simulator."""
    gate_map: Dict[str, GateNode] = {g.id: g for g in netlist.gates}
    values: Dict[str, int] = {}
    for p in netlist.input_pins:
        val = p.value
        if apply_fault and netlist.fault and netlist.fault.target_node_id == p.id:
            val = netlist.fault.stuck_at
        values[p.id] = val

    indegree: Dict[str, int] = {g.id: 0 for g in netlist.gates}
    dependents: Dict[str, List[str]] = {p.id: [] for p in netlist.input_pins}
    for g in netlist.gates:
        dependents.setdefault(g.id, [])
    for g in netlist.gates:
        for src in g.inputs:
            dependents.setdefault(src, []).append(g.id)
            if src in gate_map:
                indegree[g.id] += 1

    queue = deque([gid for gid, deg in indegree.items() if deg == 0])
    processed = 0
    while queue:
        gid = queue.popleft()
        processed += 1
        gate = gate_map[gid]
        in_vals = [values[src] for src in gate.inputs]
        val = eval_gate(gate.gate_type, in_vals)
        if apply_fault and netlist.fault and netlist.fault.target_node_id == gid:
            val = netlist.fault.stuck_at
        values[gid] = val
        for dep in dependents.get(gid, []):
            indegree[dep] -= 1
            if indegree[dep] == 0:
                queue.append(dep)

    if processed != len(netlist.gates):
        raise ValueError("Netlist is not a valid DAG")

    return values[netlist.output_gate_id], values


def _build_adj(netlist: Netlist) -> Dict[str, List[str]]:
    adj: Dict[str, List[str]] = {p.id: [] for p in netlist.input_pins}
    for g in netlist.gates:
        adj.setdefault(g.id, [])
    for g in netlist.gates:
        for src in g.inputs:
            adj.setdefault(src, []).append(g.id)
    return adj


def has_directed_path_bfs(netlist: Netlist, source_id: str, target_id: str) -> bool:
    """Path check A: Breadth-first traversal."""
    adj = _build_adj(netlist)
    visited: Set[str] = {source_id}
    q = deque([source_id])
    while q:
        curr = q.popleft()
        if curr == target_id:
            return True
        for nxt in adj.get(curr, []):
            if nxt not in visited:
                visited.add(nxt)
                q.append(nxt)
    return False


def has_directed_path_dfs(netlist: Netlist, source_id: str, target_id: str) -> bool:
    """Path check B: Recursive depth-first traversal."""
    adj = _build_adj(netlist)
    visited: Set[str] = set()

    def _dfs(node: str) -> bool:
        if node == target_id:
            return True
        visited.add(node)
        for nxt in adj.get(node, []):
            if nxt not in visited and _dfs(nxt):
                return True
        return False

    return _dfs(source_id)


def shortest_gate_depth(netlist: Netlist, source_id: str, target_id: str) -> Optional[int]:
    """Return shortest number of gates from source input pin to target gate (inclusive)."""
    adj = _build_adj(netlist)
    gate_ids = {g.id for g in netlist.gates}
    dist: Dict[str, int] = {source_id: 0}
    q = deque([source_id])
    while q:
        curr = q.popleft()
        if curr == target_id:
            return dist[curr]
        for nxt in adj.get(curr, []):
            step = 1 if nxt in gate_ids else 0
            cand = dist[curr] + step
            if nxt not in dist or cand < dist[nxt]:
                dist[nxt] = cand
                q.append(nxt)
    return None


def all_paths_gate_depths(netlist: Netlist, source_id: str, target_id: str) -> List[int]:
    """Independent DFS enumerator returning gate counts for all simple paths."""
    adj = _build_adj(netlist)
    gate_ids = {g.id for g in netlist.gates}
    depths: List[int] = []

    def _dfs(node: str, count: int) -> None:
        if node == target_id:
            depths.append(count)
            return
        for nxt in adj.get(node, []):
            _dfs(nxt, count + (1 if nxt in gate_ids else 0))

    _dfs(source_id, 0)
    return depths


def find_critical_inputs(netlist: Netlist) -> List[str]:
    """Return list of single input pins whose toggle flips the output state."""
    base_a, _ = solve_recursive(netlist, apply_fault=True)
    base_b, _ = solve_iterative_topological(netlist, apply_fault=True)
    assert base_a == base_b
    critical: List[str] = []
    for idx, pin in enumerate(netlist.input_pins):
        orig = pin.value
        pin.value = 1 - orig
        new_a, _ = solve_recursive(netlist, apply_fault=True)
        new_b, _ = solve_iterative_topological(netlist, apply_fault=True)
        assert new_a == new_b
        if new_a != base_a:
            critical.append(pin.id)
        pin.value = orig
    return critical


def verify_and_solve_task(
    archetype: TaskArchetype,
    netlist: Netlist,
    probe_source_id: Optional[str] = None,
    probe_target_id: Optional[str] = None,
) -> Tuple[str, Dict[str, Any]]:
    """Compute canonical answer using two independent algorithms and verify agreement."""
    out_clean_a, trace_clean_a = solve_recursive(netlist, apply_fault=False)
    out_clean_b, trace_clean_b = solve_iterative_topological(netlist, apply_fault=False)
    if out_clean_a != out_clean_b or trace_clean_a != trace_clean_b:
        raise AssertionError("Solver disagreement on clean netlist")

    out_fault_a, trace_fault_a = solve_recursive(netlist, apply_fault=True)
    out_fault_b, trace_fault_b = solve_iterative_topological(netlist, apply_fault=True)
    if out_fault_a != out_fault_b or trace_fault_a != trace_fault_b:
        raise AssertionError("Solver disagreement on faulted netlist")

    if archetype == "output_state":
        return str(out_clean_a), {
            "clean_output": out_clean_a,
            "node_values": trace_clean_a,
            "dual_solver_match": True,
        }

    if archetype == "fault_diagnosis":
        if netlist.fault is None:
            raise ValueError("fault_diagnosis requires netlist.fault")
        differs = out_fault_a != out_clean_a
        return ("YES" if differs else "NO"), {
            "clean_output": out_clean_a,
            "fault_output": out_fault_a,
            "fault": {
                "target": netlist.fault.target_node_id,
                "stuck_at": netlist.fault.stuck_at,
            },
            "node_values_clean": trace_clean_a,
            "node_values_fault": trace_fault_a,
            "dual_solver_match": True,
        }

    if archetype == "connectivity_trace":
        if not probe_source_id or not probe_target_id:
            raise ValueError("connectivity_trace requires probe_source_id and probe_target_id")
        bfs_res = has_directed_path_bfs(netlist, probe_source_id, probe_target_id)
        dfs_res = has_directed_path_dfs(netlist, probe_source_id, probe_target_id)
        if bfs_res != dfs_res:
            raise AssertionError("Path solver disagreement (BFS vs DFS)")
        return ("YES" if bfs_res else "NO"), {
            "source": probe_source_id,
            "target": probe_target_id,
            "connected": bfs_res,
            "dual_solver_match": True,
        }

    if archetype == "critical_input":
        crit = find_critical_inputs(netlist)
        if len(crit) != 1:
            raise ValueError(f"Expected exactly 1 critical input, found {crit}")
        return crit[0], {
            "clean_output": out_clean_a,
            "critical_inputs": crit,
            "node_values": trace_clean_a,
            "dual_solver_match": True,
        }

    if archetype == "signal_depth":
        if not probe_source_id:
            raise ValueError("signal_depth requires probe_source_id")
        target = probe_target_id or netlist.output_gate_id
        min_bfs = shortest_gate_depth(netlist, probe_source_id, target)
        all_dfs = all_paths_gate_depths(netlist, probe_source_id, target)
        if min_bfs is None or not all_dfs or min_bfs != min(all_dfs):
            raise AssertionError(
                f"Depth solver mismatch or disconnected: bfs={min_bfs}, dfs={all_dfs}"
            )
        return str(min_bfs), {
            "source": probe_source_id,
            "target": target,
            "shortest_gate_depth": min_bfs,
            "all_path_depths": sorted(all_dfs),
            "dual_solver_match": True,
        }

    raise ValueError(f"Unknown archetype: {archetype}")
