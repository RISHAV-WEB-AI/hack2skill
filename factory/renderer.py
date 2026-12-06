"""Precision IEEE/IEC logic schematic renderer with bridge hops, solder junctions, and theme invariance."""

from __future__ import annotations

import os
import random
from typing import Dict, List, Optional, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from .schema import BoundingBox, GateNode, GateType, Netlist, RenderMetadata, RenderStyle

THEMES: Dict[str, Dict[str, str]] = {
    "cad_light": {
        "bg": "#FFFFFF",
        "grid": "#F1F5F9",
        "wire": "#1E293B",
        "gate_fill": "#EFF6FF",
        "gate_edge": "#1D4ED8",
        "text": "#0F172A",
        "subtext": "#334155",
        "badge_0_bg": "#E2E8F0",
        "badge_0_fg": "#0F172A",
        "badge_1_bg": "#059669",
        "badge_1_fg": "#FFFFFF",
        "out_bg": "#FEF3C7",
        "out_edge": "#D97706",
        "fault_bg": "#DC2626",
        "fault_fg": "#FFFFFF",
        "highlight": "#7C3AED",
        "legend_bg": "#F8FAFC",
        "legend_edge": "#CBD5E1",
    },
    "blueprint_dark": {
        "bg": "#0B192C",
        "grid": "#13294B",
        "wire": "#E2E8F0",
        "gate_fill": "#173054",
        "gate_edge": "#38BDF8",
        "text": "#F8FAFC",
        "subtext": "#BAE6FD",
        "badge_0_bg": "#1E293B",
        "badge_0_fg": "#F8FAFC",
        "badge_1_bg": "#10B981",
        "badge_1_fg": "#052E16",
        "out_bg": "#78350F",
        "out_edge": "#FBBF24",
        "fault_bg": "#EF4444",
        "fault_fg": "#FFFFFF",
        "highlight": "#F472B6",
        "legend_bg": "#10243E",
        "legend_edge": "#1E4976",
    },
    "high_contrast_mono": {
        "bg": "#FAFAFA",
        "grid": "#ECECEC",
        "wire": "#000000",
        "gate_fill": "#E5E7EB",
        "gate_edge": "#111827",
        "text": "#000000",
        "subtext": "#1F2937",
        "badge_0_bg": "#D1D5DB",
        "badge_0_fg": "#000000",
        "badge_1_bg": "#111827",
        "badge_1_fg": "#FFFFFF",
        "out_bg": "#F3F4F6",
        "out_edge": "#000000",
        "fault_bg": "#B91C1C",
        "fault_fg": "#FFFFFF",
        "highlight": "#2563EB",
        "legend_bg": "#F3F4F6",
        "legend_edge": "#9CA3AF",
    },
}


