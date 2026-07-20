import pytest

from domain.entities.builder import ActionData, BuilderEdge, BuilderGraph, BuilderNode, ConditionData, Position, TriggerData
from domain.exceptions.errors import GraphValidationError
from domain.services.execution_graph_compiler import compile_execution_graph
from domain.value_objects.builder import ActionKind, ConditionDataType, ConditionOperator, NodeType

P = Position(0, 0)


def _linear_graph():
    nodes = [
        BuilderNode("t1", NodeType.TRIGGER, P, "T", TriggerData("Email")),
        BuilderNode("c1", NodeType.CONDITION, P, "C", ConditionData("f", ConditionOperator.EQUALS, "v", ConditionDataType.STRING)),
        BuilderNode("a1", NodeType.ACTION, P, "A", ActionData(ActionKind.BLOCK)),
    ]
    edges = [BuilderEdge("e1", "t1", "c1"), BuilderEdge("e2", "c1", "a1")]
    return BuilderGraph(policy_version_id="pv-1", nodes=nodes, edges=edges)


def test_execution_order_respects_dependencies():
    exe = compile_execution_graph(_linear_graph())
    assert exe.execution_order == ["t1", "c1", "a1"]
    assert exe.entry_node_ids == ["t1"]
    assert exe.terminal_node_ids == ["a1"]
    assert exe.adjacency["t1"] == ["c1"]


def test_fan_out_from_single_trigger():
    graph = _linear_graph()
    graph.nodes.append(BuilderNode("a2", NodeType.ACTION, P, "A2", ActionData(ActionKind.LOG)))
    graph.edges.append(BuilderEdge("e3", "c1", "a2"))

    exe = compile_execution_graph(graph)
    assert exe.execution_order[0] == "t1"
    assert exe.execution_order[1] == "c1"
    assert set(exe.execution_order[2:]) == {"a1", "a2"}
    assert set(exe.terminal_node_ids) == {"a1", "a2"}


def test_cyclic_graph_raises_instead_of_hanging():
    graph = _linear_graph()
    graph.edges.append(BuilderEdge("e3", "a1", "c1"))  # closes the loop
    with pytest.raises(GraphValidationError) as exc_info:
        compile_execution_graph(graph)
    assert any("CYCLE_DETECTED" in issue for issue in exc_info.value.issues)


def test_invalid_graph_raises_before_compiling():
    # No Action node at all - fails validation before topological sort runs.
    nodes = [
        BuilderNode("t1", NodeType.TRIGGER, P, "T", TriggerData("Email")),
        BuilderNode("c1", NodeType.CONDITION, P, "C", ConditionData("f", ConditionOperator.EQUALS, "v", ConditionDataType.STRING)),
    ]
    graph = BuilderGraph(policy_version_id="pv-1", nodes=nodes, edges=[BuilderEdge("e1", "t1", "c1")])
    with pytest.raises(GraphValidationError) as exc_info:
        compile_execution_graph(graph)
    assert any("MISSING_ACTION" in issue for issue in exc_info.value.issues)
