from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from domain.services.execution_graph_compiler import ExecutionGraph
from domain.services.graph_preview import GraphPreview
from domain.services.graph_validator import ValidationResult


class ValidationIssueResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    code: str
    message: str
    severity: str
    node_id: str | None = Field(default=None, alias="nodeId")


class ValidationResultResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    is_valid: bool = Field(alias="isValid")
    errors: list[ValidationIssueResponse]
    warnings: list[ValidationIssueResponse]

    @classmethod
    def from_result(cls, result: ValidationResult) -> "ValidationResultResponse":
        def _map(issues):
            return [
                ValidationIssueResponse(
                    code=i.code, message=i.message, severity=i.severity, nodeId=i.node_id
                )
                for i in issues
            ]

        return cls(isValid=result.is_valid, errors=_map(result.errors), warnings=_map(result.warnings))


class GraphPreviewResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    node_count: int = Field(alias="nodeCount")
    edge_count: int = Field(alias="edgeCount")
    counts_by_type: dict[str, int] = Field(alias="countsByType")
    trigger_channels: list[str] = Field(alias="triggerChannels")
    conditions: list[dict[str, str]]
    actions: list[dict[str, str]]
    exceptions: list[dict[str, str]]
    complexity_score: int = Field(alias="complexityScore")
    is_valid: bool = Field(alias="isValid")
    error_count: int = Field(alias="errorCount")
    warning_count: int = Field(alias="warningCount")

    @classmethod
    def from_preview(cls, preview: GraphPreview) -> "GraphPreviewResponse":
        return cls(
            nodeCount=preview.node_count,
            edgeCount=preview.edge_count,
            countsByType=preview.counts_by_type,
            triggerChannels=preview.trigger_channels,
            conditions=[
                {"field": c.field, "operator": c.operator, "value": c.value}
                for c in preview.conditions
            ],
            actions=[{"actionKind": a.action_kind} for a in preview.actions],
            exceptions=[{"reason": e.reason} for e in preview.exceptions],
            complexityScore=preview.complexity_score,
            isValid=preview.is_valid,
            errorCount=preview.error_count,
            warningCount=preview.warning_count,
        )


class ExecutionGraphResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    policy_version_id: str = Field(alias="policyVersionId")
    execution_order: list[str] = Field(alias="executionOrder")
    entry_node_ids: list[str] = Field(alias="entryNodeIds")
    terminal_node_ids: list[str] = Field(alias="terminalNodeIds")
    adjacency: dict[str, list[str]]

    @classmethod
    def from_execution_graph(cls, execution_graph: ExecutionGraph) -> "ExecutionGraphResponse":
        return cls(
            policyVersionId=execution_graph.policy_version_id,
            executionOrder=execution_graph.execution_order,
            entryNodeIds=execution_graph.entry_node_ids,
            terminalNodeIds=execution_graph.terminal_node_ids,
            adjacency=execution_graph.adjacency,
        )


# Canvas save/import bodies are intentionally left as `dict[str, Any]` rather
# than a strict Pydantic mirror of React Flow's node/edge shape: node.data
# varies by node type (Condition/Operator/Action/Exception/Trigger each need
# different required fields), and domain.services.graph_parser already
# performs that per-type validation with much more specific error messages
# than a generic Pydantic discriminated union would. Canvas responses reuse
# the same raw shape (produced by graph_parser.serialize_graph) for symmetry.
CanvasPayload = dict[str, Any]
