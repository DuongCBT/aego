import pytest

from domain.entities.builder import (
    ActionData,
    BuilderEdge,
    BuilderGraph,
    BuilderNode,
    ConditionData,
    ExceptionData,
    OperatorData,
    Position,
    TriggerData,
)
from domain.services.graph_validator import validate_graph
from domain.value_objects.builder import (
    ActionKind,
    ConditionDataType,
    ConditionOperator,
    NodeType,
    OperatorKind,
)

P = Position(0, 0)


def _trigger(node_id="t1"):
    return BuilderNode(id=node_id, type=NodeType.TRIGGER, position=P, name="T", data=TriggerData("Email"))


def _condition(node_id="c1"):
    return BuilderNode(
        id=node_id,
        type=NodeType.CONDITION,
        position=P,
        name="C",
        data=ConditionData("field", ConditionOperator.EQUALS, "v", ConditionDataType.STRING),
    )


def _action(node_id="a1"):
    return BuilderNode(
        id=node_id, type=NodeType.ACTION, position=P, name="A", data=ActionData(ActionKind.BLOCK)
    )


def _operator(node_id="op1"):
    return BuilderNode(
        id=node_id, type=NodeType.OPERATOR, position=P, name="Op", data=OperatorData(OperatorKind.AND)
    )


def _exception(node_id="e1", overrides=None):
    return BuilderNode(
        id=node_id, type=NodeType.EXCEPTION, position=P, name="Exc",
        data=ExceptionData(
            "department", ConditionOperator.EQUALS, "Legal", ConditionDataType.STRING,
            "reason", overrides_condition_id=overrides,
        ),
    )


def _edge(edge_id, source, target):
    return BuilderEdge(id=edge_id, source=source, target=target)


def _graph(nodes, edges):
    return BuilderGraph(policy_version_id="pv-1", nodes=nodes, edges=edges)


def test_valid_minimal_graph():
    graph = _graph(
        [_trigger(), _condition(), _action()],
        [_edge("e1", "t1", "c1"), _edge("e2", "c1", "a1")],
    )
    result = validate_graph(graph)
    assert result.is_valid
    assert not result.errors


def test_node_data_type_mismatch_rejected_at_construction():
    with pytest.raises(TypeError):
        BuilderNode(id="x", type=NodeType.CONDITION, position=P, name="bad", data=TriggerData("ch"))


def test_missing_condition_flagged():
    graph = _graph([_trigger(), _action()], [_edge("e1", "t1", "a1")])
    result = validate_graph(graph)
    assert not result.is_valid
    assert "MISSING_CONDITION" in [i.code for i in result.errors]


def test_missing_action_flagged():
    graph = _graph([_trigger(), _condition()], [_edge("e1", "t1", "c1")])
    result = validate_graph(graph)
    assert "MISSING_ACTION" in [i.code for i in result.errors]


def test_disconnected_node_flagged():
    graph = _graph(
        [_trigger(), _condition(), _action(), _action("a2")],  # a2 has no edges at all
        [_edge("e1", "t1", "c1"), _edge("e2", "c1", "a1")],
    )
    result = validate_graph(graph)
    codes = [i.code for i in result.errors]
    assert "DISCONNECTED_NODE" in codes


def test_edge_referencing_unknown_node_flagged():
    graph = _graph([_trigger(), _condition(), _action()], [_edge("e1", "t1", "ghost")])
    result = validate_graph(graph)
    assert "EDGE_REFERENCES_UNKNOWN_NODE" in [i.code for i in result.errors]


def test_cycle_detected():
    graph = _graph(
        [_trigger(), _condition(), _action()],
        [_edge("e1", "t1", "c1"), _edge("e2", "c1", "a1"), _edge("e3", "a1", "c1")],
    )
    result = validate_graph(graph)
    assert "CYCLE_DETECTED" in [i.code for i in result.errors]


def test_duplicate_node_id_flagged():
    graph = _graph([_trigger("dup"), _condition("dup"), _action()], [_edge("e1", "dup", "a1")])
    result = validate_graph(graph)
    assert "DUPLICATE_NODE_ID" in [i.code for i in result.errors]


def test_operator_with_single_input_is_warning_not_error():
    graph = _graph(
        [_trigger(), _condition(), _operator(), _action()],
        [_edge("e1", "t1", "c1"), _edge("e2", "c1", "op1"), _edge("e3", "op1", "a1")],
    )
    result = validate_graph(graph)
    assert result.is_valid  # warnings never block
    assert "OPERATOR_INSUFFICIENT_INPUTS" in [i.code for i in result.warnings]


def test_operator_with_two_inputs_has_no_warning():
    graph = _graph(
        [_trigger(), _condition("c1"), _condition("c2"), _operator(), _action()],
        [
            _edge("e1", "t1", "c1"),
            _edge("e2", "t1", "c2"),
            _edge("e3", "c1", "op1"),
            _edge("e4", "c2", "op1"),
            _edge("e5", "op1", "a1"),
        ],
    )
    result = validate_graph(graph)
    assert not result.warnings


def test_exception_invalid_reference_flagged():
    graph = _graph(
        [_trigger(), _condition(), _action(), _exception(overrides="ghost-condition")],
        [_edge("e1", "t1", "c1"), _edge("e2", "c1", "a1"), _edge("e3", "c1", "e1")],
    )
    result = validate_graph(graph)
    assert "EXCEPTION_INVALID_REFERENCE" in [i.code for i in result.errors]


def test_exception_valid_reference_ok():
    graph = _graph(
        [_trigger(), _condition("c1"), _action(), _exception(overrides="c1")],
        [_edge("e1", "t1", "c1"), _edge("e2", "c1", "a1"), _edge("e3", "c1", "e1")],
    )
    result = validate_graph(graph)
    assert not any(i.code == "EXCEPTION_INVALID_REFERENCE" for i in result.errors)
