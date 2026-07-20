import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from domain.services.conflict_detector import ActionConflict
from domain.services.evaluation_engine import FiredAction
from domain.services.rule_simulator import SimulationEventResult, SimulationReport


class SimulationRequest(BaseModel):
    events: list[dict[str, Any]] = Field(min_length=1, max_length=50)


class FiredActionResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    node_id: str = Field(alias="nodeId")
    action_kind: str = Field(alias="actionKind")
    priority: int
    configuration: dict[str, Any]

    @classmethod
    def from_fired_action(cls, action: FiredAction) -> "FiredActionResponse":
        return cls(
            nodeId=action.node_id,
            actionKind=action.action_kind.value,
            priority=action.priority,
            configuration=action.configuration,
        )


class ActionConflictResponse(BaseModel):
    action_a: FiredActionResponse = Field(alias="actionA")
    action_b: FiredActionResponse = Field(alias="actionB")
    reason: str

    model_config = ConfigDict(populate_by_name=True)

    @classmethod
    def from_conflict(cls, conflict: ActionConflict) -> "ActionConflictResponse":
        return cls(
            actionA=FiredActionResponse.from_fired_action(conflict.action_a),
            actionB=FiredActionResponse.from_fired_action(conflict.action_b),
            reason=conflict.reason,
        )


class SimulationEventResultResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    event: dict[str, Any]
    node_results: dict[str, bool] = Field(alias="nodeResults")
    fired_actions: list[FiredActionResponse] = Field(alias="firedActions")
    conflicts: list[ActionConflictResponse]

    @classmethod
    def from_result(cls, result: SimulationEventResult) -> "SimulationEventResultResponse":
        return cls(
            event=result.event,
            nodeResults=result.node_results,
            firedActions=[FiredActionResponse.from_fired_action(a) for a in result.fired_actions],
            conflicts=[ActionConflictResponse.from_conflict(c) for c in result.conflicts],
        )


class SimulationReportResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    policy_version_id: str = Field(alias="policyVersionId")
    total_events: int = Field(alias="totalEvents")
    events_with_conflicts: int = Field(alias="eventsWithConflicts")
    results: list[SimulationEventResultResponse]

    @classmethod
    def from_report(cls, report: SimulationReport) -> "SimulationReportResponse":
        return cls(
            policyVersionId=report.policy_version_id,
            totalEvents=report.total_events,
            eventsWithConflicts=report.events_with_conflicts,
            results=[SimulationEventResultResponse.from_result(r) for r in report.results],
        )


# -- Masking Rule (Settings UI) --------------------------------------------


class MaskingRuleResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: uuid.UUID
    name: str
    sensitive_type: str = Field(alias="sensitiveType")
    pattern: str
    replacement: str
    is_enabled: bool = Field(alias="enabled")
    use_token_vault: bool = Field(alias="useTokenVault")

    @classmethod
    def from_entity(cls, rule) -> "MaskingRuleResponse":
        return cls(
            id=rule.id, name=rule.name, sensitiveType=rule.sensitive_type, pattern=rule.pattern,
            replacement=rule.replacement, enabled=rule.is_enabled, useTokenVault=rule.use_token_vault,
        )


class MaskingRuleListResponse(BaseModel):
    items: list[MaskingRuleResponse]


class CreateMaskingRuleRequest(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "name": "Credit Card Number",
                "sensitiveType": "CREDIT_CARD",
                "pattern": r"\b(?:\d[ -]*?){13,16}\b",
                "replacement": "****-****-****-XXXX",
                "useTokenVault": True,
            }
        },
    )

    name: str = Field(min_length=1, max_length=255)
    sensitive_type: str = Field(alias="sensitiveType", min_length=1, max_length=64)
    pattern: str = Field(min_length=1, max_length=2000)
    replacement: str = Field(min_length=1, max_length=255)
    use_token_vault: bool = Field(default=False, alias="useTokenVault")


class UpdateMaskingRuleRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str | None = Field(default=None, min_length=1, max_length=255)
    sensitive_type: str | None = Field(default=None, alias="sensitiveType", min_length=1, max_length=64)
    pattern: str | None = Field(default=None, min_length=1, max_length=2000)
    replacement: str | None = Field(default=None, min_length=1, max_length=255)
    use_token_vault: bool | None = Field(default=None, alias="useTokenVault")
    is_enabled: bool | None = Field(default=None, alias="enabled")
