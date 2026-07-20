from collections import defaultdict
from dataclasses import dataclass
from typing import Literal

from domain.entities.builder import BuilderGraph, ExceptionData, OperatorData
from domain.value_objects.builder import NodeType, OperatorKind

Severity = Literal["ERROR", "WARNING"]


@dataclass(slots=True, frozen=True)
class ValidationIssue:
    code: str
    message: str
    severity: Severity
    node_id: str | None = None


@dataclass(slots=True, frozen=True)
class ValidationResult:
    issues: list[ValidationIssue]

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "ERROR"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "WARNING"]

    @property
    def is_valid(self) -> bool:
        """Warnings never block saving — only ERROR-severity issues do."""
        return not self.errors


def validate_graph(graph: BuilderGraph) -> ValidationResult:
    """Structural validation only (docs/02-requirements: 'Builder rejects
    disconnected nodes, invalid links, circular graphs, missing actions,
    missing conditions'). Never touches storage."""
    issues: list[ValidationIssue] = []

    node_ids = [n.id for n in graph.nodes]
    node_id_set = set(node_ids)
    for node_id in node_ids:
        if node_ids.count(node_id) > 1:
            issues.append(
                ValidationIssue(
                    "DUPLICATE_NODE_ID", f"Node id '{node_id}' is used more than once",
                    "ERROR", node_id,
                )
            )
    edge_ids = [e.id for e in graph.edges]
    for edge_id in edge_ids:
        if edge_ids.count(edge_id) > 1:
            issues.append(
                ValidationIssue(
                    "DUPLICATE_EDGE_ID", f"Edge id '{edge_id}' is used more than once", "ERROR"
                )
            )

    incoming: dict[str, int] = defaultdict(int)
    outgoing: dict[str, int] = defaultdict(int)
    adjacency: dict[str, list[str]] = defaultdict(list)

    for edge in graph.edges:
        if edge.source not in node_id_set:
            issues.append(
                ValidationIssue(
                    "EDGE_REFERENCES_UNKNOWN_NODE",
                    f"Edge '{edge.id}' source '{edge.source}' does not exist",
                    "ERROR",
                )
            )
        if edge.target not in node_id_set:
            issues.append(
                ValidationIssue(
                    "EDGE_REFERENCES_UNKNOWN_NODE",
                    f"Edge '{edge.id}' target '{edge.target}' does not exist",
                    "ERROR",
                )
            )
        if edge.source in node_id_set and edge.target in node_id_set:
            outgoing[edge.source] += 1
            incoming[edge.target] += 1
            adjacency[edge.source].append(edge.target)

    for node in graph.nodes:
        if incoming[node.id] == 0 and outgoing[node.id] == 0 and len(graph.nodes) > 1:
            issues.append(
                ValidationIssue(
                    "DISCONNECTED_NODE", f"Node '{node.id}' is not connected to the graph",
                    "ERROR", node.id,
                )
            )
        if node.type == NodeType.OPERATOR and isinstance(node.data, OperatorData):
            required = 1 if node.data.operator_kind == OperatorKind.NOT else 2
            if incoming[node.id] < required:
                issues.append(
                    ValidationIssue(
                        "OPERATOR_INSUFFICIENT_INPUTS",
                        f"{node.data.operator_kind.value} node '{node.id}' needs "
                        f">= {required} input(s), has {incoming[node.id]}",
                        "WARNING", node.id,
                    )
                )
            if node.data.operator_kind == OperatorKind.NOT and incoming[node.id] > 1:
                issues.append(
                    ValidationIssue(
                        "NOT_TOO_MANY_INPUTS",
                        f"NOT node '{node.id}' has {incoming[node.id]} inputs; NOT takes exactly 1",
                        "ERROR", node.id,
                    )
                )
        if node.type == NodeType.EXCEPTION and isinstance(node.data, ExceptionData):
            target = node.data.overrides_condition_id
            if target is not None and target not in node_id_set:
                issues.append(
                    ValidationIssue(
                        "EXCEPTION_INVALID_REFERENCE",
                        f"Exception '{node.id}' overrides unknown condition '{target}'",
                        "ERROR", node.id,
                    )
                )

    cycle_node = _find_cycle(node_ids, adjacency)
    if cycle_node is not None:
        issues.append(
            ValidationIssue(
                "CYCLE_DETECTED", f"Graph contains a cycle reachable from '{cycle_node}'",
                "ERROR", cycle_node,
            )
        )

    if not graph.nodes_of_type(NodeType.CONDITION):
        issues.append(
            ValidationIssue(
                "MISSING_CONDITION", "Graph has no Condition node (rule needs >=1)", "ERROR"
            )
        )
    if not graph.nodes_of_type(NodeType.ACTION):
        issues.append(
            ValidationIssue("MISSING_ACTION", "Graph has no Action node (rule needs >=1)", "ERROR")
        )

    return ValidationResult(issues)


def _find_cycle(node_ids: list[str], adjacency: dict[str, list[str]]) -> str | None:
    """DFS three-color cycle detection. Returns the id of a node that sits on
    a cycle, or None if the graph is a DAG."""
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {node_id: WHITE for node_id in node_ids}

    def visit(node_id: str) -> str | None:
        color[node_id] = GRAY
        for neighbor in adjacency.get(node_id, []):
            if neighbor not in color:
                continue  # dangling reference already reported separately
            if color[neighbor] == GRAY:
                return neighbor
            if color[neighbor] == WHITE:
                found = visit(neighbor)
                if found is not None:
                    return found
        color[node_id] = BLACK
        return None

    for node_id in node_ids:
        if color[node_id] == WHITE:
            found = visit(node_id)
            if found is not None:
                return found
    return None
