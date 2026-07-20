import pytest

from domain.entities.builder import ActionData, ConditionData, ExceptionData, OperatorData, TriggerData
from domain.exceptions.errors import GraphParseError
from domain.services.graph_parser import parse_graph, serialize_graph
from domain.value_objects.builder import ActionKind, NodeType, OperatorKind


def _raw(nodes=None, edges=None, **overrides):
    payload = {
        "policyVersionId": "pv-1",
        "schemaVersion": 1,
        "nodes": nodes if nodes is not None else [],
        "edges": edges if edges is not None else [],
        "viewport": {"x": 1, "y": 2, "zoom": 1.5},
    }
    payload.update(overrides)
    return payload


def test_parse_all_five_node_types():
    nodes = [
        {"id": "t1", "type": "trigger", "position": {"x": 0, "y": 0}, "name": "T",
         "data": {"channel": "Email Outbound"}},
        {"id": "c1", "type": "condition", "position": {"x": 1, "y": 1}, "name": "C",
         "data": {"field": "content", "operator": "CONTAINS", "value": "ssn", "dataType": "STRING"}},
        {"id": "op1", "type": "operator", "position": {"x": 2, "y": 2}, "name": "Op",
         "data": {"operatorKind": "AND"}},
        {"id": "a1", "type": "action", "position": {"x": 3, "y": 3}, "name": "A",
         "data": {"actionKind": "QUARANTINE", "configuration": {"mailbox": "sec-team"}}},
        {"id": "ex1", "type": "exception", "position": {"x": 4, "y": 4}, "name": "Ex",
         "data": {"field": "department", "operator": "EQUALS", "value": "Legal", "dataType": "STRING",
                  "reason": "legal hold", "overridesConditionId": "c1"}},
    ]
    graph = parse_graph(_raw(nodes=nodes))

    assert isinstance(graph.nodes[0].data, TriggerData) and graph.nodes[0].data.channel == "Email Outbound"
    assert isinstance(graph.nodes[1].data, ConditionData) and graph.nodes[1].data.value == "ssn"
    assert isinstance(graph.nodes[2].data, OperatorData) and graph.nodes[2].data.operator_kind == OperatorKind.AND
    assert isinstance(graph.nodes[3].data, ActionData) and graph.nodes[3].data.action_kind == ActionKind.QUARANTINE
    assert graph.nodes[3].data.configuration == {"mailbox": "sec-team"}
    assert graph.nodes[3].data.priority == 100  # default
    assert isinstance(graph.nodes[4].data, ExceptionData) and graph.nodes[4].data.overrides_condition_id == "c1"
    assert graph.nodes[4].data.value == "Legal"
    assert graph.viewport.zoom == 1.5


def test_policy_version_id_override_wins_over_payload():
    graph = parse_graph(_raw(), policy_version_id="pv-override")
    assert graph.policy_version_id == "pv-override"


@pytest.mark.parametrize(
    "raw,expected_fragment",
    [
        ({"nodes": "not-a-list", "edges": [], "policyVersionId": "pv"}, "nodes"),
        ({"nodes": [{"id": "n1", "type": "condition", "position": {}, "data": {}}], "edges": [], "policyVersionId": "pv"}, "field"),
        ({"nodes": [{"id": "n1", "type": "unknown-type", "position": {}, "data": {}}], "edges": [], "policyVersionId": "pv"}, "unknown type"),
        ({"nodes": [], "edges": [{"id": "e1", "source": "a"}], "policyVersionId": "pv"}, "target"),
        ({"nodes": [], "edges": []}, "policyVersionId"),
    ],
)
def test_malformed_payloads_raise_graph_parse_error(raw, expected_fragment):
    with pytest.raises(GraphParseError) as exc_info:
        parse_graph(raw)
    assert expected_fragment.lower() in str(exc_info.value).lower()


def test_export_import_round_trip_is_lossless():
    nodes = [
        {"id": "t1", "type": "trigger", "position": {"x": 5, "y": 10}, "name": "Trig",
         "data": {"channel": "USB"}},
        {"id": "c1", "type": "condition", "position": {"x": 15, "y": 20}, "name": "Cond",
         "data": {"field": "classification", "operator": "EQUALS", "value": "Confidential", "dataType": "CLASSIFICATION"}},
        {"id": "a1", "type": "action", "position": {"x": 25, "y": 30}, "name": "Act",
         "data": {"actionKind": "BLOCK", "configuration": {}}},
    ]
    edges = [{"id": "e1", "source": "t1", "target": "c1", "sourceHandle": "out", "targetHandle": "in"}]

    original = parse_graph(_raw(nodes=nodes, edges=edges))
    exported = serialize_graph(original)
    reimported = parse_graph(exported)

    assert reimported.policy_version_id == original.policy_version_id
    assert [n.id for n in reimported.nodes] == [n.id for n in original.nodes]
    assert reimported.nodes[1].data == original.nodes[1].data
    assert reimported.edges[0].source_handle == "out"
    assert reimported.viewport == original.viewport
