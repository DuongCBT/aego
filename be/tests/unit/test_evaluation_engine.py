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
from domain.services.evaluation_engine import evaluate
from domain.services.execution_graph_compiler import compile_execution_graph
from domain.value_objects.builder import (
    ActionKind,
    ConditionDataType,
    ConditionOperator,
    NodeType,
    OperatorKind,
)
from infrastructure.repositories.in_memory_dictionary_provider import InMemoryDictionaryProvider

P = Position(0, 0)
PROVIDER = InMemoryDictionaryProvider()


def _trigger(node_id, channel):
    return BuilderNode(node_id, NodeType.TRIGGER, P, "T", TriggerData(channel))


def _condition(node_id, field, operator, value, data_type=ConditionDataType.STRING):
    return BuilderNode(node_id, NodeType.CONDITION, P, "C", ConditionData(field, operator, value, data_type))


def _operator(node_id, kind):
    return BuilderNode(node_id, NodeType.OPERATOR, P, "Op", OperatorData(kind))


def _action(node_id, kind, priority=100):
    return BuilderNode(node_id, NodeType.ACTION, P, "A", ActionData(kind, priority=priority))


def _exception(node_id, field, operator, value, overrides, data_type=ConditionDataType.STRING):
    return BuilderNode(
        node_id, NodeType.EXCEPTION, P, "Ex",
        ExceptionData(field, operator, value, data_type, "reason", overrides_condition_id=overrides),
    )


def _edge(edge_id, source, target):
    return BuilderEdge(edge_id, source, target)


async def _evaluate(nodes, edges, event):
    graph = BuilderGraph(policy_version_id="pv-1", nodes=nodes, edges=edges)
    exe = compile_execution_graph(graph)
    return await evaluate(graph, exe, event, PROVIDER)


async def test_simple_chain_fires_when_everything_matches():
    result = await _evaluate(
        [_trigger("t1", "Email"), _condition("c1", "content", ConditionOperator.CONTAINS, "ssn"), _action("a1", ActionKind.BLOCK)],
        [_edge("e1", "t1", "c1"), _edge("e2", "c1", "a1")],
        {"channel": "Email", "content": "contains ssn here"},
    )
    assert result.node_results == {"t1": True, "c1": True, "a1": True}
    assert [a.action_kind for a in result.fired_actions] == [ActionKind.BLOCK]


async def test_wrong_trigger_channel_blocks_entire_downstream_chain():
    result = await _evaluate(
        [_trigger("t1", "Email"), _condition("c1", "content", ConditionOperator.CONTAINS, "ssn"), _action("a1", ActionKind.BLOCK)],
        [_edge("e1", "t1", "c1"), _edge("e2", "c1", "a1")],
        {"channel": "USB", "content": "contains ssn here"},
    )
    assert result.node_results["t1"] is False
    assert result.node_results["c1"] is False  # AND-joined with the trigger
    assert not result.fired_actions


async def test_condition_not_matching_blocks_action():
    result = await _evaluate(
        [_trigger("t1", "Email"), _condition("c1", "content", ConditionOperator.CONTAINS, "ssn"), _action("a1", ActionKind.BLOCK)],
        [_edge("e1", "t1", "c1"), _edge("e2", "c1", "a1")],
        {"channel": "Email", "content": "nothing sensitive"},
    )
    assert not result.fired_actions


async def test_and_operator_requires_all_inputs():
    nodes = [
        _trigger("t1", "Email"),
        _condition("c1", "field1", ConditionOperator.EQUALS, "x"),
        _condition("c2", "field2", ConditionOperator.EQUALS, "y"),
        _operator("op1", OperatorKind.AND),
        _action("a1", ActionKind.BLOCK),
    ]
    edges = [
        _edge("e1", "t1", "c1"), _edge("e2", "t1", "c2"),
        _edge("e3", "c1", "op1"), _edge("e4", "c2", "op1"),
        _edge("e5", "op1", "a1"),
    ]
    both_match = await _evaluate(nodes, edges, {"channel": "Email", "field1": "x", "field2": "y"})
    assert both_match.fired_actions

    one_matches = await _evaluate(nodes, edges, {"channel": "Email", "field1": "x", "field2": "WRONG"})
    assert not one_matches.fired_actions


async def test_or_operator_needs_only_one_input():
    nodes = [
        _trigger("t1", "Email"),
        _condition("c1", "field1", ConditionOperator.EQUALS, "x"),
        _condition("c2", "field2", ConditionOperator.EQUALS, "y"),
        _operator("op1", OperatorKind.OR),
        _action("a1", ActionKind.NOTIFY),
    ]
    edges = [
        _edge("e1", "t1", "c1"), _edge("e2", "t1", "c2"),
        _edge("e3", "c1", "op1"), _edge("e4", "c2", "op1"),
        _edge("e5", "op1", "a1"),
    ]
    result = await _evaluate(nodes, edges, {"channel": "Email", "field1": "x", "field2": "WRONG"})
    assert result.fired_actions


async def test_not_operator_inverts_single_input():
    nodes = [
        _trigger("t1", "Email"),
        _condition("c1", "field1", ConditionOperator.EQUALS, "x"),
        _operator("op1", OperatorKind.NOT),
        _action("a1", ActionKind.NOTIFY),
    ]
    edges = [_edge("e1", "t1", "c1"), _edge("e2", "c1", "op1"), _edge("e3", "op1", "a1")]

    # condition matches -> NOT flips it to False -> action does not fire
    matched = await _evaluate(nodes, edges, {"channel": "Email", "field1": "x"})
    assert not matched.fired_actions

    # condition does NOT match -> NOT flips it to True -> action fires
    unmatched = await _evaluate(nodes, edges, {"channel": "Email", "field1": "other"})
    assert unmatched.fired_actions


async def test_exception_suppresses_action_when_its_own_criteria_matches():
    nodes = [
        _trigger("t1", "Email"),
        _condition("c1", "content", ConditionOperator.CONTAINS, "ssn"),
        _exception("ex1", "department", ConditionOperator.EQUALS, "Legal", overrides="c1"),
        _action("a1", ActionKind.BLOCK),
    ]
    edges = [_edge("e1", "t1", "c1"), _edge("e2", "c1", "ex1"), _edge("e3", "ex1", "a1")]

    blocked = await _evaluate(nodes, edges, {"channel": "Email", "content": "has ssn", "department": "Sales"})
    assert blocked.fired_actions

    suppressed = await _evaluate(nodes, edges, {"channel": "Email", "content": "has ssn", "department": "Legal"})
    assert not suppressed.fired_actions  # exception's own criteria matched -> overridden


async def test_multiple_actions_sorted_by_priority():
    nodes = [
        _trigger("t1", "Email"),
        _condition("c1", "content", ConditionOperator.CONTAINS, "ssn"),
        _action("a1", ActionKind.NOTIFY, priority=50),
        _action("a2", ActionKind.BLOCK, priority=10),
        _action("a3", ActionKind.LOG, priority=90),
    ]
    edges = [
        _edge("e0", "t1", "c1"),
        _edge("e1", "c1", "a1"), _edge("e2", "c1", "a2"), _edge("e3", "c1", "a3"),
    ]
    result = await _evaluate(nodes, edges, {"channel": "Email", "content": "has ssn"})
    assert [a.action_kind for a in result.fired_actions] == [ActionKind.BLOCK, ActionKind.NOTIFY, ActionKind.LOG]
