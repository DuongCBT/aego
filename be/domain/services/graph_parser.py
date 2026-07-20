"""Translates between raw JSON (React-Flow-shaped, camelCase — used for both
MongoDB storage and Export/Import JSON) and the strongly-typed domain
BuilderGraph. This is the single place that ever calls dict.get()/[...] on
untrusted graph JSON; everywhere else in the domain works with BuilderGraph.
"""

from typing import Any

from domain.entities.builder import (
    ActionData,
    BuilderEdge,
    BuilderGraph,
    BuilderNode,
    ConditionData,
    ExceptionData,
    NodeData,
    OperatorData,
    Position,
    TriggerData,
    Viewport,
)
from domain.exceptions.errors import GraphParseError
from domain.value_objects.builder import ActionKind, ConditionDataType, ConditionOperator, NodeType, OperatorKind


def parse_graph(raw: dict[str, Any], *, policy_version_id: str | None = None) -> BuilderGraph:
    """`policy_version_id` overrides whatever the payload carries — callers
    that already know the target version (e.g. the save-canvas endpoint)
    should always pass it explicitly rather than trust client-supplied JSON."""
    try:
        nodes = [_parse_node(n) for n in _require_list(raw, "nodes")]
        edges = [_parse_edge(e) for e in _require_list(raw, "edges")]
        viewport_raw = raw.get("viewport") or {}
        viewport = Viewport(
            x=float(viewport_raw.get("x", 0.0)),
            y=float(viewport_raw.get("y", 0.0)),
            zoom=float(viewport_raw.get("zoom", 1.0)),
        )
        resolved_version_id = policy_version_id or raw.get("policyVersionId")
        if not resolved_version_id:
            raise GraphParseError("Missing required field: policyVersionId")
        return BuilderGraph(
            policy_version_id=resolved_version_id,
            nodes=nodes,
            edges=edges,
            viewport=viewport,
            schema_version=int(raw.get("schemaVersion", 1)),
        )
    except GraphParseError:
        raise
    except (KeyError, ValueError, TypeError) as exc:
        raise GraphParseError(f"Malformed graph JSON: {exc}") from exc


def serialize_graph(graph: BuilderGraph) -> dict[str, Any]:
    return {
        "policyVersionId": graph.policy_version_id,
        "schemaVersion": graph.schema_version,
        "nodes": [_serialize_node(n) for n in graph.nodes],
        "edges": [_serialize_edge(e) for e in graph.edges],
        "viewport": {"x": graph.viewport.x, "y": graph.viewport.y, "zoom": graph.viewport.zoom},
        "updatedAt": graph.updated_at.isoformat(),
    }


# -- nodes --------------------------------------------------------------


def _parse_node(raw: dict[str, Any]) -> BuilderNode:
    node_id = _require_str(raw, "id")
    try:
        node_type = NodeType(_require_str(raw, "type"))
    except ValueError as exc:
        raise GraphParseError(f"Node '{node_id}': unknown type '{raw.get('type')}'") from exc

    position_raw = _require_dict(raw, "position")
    position = Position(x=float(position_raw.get("x", 0)), y=float(position_raw.get("y", 0)))
    name = str(raw.get("name") or node_id)
    data_raw = _require_dict(raw, "data")

    try:
        data = _parse_node_data(node_type, data_raw)
    except (KeyError, ValueError) as exc:
        raise GraphParseError(f"Node '{node_id}' ({node_type}): {exc}") from exc

    return BuilderNode(id=node_id, type=node_type, position=position, name=name, data=data)


def _parse_node_data(node_type: NodeType, data: dict[str, Any]) -> NodeData:
    if node_type == NodeType.TRIGGER:
        return TriggerData(channel=_require_str(data, "channel"))
    if node_type == NodeType.CONDITION:
        return ConditionData(
            field=_require_str(data, "field"),
            operator=ConditionOperator(_require_str(data, "operator")),
            value=_require_str(data, "value"),
            data_type=ConditionDataType(_require_str(data, "dataType")),
        )
    if node_type == NodeType.OPERATOR:
        return OperatorData(operator_kind=OperatorKind(_require_str(data, "operatorKind")))
    if node_type == NodeType.ACTION:
        return ActionData(
            action_kind=ActionKind(_require_str(data, "actionKind")),
            configuration=dict(data.get("configuration") or {}),
            priority=int(data.get("priority", 100)),
        )
    if node_type == NodeType.EXCEPTION:
        return ExceptionData(
            field=_require_str(data, "field"),
            operator=ConditionOperator(_require_str(data, "operator")),
            value=_require_str(data, "value"),
            data_type=ConditionDataType(_require_str(data, "dataType")),
            reason=_require_str(data, "reason"),
            overrides_condition_id=data.get("overridesConditionId"),
        )
    raise GraphParseError(f"Unhandled node type: {node_type}")  # pragma: no cover - exhaustive enum


def _serialize_node(node: BuilderNode) -> dict[str, Any]:
    return {
        "id": node.id,
        "type": node.type.value,
        "position": {"x": node.position.x, "y": node.position.y},
        "name": node.name,
        "data": _serialize_node_data(node.data),
    }


def _serialize_node_data(data: NodeData) -> dict[str, Any]:
    if isinstance(data, TriggerData):
        return {"channel": data.channel}
    if isinstance(data, ConditionData):
        return {
            "field": data.field,
            "operator": data.operator.value,
            "value": data.value,
            "dataType": data.data_type.value,
        }
    if isinstance(data, OperatorData):
        return {"operatorKind": data.operator_kind.value}
    if isinstance(data, ActionData):
        return {
            "actionKind": data.action_kind.value,
            "configuration": data.configuration,
            "priority": data.priority,
        }
    if isinstance(data, ExceptionData):
        return {
            "field": data.field,
            "operator": data.operator.value,
            "value": data.value,
            "dataType": data.data_type.value,
            "reason": data.reason,
            "overridesConditionId": data.overrides_condition_id,
        }
    raise GraphParseError(f"Unhandled node data type: {type(data).__name__}")  # pragma: no cover


# -- edges ----------------------------------------------------------------


def _parse_edge(raw: dict[str, Any]) -> BuilderEdge:
    return BuilderEdge(
        id=_require_str(raw, "id"),
        source=_require_str(raw, "source"),
        target=_require_str(raw, "target"),
        source_handle=raw.get("sourceHandle"),
        target_handle=raw.get("targetHandle"),
    )


def _serialize_edge(edge: BuilderEdge) -> dict[str, Any]:
    return {
        "id": edge.id,
        "source": edge.source,
        "target": edge.target,
        "sourceHandle": edge.source_handle,
        "targetHandle": edge.target_handle,
    }


# -- small raw-dict helpers -------------------------------------------------


def _require_list(raw: dict[str, Any], key: str) -> list[Any]:
    value = raw.get(key)
    if not isinstance(value, list):
        raise GraphParseError(f"Missing or invalid required field: {key}")
    return value


def _require_dict(raw: dict[str, Any], key: str) -> dict[str, Any]:
    value = raw.get(key)
    if not isinstance(value, dict):
        raise GraphParseError(f"Missing or invalid required field: {key}")
    return value


def _require_str(raw: dict[str, Any], key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value:
        raise GraphParseError(f"Missing or invalid required field: {key}")
    return value
