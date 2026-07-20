from domain.entities.builder import ActionData, BuilderEdge, BuilderGraph, BuilderNode, ConditionData, Position, TriggerData
from domain.services.graph_preview import build_preview
from domain.value_objects.builder import ActionKind, ConditionDataType, ConditionOperator, NodeType

P = Position(0, 0)


def _graph():
    nodes = [
        BuilderNode("t1", NodeType.TRIGGER, P, "T", TriggerData("Email Outbound")),
        BuilderNode("c1", NodeType.CONDITION, P, "C", ConditionData("field", ConditionOperator.CONTAINS, "ssn", ConditionDataType.STRING)),
        BuilderNode("a1", NodeType.ACTION, P, "A", ActionData(ActionKind.BLOCK)),
    ]
    edges = [BuilderEdge("e1", "t1", "c1"), BuilderEdge("e2", "c1", "a1")]
    return BuilderGraph(policy_version_id="pv-1", nodes=nodes, edges=edges)


def test_preview_summarizes_valid_graph():
    preview = build_preview(_graph())
    assert preview.is_valid
    assert preview.node_count == 3
    assert preview.edge_count == 2
    assert preview.trigger_channels == ["Email Outbound"]
    assert preview.conditions[0].field == "field"
    assert preview.actions[0].action_kind == "BLOCK"
    assert preview.complexity_score == 3 * 3 + 2 * 5  # nodes*3 + edges*5, no cycle penalty
    assert preview.error_count == 0


def test_preview_flags_invalid_graph_without_raising():
    graph = _graph()
    graph.nodes = graph.nodes[:2]  # drop the Action node -> invalid, but preview must not raise
    preview = build_preview(graph)
    assert not preview.is_valid
    assert preview.error_count >= 1


def test_preview_applies_cycle_penalty_to_complexity():
    graph = _graph()
    graph.edges.append(BuilderEdge("e3", "a1", "t1"))
    preview = build_preview(graph)
    base = len(graph.nodes) * 3 + len(graph.edges) * 5
    assert preview.complexity_score == base + 40
