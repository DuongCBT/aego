from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from domain.value_objects.builder import (
    ActionKind,
    ConditionDataType,
    ConditionOperator,
    NodeType,
    OperatorKind,
)


@dataclass(slots=True, frozen=True)
class Position:
    x: float
    y: float


@dataclass(slots=True, frozen=True)
class Viewport:
    x: float = 0.0
    y: float = 0.0
    zoom: float = 1.0


# -- Per-node-type data payloads (React Flow's node.data) --------------------


@dataclass(slots=True)
class TriggerData:
    channel: str


@dataclass(slots=True)
class ConditionData:
    field: str
    operator: ConditionOperator
    value: str
    data_type: ConditionDataType


@dataclass(slots=True)
class OperatorData:
    operator_kind: OperatorKind


@dataclass(slots=True)
class ActionData:
    action_kind: ActionKind
    configuration: dict[str, Any] = field(default_factory=dict)
    # Lower number = higher priority. Used to order fired actions and to
    # explain conflict-detection results (domain/services/conflict_detector.py).
    priority: int = 100


@dataclass(slots=True)
class ExceptionData:
    """Shares Condition's matching shape: an Exception is itself evaluated
    against the event (does ITS OWN criteria match?), and when it does, it
    flips the result of the condition named by overrides_condition_id
    (docs/03-domain: 'Exception... overrides Conditions')."""

    field: str
    operator: ConditionOperator
    value: str
    data_type: ConditionDataType
    reason: str
    overrides_condition_id: str | None = None


NodeData = TriggerData | ConditionData | OperatorData | ActionData | ExceptionData

_DATA_TYPE_BY_NODE_TYPE: dict[NodeType, type] = {
    NodeType.TRIGGER: TriggerData,
    NodeType.CONDITION: ConditionData,
    NodeType.OPERATOR: OperatorData,
    NodeType.ACTION: ActionData,
    NodeType.EXCEPTION: ExceptionData,
}


@dataclass(slots=True)
class BuilderNode:
    id: str
    type: NodeType
    position: Position
    name: str
    data: NodeData

    def __post_init__(self) -> None:
        expected = _DATA_TYPE_BY_NODE_TYPE[self.type]
        if not isinstance(self.data, expected):
            raise TypeError(
                f"Node '{self.id}' has type={self.type} but data is "
                f"{type(self.data).__name__}, expected {expected.__name__}"
            )


@dataclass(slots=True)
class BuilderEdge:
    id: str
    source: str
    target: str
    source_handle: str | None = None
    target_handle: str | None = None


@dataclass(slots=True)
class BuilderGraph:
    """The Builder canvas for one PolicyVersion. React-Flow-shaped
    (nodes/edges/viewport); stored as builder_documents in MongoDB
    (docs/05-database/06-mongodb-schema.md)."""

    policy_version_id: str
    nodes: list[BuilderNode] = field(default_factory=list)
    edges: list[BuilderEdge] = field(default_factory=list)
    viewport: Viewport = field(default_factory=Viewport)
    schema_version: int = 1
    document_id: str | None = None
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def node_by_id(self, node_id: str) -> BuilderNode | None:
        return next((n for n in self.nodes if n.id == node_id), None)

    def nodes_of_type(self, node_type: NodeType) -> list[BuilderNode]:
        return [n for n in self.nodes if n.type == node_type]
