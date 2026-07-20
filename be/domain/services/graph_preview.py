from dataclasses import dataclass, field

from domain.entities.builder import ActionData, BuilderGraph, ConditionData, ExceptionData, TriggerData
from domain.services.graph_validator import ValidationResult, validate_graph
from domain.value_objects.builder import NodeType

_CYCLE_COMPLEXITY_PENALTY = 40


@dataclass(slots=True, frozen=True)
class ConditionSummary:
    field: str
    operator: str
    value: str


@dataclass(slots=True, frozen=True)
class ActionSummary:
    action_kind: str


@dataclass(slots=True, frozen=True)
class ExceptionSummary:
    reason: str


@dataclass(slots=True, frozen=True)
class GraphPreview:
    """A structured, human-readable summary of what a policy graph does —
    not a live traffic simulation (no DLP enforcement engine exists here)."""

    node_count: int
    edge_count: int
    counts_by_type: dict[str, int]
    trigger_channels: list[str]
    conditions: list[ConditionSummary]
    actions: list[ActionSummary]
    exceptions: list[ExceptionSummary]
    complexity_score: int
    is_valid: bool
    error_count: int
    warning_count: int = field(default=0)


def build_preview(graph: BuilderGraph, validation: ValidationResult | None = None) -> GraphPreview:
    result = validation or validate_graph(graph)

    counts_by_type: dict[str, int] = {t.value: 0 for t in NodeType}
    for node in graph.nodes:
        counts_by_type[node.type.value] += 1

    triggers = [n.data.channel for n in graph.nodes_of_type(NodeType.TRIGGER) if isinstance(n.data, TriggerData)]
    conditions = [
        ConditionSummary(field=n.data.field, operator=n.data.operator.value, value=n.data.value)
        for n in graph.nodes_of_type(NodeType.CONDITION)
        if isinstance(n.data, ConditionData)
    ]
    actions = [
        ActionSummary(action_kind=n.data.action_kind.value)
        for n in graph.nodes_of_type(NodeType.ACTION)
        if isinstance(n.data, ActionData)
    ]
    exceptions = [
        ExceptionSummary(reason=n.data.reason)
        for n in graph.nodes_of_type(NodeType.EXCEPTION)
        if isinstance(n.data, ExceptionData)
    ]

    has_cycle = any(i.code == "CYCLE_DETECTED" for i in result.errors)
    complexity_score = len(graph.nodes) * 3 + len(graph.edges) * 5
    if has_cycle:
        complexity_score += _CYCLE_COMPLEXITY_PENALTY

    return GraphPreview(
        node_count=len(graph.nodes),
        edge_count=len(graph.edges),
        counts_by_type=counts_by_type,
        trigger_channels=triggers,
        conditions=conditions,
        actions=actions,
        exceptions=exceptions,
        complexity_score=complexity_score,
        is_valid=result.is_valid,
        error_count=len(result.errors),
        warning_count=len(result.warnings),
    )
