from collections import deque
from dataclasses import dataclass, field

from domain.entities.builder import BuilderGraph
from domain.exceptions.errors import GraphValidationError
from domain.services.graph_validator import validate_graph


@dataclass(slots=True, frozen=True)
class ExecutionGraph:
    """A compiled, topologically-ordered structure a future rule-evaluation
    engine can walk to decide which Actions fire for a given event. This is
    a structural compilation only — it does not execute anything or evaluate
    real traffic/data (that belongs to a DLP enforcement engine, out of
    scope for this backend module)."""

    policy_version_id: str
    execution_order: list[str]
    entry_node_ids: list[str]
    terminal_node_ids: list[str]
    adjacency: dict[str, list[str]] = field(default_factory=dict)


def compile_execution_graph(graph: BuilderGraph) -> ExecutionGraph:
    """Raises GraphValidationError if the graph fails structural validation
    (a cyclic or dangling graph has no well-defined execution order)."""
    result = validate_graph(graph)
    if not result.is_valid:
        raise GraphValidationError([f"{i.code}: {i.message}" for i in result.errors])

    node_ids = [n.id for n in graph.nodes]
    adjacency: dict[str, list[str]] = {node_id: [] for node_id in node_ids}
    in_degree: dict[str, int] = {node_id: 0 for node_id in node_ids}

    for edge in graph.edges:
        adjacency[edge.source].append(edge.target)
        in_degree[edge.target] += 1

    entry_node_ids = [node_id for node_id in node_ids if in_degree[node_id] == 0]
    terminal_node_ids = [node_id for node_id in node_ids if not adjacency[node_id]]

    # Kahn's algorithm - already guaranteed acyclic by validate_graph above,
    # so every node is guaranteed to be dequeued exactly once.
    queue: deque[str] = deque(sorted(entry_node_ids))
    remaining_in_degree = dict(in_degree)
    execution_order: list[str] = []

    while queue:
        node_id = queue.popleft()
        execution_order.append(node_id)
        for neighbor in sorted(adjacency[node_id]):
            remaining_in_degree[neighbor] -= 1
            if remaining_in_degree[neighbor] == 0:
                queue.append(neighbor)

    return ExecutionGraph(
        policy_version_id=graph.policy_version_id,
        execution_order=execution_order,
        entry_node_ids=entry_node_ids,
        terminal_node_ids=terminal_node_ids,
        adjacency=adjacency,
    )
