from domain.entities.builder import ActionData, BuilderEdge, BuilderGraph, BuilderNode, ConditionData, Position, TriggerData
from domain.services.execution_graph_compiler import compile_execution_graph
from domain.services.rule_simulator import simulate
from domain.value_objects.builder import ActionKind, ConditionDataType, ConditionOperator, NodeType
from infrastructure.repositories.in_memory_dictionary_provider import InMemoryDictionaryProvider

P = Position(0, 0)
PROVIDER = InMemoryDictionaryProvider()


def _graph():
    nodes = [
        BuilderNode("t1", NodeType.TRIGGER, P, "T", TriggerData("Email")),
        BuilderNode("c1", NodeType.CONDITION, P, "C", ConditionData("content", ConditionOperator.CONTAINS, "ssn", ConditionDataType.STRING)),
        BuilderNode("a1", NodeType.ACTION, P, "Block", ActionData(ActionKind.BLOCK, priority=10)),
        BuilderNode("a2", NodeType.ACTION, P, "Allow", ActionData(ActionKind.ALLOW, priority=50)),
    ]
    edges = [
        BuilderEdge("e1", "t1", "c1"),
        BuilderEdge("e2", "c1", "a1"),
        BuilderEdge("e3", "t1", "a2"),  # unconditional allow from the trigger
    ]
    return BuilderGraph(policy_version_id="pv-1", nodes=nodes, edges=edges)


async def test_simulate_multiple_events_reports_per_event_results():
    graph = _graph()
    exe = compile_execution_graph(graph)
    events = [
        {"channel": "Email", "content": "contains ssn"},   # BLOCK + ALLOW -> conflict
        {"channel": "Email", "content": "clean email"},     # only ALLOW
        {"channel": "USB", "content": "contains ssn"},       # nothing (wrong channel)
    ]
    report = await simulate(graph, exe, events, PROVIDER)

    assert report.policy_version_id == "pv-1"
    assert report.total_events == 3
    assert report.events_with_conflicts == 1

    assert {a.action_kind for a in report.results[0].fired_actions} == {ActionKind.BLOCK, ActionKind.ALLOW}
    assert len(report.results[0].conflicts) == 1

    assert {a.action_kind for a in report.results[1].fired_actions} == {ActionKind.ALLOW}
    assert not report.results[1].conflicts

    assert not report.results[2].fired_actions
    assert not report.results[2].conflicts


async def test_simulate_empty_event_list_produces_empty_report():
    graph = _graph()
    exe = compile_execution_graph(graph)
    report = await simulate(graph, exe, [], PROVIDER)
    assert report.total_events == 0
    assert report.events_with_conflicts == 0
