"""Typed data schemas for netlists, schematics, tasks, and validation reports."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Literal, Optional, Tuple

GateType = Literal["AND", "OR", "NAND", "NOR", "XOR", "NOT", "BUF"]
TaskArchetype = Literal[
    "output_state",
    "fault_diagnosis",
    "connectivity_trace",
    "critical_input",
    "signal_depth",
]
DifficultyTier = Literal["easy", "medium", "hard"]
VisualTheme = Literal["cad_light", "blueprint_dark", "high_contrast_mono"]


@dataclass
class InputPin:
    id: str
    value: int  # 0 or 1
    row_order: int = 0


@dataclass
class GateNode:
    id: str
    gate_type: GateType
    inputs: List[str]  # Node IDs (either InputPin.id or GateNode.id)
    layer: int
    row_order: int = 0


@dataclass
class FaultSpec:
    target_node_id: str
    stuck_at: int  # 0 or 1


@dataclass
class Netlist:
    netlist_id: str
    seed: int
    difficulty: DifficultyTier
    input_pins: List[InputPin]
    gates: List[GateNode]
    output_gate_id: str
    output_pin_id: str = "OUT_0"
    fault: Optional[FaultSpec] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Netlist":
        return cls(
            netlist_id=data["netlist_id"],
            seed=data["seed"],
            difficulty=data["difficulty"],
            input_pins=[InputPin(**p) for p in data["input_pins"]],
            gates=[GateNode(**g) for g in data["gates"]],
            output_gate_id=data["output_gate_id"],
            output_pin_id=data.get("output_pin_id", "OUT_0"),
            fault=FaultSpec(**data["fault"]) if data.get("fault") else None,
        )


@dataclass
class RenderStyle:
    theme: VisualTheme = "cad_light"
    row_permutation_seed: int = 0
    wire_spacing_jitter: float = 0.0
    line_width: float = 1.8
    show_input_values: bool = True
    highlight_nodes: List[str] = field(default_factory=list)
    probe_source_id: Optional[str] = None
    probe_target_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class BoundingBox:
    label: str
    kind: str  # "gate", "input_badge", "output_badge", "fault_badge", "label"
    x0: float
    y0: float
    x1: float
    y1: float

    def overlaps(self, other: "BoundingBox", margin: float = 0.25) -> bool:
        return not (
            self.x1 + margin <= other.x0
            or other.x1 + margin <= self.x0
            or self.y1 + margin <= other.y0
            or other.y1 + margin <= self.y0
        )


@dataclass
class RenderMetadata:
    image_path: str
    width_px: int
    height_px: int
    crossing_count: int
    bridge_hop_count: int
    solder_junction_count: int
    boxes: List[BoundingBox]
    min_contrast_ratio: float

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


@dataclass
class VisualTask:
    task_id: str
    archetype: TaskArchetype
    difficulty: DifficultyTier
    seed: int
    question: str
    answer: str
    answer_type: Literal["binary", "yes_no", "pin_label", "integer"]
    choices: List[str]
    netlist: Netlist
    render_style: RenderStyle
    image_path: str
    render_meta: Optional[RenderMetadata] = None
    solver_trace: Dict[str, Any] = field(default_factory=dict)
    counterfactual_pair: Optional[Dict[str, Any]] = None
    invariance_pair: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
