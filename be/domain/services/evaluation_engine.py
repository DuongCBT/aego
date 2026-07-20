"""Evaluation Engine: walks a compiled ExecutionGraph in topological order,
evaluating each node against one Event, and collects the Actions that fire.

This is structural/logical evaluation only — it answers "given this sample
event, which actions would this graph produce" using the graph's own
declared logic. It is not a live DLP enforcement point and does not inspect
real network traffic; see rule_simulator.py for the "Simulator" that wraps
this over multiple sample events, and application/services/rule_engine_service.py
for how it's wired to a specific PolicyVersion's saved canvas.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from domain.entities.builder import BuilderGraph, ExceptionData, OperatorData, TriggerData
from domain.repositories.dictionary_provider import DictionaryProvider
from domain.services.execution_graph_compiler import ExecutionGraph
from domain.services.rule_matchers import Event, evaluate_condition
from domain.value_objects.builder import ActionKind, NodeType, OperatorKind


@dataclass(slots=True, frozen=True)
class FiredAction:
    node_id: str
    action_kind: ActionKind
    priority: int
    configuration: dict[str, Any]


@dataclass(slots=True, frozen=True)
class EvaluationResult:
    event: Event
    node_results: dict[str, bool]
    fired_actions: list[FiredAction] = field(default_factory=list)


async def evaluate(
    graph: BuilderGraph,
    execution_graph: ExecutionGraph,
    event: Event,
    dictionary_provider: DictionaryProvider,
) -> EvaluationResult:
    predecessors: dict[str, list[str]] = defaultdict(list)
    for source, targets in execution_graph.adjacency.items():
        for target in targets:
            predecessors[target].append(source)

    node_results: dict[str, bool] = {}
    fired_actions: list[FiredAction] = []

    for node_id in execution_graph.execution_order:
        node = graph.node_by_id(node_id)
        if node is None:
            continue  # unreachable: execution_graph is compiled from this same graph
        upstream = _all_true([node_results[p] for p in predecessors.get(node_id, [])])

        if node.type == NodeType.TRIGGER and isinstance(node.data, TriggerData):
            result = upstream and event.get("channel") == node.data.channel

        elif node.type == NodeType.CONDITION:
            result = upstream and await evaluate_condition(node.data, event, dictionary_provider)

        elif node.type == NodeType.OPERATOR and isinstance(node.data, OperatorData):
            inputs = [node_results[p] for p in predecessors.get(node_id, [])]
            result = _combine_operator(node.data.operator_kind, inputs)

        elif node.type == NodeType.EXCEPTION and isinstance(node.data, ExceptionData):
            # Suppresses (does not retroactively rewrite) whatever the
            # upstream chain produced - the exception's own criteria decide
            # whether it overrides, keeping evaluation a single forward pass.
            overrides = await evaluate_condition(node.data, event, dictionary_provider)
            result = upstream and not overrides

        elif node.type == NodeType.ACTION:
            result = upstream
            if result:
                fired_actions.append(
                    FiredAction(
                        node_id=node.id,
                        action_kind=node.data.action_kind,
                        priority=node.data.priority,
                        configuration=node.data.configuration,
                    )
                )
        else:  # pragma: no cover - exhaustive over NodeType
            result = False

        node_results[node.id] = result

    fired_actions.sort(key=lambda a: a.priority)
    return EvaluationResult(event=event, node_results=node_results, fired_actions=fired_actions)


def _combine_operator(kind: OperatorKind, inputs: list[bool]) -> bool:
    if kind == OperatorKind.AND:
        return _all_true(inputs)
    if kind == OperatorKind.OR:
        return any(inputs)
    if kind == OperatorKind.NOT:
        return not inputs[0] if inputs else False
    raise ValueError(f"Unhandled operator kind: {kind}")  # pragma: no cover - exhaustive enum


def _all_true(results: list[bool]) -> bool:
    return all(results) if results else True  # vacuous truth for entry nodes with no predecessors