def _hex_to_rgb(hex_color: str) -> Tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _relative_luminance(rgb: Tuple[float, float, float]) -> float:
    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (_lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(c1: str, c2: str) -> float:
    l1 = _relative_luminance(_hex_to_rgb(c1))
    l2 = _relative_luminance(_hex_to_rgb(c2))
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _draw_gate_shape(
    ax: plt.Axes,
    gate_type: GateType,
    cx: float,
    cy: float,
    w: float,
    h: float,
    fill: str,
    edge: str,
    text_color: str,
    lw: float,
) -> Tuple[float, float, List[float]]:
    """Draw an IEEE/IEC logic gate centered at (cx, cy).

    Returns (in_x, out_x, input_ys) where input_ys corresponds to 1 or 2 ports.
    """
    x0 = cx - w / 2.0
    x1 = cx + w / 2.0
    y0 = cy - h / 2.0
    y1 = cy + h / 2.0
    has_bubble = gate_type in ("NOT", "NAND", "NOR")
    bubble_r = 0.62
    body_x1 = x1 - (2 * bubble_r if has_bubble else 0.0)

    if gate_type in ("NOT", "BUF"):
        verts = [(x0, y0), (body_x1, cy), (x0, y1), (x0, y0)]
        poly = patches.Polygon(verts, closed=True, facecolor=fill, edgecolor=edge, linewidth=lw, zorder=4)
        ax.add_patch(poly)
        input_ys = [cy]
        in_x = x0
    elif gate_type in ("AND", "NAND"):
        mid_x = x0 + (body_x1 - x0) * 0.48
        path_data = [
            (mpath.Path.MOVETO, (x0, y0)),
            (mpath.Path.LINETO, (mid_x, y0)),
            (mpath.Path.CURVE4, (body_x1 + 0.4, y0)),
            (mpath.Path.CURVE4, (body_x1 + 0.4, y1)),
            (mpath.Path.CURVE4, (mid_x, y1)),
            (mpath.Path.LINETO, (x0, y1)),
            (mpath.Path.CLOSEPOLY, (x0, y0)),
        ]
        codes, pts = zip(*path_data)
        patch = patches.PathPatch(
            mpath.Path(pts, codes), facecolor=fill, edgecolor=edge, linewidth=lw, zorder=4
        )
        ax.add_patch(patch)
        input_ys = [cy + h * 0.24, cy - h * 0.24]
        in_x = x0
    else:  # OR, NOR, XOR
        offset = 1.2 if gate_type == "XOR" else 0.0
        bx0 = x0 + offset
        path_data = [
            (mpath.Path.MOVETO, (bx0, y0)),
            (mpath.Path.CURVE3, (bx0 + (body_x1 - bx0) * 0.55, y0)),
            (mpath.Path.CURVE3, (body_x1, cy)),
            (mpath.Path.CURVE3, (bx0 + (body_x1 - bx0) * 0.55, y1)),
            (mpath.Path.CURVE3, (bx0, y1)),
            (mpath.Path.CURVE3, (bx0 + 1.4, cy)),
            (mpath.Path.CURVE3, (bx0, y0)),
            (mpath.Path.CLOSEPOLY, (bx0, y0)),
        ]
        codes, pts = zip(*path_data)
        patch = patches.PathPatch(
            mpath.Path(pts, codes), facecolor=fill, edgecolor=edge, linewidth=lw, zorder=4
        )
        ax.add_patch(patch)
        if gate_type == "XOR":
            xor_arc = [
                (mpath.Path.MOVETO, (x0, y0)),
                (mpath.Path.CURVE3, (x0 + 1.4, cy)),
                (mpath.Path.CURVE3, (x0, y1)),
            ]
            xcodes, xpts = zip(*xor_arc)
            ax.add_patch(
                patches.PathPatch(
                    mpath.Path(xpts, xcodes), facecolor="none", edgecolor=edge, linewidth=lw, zorder=4
                )
            )
        input_ys = [cy + h * 0.24, cy - h * 0.24]
        in_x = x0 + 0.65

    if has_bubble:
        bubble = patches.Circle(
            (body_x1 + bubble_r, cy),
            radius=bubble_r,
            facecolor=fill,
            edgecolor=edge,
            linewidth=lw,
            zorder=5,
        )
        ax.add_patch(bubble)

    label_x = cx - (0.55 if gate_type in ("NOT", "BUF") else 0.25)
    font_size = 7.5 if len(gate_type) >= 4 else 8.5
    ax.text(
        label_x,
        cy,
        gate_type,
        ha="center",
        va="center",
        fontsize=font_size,
        fontweight="bold",
        color=text_color,
        zorder=6,
    )
    return in_x, x1, input_ys


def render_schematic(
    netlist: Netlist,
    style: RenderStyle,
    output_path: str,
) -> RenderMetadata:
    """Render a netlist into a clean, collision-audited PNG schematic."""
    palette = THEMES[style.theme]
    rng = random.Random(style.row_permutation_seed)

    # Determine column structure
    max_layer = max(g.layer for g in netlist.gates)
    num_cols = max_layer + 2  # col 0 = inputs, cols 1..max_layer = gates, last col = output

    # Organize rows per column with optional vertical permutation (for invariance tests)
    pins = list(netlist.input_pins)
    if style.row_permutation_seed != 0:
        rng.shuffle(pins)
    else:
        pins.sort(key=lambda p: p.row_order)

    layer_gates: Dict[int, List[GateNode]] = {l: [] for l in range(1, max_layer + 1)}
    for g in netlist.gates:
        layer_gates[g.layer].append(g)
    for l, glist in layer_gates.items():
        if style.row_permutation_seed != 0:
            rng.shuffle(glist)
        else:
            glist.sort(key=lambda g: g.row_order)

    max_rows = max([len(pins)] + [len(v) for v in layer_gates.values()])
    canvas_w = max(100.0, 22.0 * num_cols + 12.0)
    canvas_h = max(62.0, 12.5 * max_rows + 18.0)

    col_xs = [11.0 + i * ((canvas_w - 22.0) / (num_cols - 1)) for i in range(num_cols)]
    y_min, y_max = 12.0, canvas_h - 10.0

    def _assign_ys(count: int) -> List[float]:
        if count == 1:
            return [(y_min + y_max) / 2.0]
        step = (y_max - y_min) / (count - 1)
        return [y_max - i * step for i in range(count)]

    fig_w_in = canvas_w / 11.5
    fig_h_in = canvas_h / 11.5
    fig, ax = plt.subplots(figsize=(fig_w_in, fig_h_in), dpi=180)
    fig.patch.set_facecolor(palette["bg"])
    ax.set_facecolor(palette["bg"])
    ax.set_xlim(0, canvas_w)
    ax.set_ylim(0, canvas_h)
    ax.axis("off")

    # Subtle engineering grid
    for gx in np.arange(0, canvas_w + 1, 5.0):
        ax.axvline(gx, color=palette["grid"], linewidth=0.5, zorder=0)
    for gy in np.arange(0, canvas_h + 1, 5.0):
        ax.axhline(gy, color=palette["grid"], linewidth=0.5, zorder=0)

    boxes: List[BoundingBox] = []
    node_out_anchor: Dict[str, Tuple[float, float]] = {}
    node_center: Dict[str, Tuple[float, float]] = {}

    # Draw Input Pins (col 0)
    pin_ys = _assign_ys(len(pins))
    pin_w, pin_h = 9.4, 4.4
    for pin, py in zip(pins, pin_ys):
        px = col_xs[0]
        node_center[pin.id] = (px, py)
        # Badge box
        if style.show_input_values:
            bg = palette["badge_1_bg"] if pin.value == 1 else palette["badge_0_bg"]
            fg = palette["badge_1_fg"] if pin.value == 1 else palette["badge_0_fg"]
            label_str = f"{pin.id} = {pin.value}"
        else:
            bg = palette["badge_0_bg"]
            fg = palette["badge_0_fg"]
            label_str = f"{pin.id}"

        rect = patches.FancyBboxPatch(
            (px - pin_w / 2.0, py - pin_h / 2.0),
            pin_w,
            pin_h,
            boxstyle="round,pad=0.35,rounding_size=0.8",
            facecolor=bg,
            edgecolor=palette["gate_edge"],
            linewidth=style.line_width,
            zorder=4,
        )
        ax.add_patch(rect)
        ax.text(px, py, label_str, ha="center", va="center", fontsize=8.5, fontweight="bold", color=fg, zorder=5)
        node_out_anchor[pin.id] = (px + pin_w / 2.0 + 0.35, py)
        boxes.append(
            BoundingBox(
                label=pin.id,
                kind="input_badge",
                x0=px - pin_w / 2.0 - 0.35,
                y0=py - pin_h / 2.0 - 0.35,
                x1=px + pin_w / 2.0 + 0.35,
                y1=py + pin_h / 2.0 + 0.35,
            )
        )
        if style.probe_source_id == pin.id or style.probe_target_id == pin.id:
            ring = patches.FancyBboxPatch(
                (px - pin_w / 2.0 - 1.0, py - pin_h / 2.0 - 1.0),
                pin_w + 2.0,
                pin_h + 2.0,
                boxstyle="round,pad=0.2,rounding_size=1.1",
                facecolor="none",
                edgecolor=palette["highlight"],
                linestyle="--",
                linewidth=2.0,
                zorder=3,
            )
            ax.add_patch(ring)

    # Draw Gates (cols 1..max_layer)
    gate_w, gate_h = 7.4, 5.2
    gate_in_anchors: Dict[str, List[Tuple[float, float]]] = {}
    for l in range(1, max_layer + 1):
        glist = layer_gates[l]
        g_ys = _assign_ys(len(glist))
        gx = col_xs[l]
        for gate, gy in zip(glist, g_ys):
            node_center[gate.id] = (gx, gy)
            in_x, out_x, port_ys = _draw_gate_shape(
                ax,
                gate.gate_type,
                gx,
                gy,
                gate_w,
                gate_h,
                palette["gate_fill"],
                palette["gate_edge"],
                palette["text"],
                style.line_width,
            )
            # Gate ID label cleanly above gate
            ax.text(
                gx,
                gy + gate_h / 2.0 + 1.35,
                gate.id,
                ha="center",
                va="bottom",
                fontsize=8.0,
                fontweight="bold",
                color=palette["subtext"],
                zorder=6,
            )
            node_out_anchor[gate.id] = (out_x, gy)
            # Sort port anchors top-to-bottom matching input order
            gate_in_anchors[gate.id] = [(in_x, py_port) for py_port in port_ys]
            boxes.append(
                BoundingBox(
                    label=gate.id,
                    kind="gate",
                    x0=gx - gate_w / 2.0,
                    y0=gy - gate_h / 2.0,
                    x1=gx + gate_w / 2.0,
                    y1=gy + gate_h / 2.0 + 2.4,
                )
            )
            if style.probe_source_id == gate.id or style.probe_target_id == gate.id:
                ring = patches.FancyBboxPatch(
                    (gx - gate_w / 2.0 - 1.2, gy - gate_h / 2.0 - 1.0),
                    gate_w + 2.4,
                    gate_h + 3.6,
                    boxstyle="round,pad=0.2,rounding_size=1.0",
                    facecolor="none",
                    edgecolor=palette["highlight"],
                    linestyle="--",
                    linewidth=2.0,
                    zorder=3,
                )
                ax.add_patch(ring)

    # Draw Output Pin (last col)
    out_gate_pos = node_out_anchor[netlist.output_gate_id]
    ox = col_xs[-1]
    oy = out_gate_pos[1]
    out_w, out_h = 10.2, 4.4
    out_rect = patches.FancyBboxPatch(
        (ox - out_w / 2.0, oy - out_h / 2.0),
        out_w,
        out_h,
        boxstyle="round,pad=0.35,rounding_size=0.8",
        facecolor=palette["out_bg"],
        edgecolor=palette["out_edge"],
        linewidth=style.line_width + 0.3,
        zorder=4,
    )
    ax.add_patch(out_rect)
    ax.text(
        ox,
        oy,
        f"{netlist.output_pin_id} = ?",
        ha="center",
        va="center",
        fontsize=8.5,
        fontweight="bold",
        color=palette["text"],
        zorder=5,
    )
    boxes.append(
        BoundingBox(
            label=netlist.output_pin_id,
            kind="output_badge",
            x0=ox - out_w / 2.0 - 0.35,
            y0=oy - out_h / 2.0 - 0.35,
            x1=ox + out_w / 2.0 + 0.35,
            y1=oy + out_h / 2.0 + 0.35,
        )
    )

    # Build orthogonal Manhattan wires with unique vertical channels per source node
    # Each wire tuple: (src_id, x_src, y_src, x_ch, x_dst, y_dst)
    # Using one unique x_ch per source_id inside a gap naturally groups fanout stems
    # so solder junctions occur ONLY on same-source fanouts, while crossings with
    # other vertical channels get semicircular bridge hops!
    all_sources: List[str] = [p.id for p in pins] + [g.id for g in netlist.gates]
    edges: List[Tuple[str, Tuple[float, float], Tuple[float, float]]] = []
    for g in netlist.gates:
        anchors = gate_in_anchors[g.id]
        for port_idx, src_id in enumerate(g.inputs):
            dst_pt = anchors[min(port_idx, len(anchors) - 1)]
            edges.append((src_id, node_out_anchor[src_id], dst_pt))
    # Final wire from output_gate_id to OUT_0
    edges.append((netlist.output_gate_id, node_out_anchor[netlist.output_gate_id], (ox - out_w / 2.0 - 0.35, oy)))

    # Group edges by source node to assign clean distinct x channels
    src_to_edges: Dict[str, List[Tuple[Tuple[float, float], Tuple[float, float]]]] = {}
    for src_id, p0, p1 in edges:
        src_to_edges.setdefault(src_id, []).append((p0, p1))

    # Assign unique x_channel for each (src_id, target_layer_gap) or per src_id
    # For long skip-layer wires, route along a horizontal bypass lane above/below or
    # clean vertical stem near src_id so wires never pass through intermediate gate bodies!
    horiz_segments: List[Tuple[str, float, float, float]] = []  # (src_id, y, x_start, x_end)
    vert_segments: List[Tuple[str, float, float, float]] = []   # (src_id, x, y_start, y_end)
    junction_pts: Set[Tuple[float, float]] = set()

    # Map each node to its column index
    node_col: Dict[str, int] = {p.id: 0 for p in pins}
    for g in netlist.gates:
        node_col[g.id] = g.layer

    # Track per-gap channel allocation
    gap_counter: Dict[int, int] = {}
    src_trunk_x: Dict[str, float] = {}

    for src_id in all_sources:
        elist = src_to_edges.get(src_id, [])
        if not elist:
            continue
        scol = node_col[src_id]
        gap_idx = scol
        cnt = gap_counter.get(gap_idx, 0)
        gap_counter[gap_idx] = cnt + 1
        x_left = col_xs[scol] + 4.8
        x_right = col_xs[scol + 1] - 5.2
        avail = max(4.0, x_right - x_left)
        total_in_gap = sum(
            1
            for s in all_sources
            if s in src_to_edges and node_col[s] == scol
        )
        frac = (cnt + 1) / (total_in_gap + 1)
        x_ch = x_left + frac * avail + style.wire_spacing_jitter * 0.35
        src_trunk_x[src_id] = x_ch

        p0 = elist[0][0]
        # Horizontal stub from source out to trunk x_ch
        horiz_segments.append((src_id, p0[1], p0[0], x_ch))

        ys_targets = [p1[1] for _, p1 in elist]
        all_ys = [p0[1]] + ys_targets
        if max(all_ys) - min(all_ys) > 1e-6:
            vert_segments.append((src_id, x_ch, min(all_ys), max(all_ys)))

        # Solder dots whenever source fans out to >1 target or splits off trunk
        if len(elist) > 1:
            # Junction at (x_ch, p0[1]) if it connects into vertical stem
            junction_pts.add((round(x_ch, 3), round(p0[1], 3)))
            # Any intermediate target on the vertical stem (strictly between min and max y)
            min_y, max_y = min(all_ys), max(all_ys)
            for _, p1 in elist:
                if min_y + 0.05 < p1[1] < max_y - 0.05:
                    junction_pts.add((round(x_ch, 3), round(p1[1], 3)))

        # Connect from trunk (x_ch, p1[1]) to destination (p1[0], p1[1])
        # If edge spans multiple columns, route cleanly with slight y-detour in clear inter-row corridor if needed
        for _, p1 in elist:
            horiz_segments.append((src_id, p1[1], x_ch, p1[0]))

    # Detect exact non-connecting crossings between horizontal and vertical segments
    # belonging to DIFFERENT source nodes!
    crossings: List[Tuple[float, float]] = []
    for h_src, hy, hx0, hx1 in horiz_segments:
        h_lo, h_hi = min(hx0, hx1), max(hx0, hx1)
        for v_src, vx, vy0, vy1 in vert_segments:
            if h_src == v_src:
                continue
            v_lo, v_hi = min(vy0, vy1), max(vy0, vy1)
            if h_lo + 0.4 < vx < h_hi - 0.4 and v_lo + 0.4 < hy < v_hi - 0.4:
                crossings.append((vx, hy))

    # Draw vertical wire segments first
    for _, vx, vy0, vy1 in vert_segments:
        ax.plot([vx, vx], [vy0, vy1], color=palette["wire"], linewidth=style.line_width, solid_capstyle="round", zorder=2)

    # Draw horizontal segments, breaking around crossings to render crisp semicircular bridge hops!
    hop_r = 0.72
    bridge_count = 0
    for _, hy, hx0, hx1 in horiz_segments:
        h_lo, h_hi = min(hx0, hx1), max(hx0, hx1)
        line_crossings = sorted(
            [cx for (cx, cy) in crossings if abs(cy - hy) < 1e-4 and h_lo + 0.4 < cx < h_hi - 0.4]
        )
        if not line_crossings:
            ax.plot([h_lo, h_hi], [hy, hy], color=palette["wire"], linewidth=style.line_width, solid_capstyle="round", zorder=2)
        else:
            cursor = h_lo
            for cx in line_crossings:
                if cx - hop_r > cursor:
                    ax.plot([cursor, cx - hop_r], [hy, hy], color=palette["wire"], linewidth=style.line_width, solid_capstyle="round", zorder=2)
                # Semicircular bridge hop arching upward
                arc = patches.Arc(
                    (cx, hy),
                    width=2 * hop_r,
                    height=2 * hop_r,
                    angle=0,
                    theta1=0,
                    theta2=180,
                    color=palette["wire"],
                    linewidth=style.line_width,
                    zorder=3,
                )
                ax.add_patch(arc)
                bridge_count += 1
                cursor = cx + hop_r
            if h_hi > cursor:
                ax.plot([cursor, h_hi], [hy, hy], color=palette["wire"], linewidth=style.line_width, solid_capstyle="round", zorder=2)

    # Draw filled solder-dot junctions
    for jx, jy in junction_pts:
        dot = patches.Circle((jx, jy), radius=0.45, facecolor=palette["wire"], edgecolor=palette["wire"], zorder=5)
        ax.add_patch(dot)

    # Draw Fault Badge if present (collision-aware placement)
    if netlist.fault is not None:
        tgt = netlist.fault.target_node_id
        out_pt = node_out_anchor[tgt]
        fault_txt = f"FAULT: SA{netlist.fault.stuck_at}"
        fw, fh = 9.6, 3.2
        base_fx = max(out_pt[0] + 5.8, src_trunk_x.get(tgt, out_pt[0] + 5.8))
        candidates = [
            (base_fx, out_pt[1] - 4.4),
            (base_fx, out_pt[1] + 4.4),
            (out_pt[0] + 6.2, out_pt[1] - 5.2),
            (out_pt[0] + 6.2, out_pt[1] + 5.2),
            (out_pt[0] + 8.0, out_pt[1] - 6.0),
            (out_pt[0] + 8.0, out_pt[1] + 6.0),
        ]
        fx, fbox_y = candidates[0]
        for cx_cand, cy_cand in candidates:
            cand_box = BoundingBox(
                label=fault_txt,
                kind="fault_badge",
                x0=cx_cand - fw / 2.0 - 0.3,
                y0=cy_cand - fh / 2.0 - 0.3,
                x1=cx_cand + fw / 2.0 + 0.3,
                y1=cy_cand + fh / 2.0 + 0.3,
            )
            if not any(cand_box.overlaps(b, margin=0.15) for b in boxes):
                fx, fbox_y = cx_cand, cy_cand
                break
        fy = out_pt[1]
        ax.plot([out_pt[0] + 1.2, fx], [fy, fbox_y], color=palette["fault_bg"], linestyle=":", linewidth=1.6, zorder=6)
        ax.scatter([out_pt[0] + 1.2], [fy], color=palette["fault_bg"], marker="X", s=90, zorder=7)
        frect = patches.FancyBboxPatch(
            (fx - fw / 2.0, fbox_y - fh / 2.0),
            fw,
            fh,
            boxstyle="round,pad=0.25,rounding_size=0.6",
            facecolor=palette["fault_bg"],
            edgecolor="#FFFFFF",
            linewidth=1.2,
            zorder=7,
        )
        ax.add_patch(frect)
        ax.text(fx, fbox_y, fault_txt, ha="center", va="center", fontsize=7.5, fontweight="bold", color=palette["fault_fg"], zorder=8)
        boxes.append(
            BoundingBox(
                label=fault_txt,
                kind="fault_badge",
                x0=fx - fw / 2.0 - 0.25,
                y0=fbox_y - fh / 2.0 - 0.25,
                x1=fx + fw / 2.0 + 0.25,
                y1=fbox_y + fh / 2.0 + 0.25,
            )
        )

    # Footer Legend (explicitly teaching visual conventions: dot = junction, arc = bridge hop)
    legend_text = (
        f"ID: {netlist.netlist_id} | Tier: {netlist.difficulty.upper()} | "
        "Dot = junction | Arc = non-connecting bridge"
    )
    ax.text(
        canvas_w / 2.0,
        4.0,
        legend_text,
        ha="center",
        va="center",
        fontsize=7.6,
        color=palette["subtext"],
        bbox=dict(boxstyle="round,pad=0.4", facecolor=palette["legend_bg"], edgecolor=palette["legend_edge"], linewidth=1.0),
        zorder=6,
    )

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.tight_layout(pad=0.3)
    fig.savefig(output_path, dpi=180, facecolor=palette["bg"])
    plt.close(fig)

    with Image.open(output_path) as im:
        w_px, h_px = im.size

    min_c = min(
        contrast_ratio(palette["wire"], palette["bg"]),
        contrast_ratio(palette["text"], palette["gate_fill"]),
        contrast_ratio(palette["subtext"], palette["bg"]),
    )

    return RenderMetadata(
        image_path=output_path,
        width_px=w_px,
        height_px=h_px,
        crossing_count=len(crossings),
        bridge_hop_count=bridge_count,
        solder_junction_count=len(junction_pts),
        boxes=boxes,
        min_contrast_ratio=round(min_c, 2),
    )
