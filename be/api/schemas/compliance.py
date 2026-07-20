import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from domain.entities.compliance import ComplianceAssessment, ComplianceGap
from domain.services.compliance_coverage import CoverageEntry
from domain.services.compliance_gap_analyzer import GapAnalysisEntry
from domain.services.compliance_mapping import MappingTraceEntry
from domain.services.compliance_score_calculator import ComplianceScoreResult, classify_score
from domain.value_objects.compliance import (
    AssessmentType,
    ComplianceStatus,
    EvidenceType,
    GapStatus,
)
from domain.value_objects.enums import Severity

# -- Framework / Requirement / Control (read-only reference catalog) --------


class ComplianceFrameworkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    country: str | None
    version: str | None
    effective_date: date | None
    description: str | None
    source_url: str | None


class ComplianceFrameworkListResponse(BaseModel):
    items: list[ComplianceFrameworkResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int


class ComplianceRequirementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    framework_id: uuid.UUID
    article_number: str
    title: str
    description: str | None
    priority: Severity | None
    category: str | None
    keywords: list[str]


class ComplianceControlResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    article_id: uuid.UUID
    name: str
    category: str
    severity: Severity | None
    implementation_type: str | None
    description: str | None


class ComplianceControlListResponse(BaseModel):
    items: list[ComplianceControlResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int


class ComplianceRequirementDetailResponse(BaseModel):
    requirement: ComplianceRequirementResponse
    recommended_controls: list[ComplianceControlResponse]


# -- Template ---------------------------------------------------------------


class ComplianceTemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    version: int
    status: str
    industry: str | None
    description: str | None


class ComplianceTemplateListResponse(BaseModel):
    items: list[ComplianceTemplateResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int


class ComplianceTemplateRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    field: str
    operator: str
    value: str
    data_type: str
    action_kind: str
    action_config: dict[str, Any]
    priority: int


class ComplianceTemplateDetailResponse(BaseModel):
    template: ComplianceTemplateResponse
    rules: list[ComplianceTemplateRuleResponse]
    covered_requirement_ids: list[uuid.UUID]


class ApplyTemplateRequest(BaseModel):
    policy_name: str = Field(alias="policyName", max_length=255, min_length=1)

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={"example": {"policyName": "GDPR Baseline Policy"}},
    )


class ApplyTemplateResponse(BaseModel):
    policy_id: uuid.UUID = Field(alias="policyId")
    version_id: str = Field(alias="versionId")

    model_config = ConfigDict(populate_by_name=True)


# -- Mapping / Traceability ---------------------------------------------


class RecordMappingRequest(BaseModel):
    policy_version_id: uuid.UUID
    article_id: uuid.UUID
    status: ComplianceStatus
    confidence: Decimal | None = Field(default=None, ge=0, le=1)
    recommendation: str | None = Field(default=None, max_length=2000)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "policy_version_id": "3f2a1c9e-4b7d-4e2a-9c1a-8f6e2d5b7a10",
                "article_id": "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
                "status": "COMPLIANT",
                "confidence": 0.92,
                "recommendation": None,
            }
        }
    )


class PolicyComplianceMappingResponse(BaseModel):
    id: uuid.UUID
    policy_version_id: uuid.UUID
    compliance_article_id: uuid.UUID
    status: ComplianceStatus
    confidence: Decimal | None
    recommendation: str | None
    created_at: datetime


class MappingTraceEntryResponse(BaseModel):
    mapping: PolicyComplianceMappingResponse
    requirement_reference: str
    requirement_title: str
    framework_code: str
    framework_name: str

    @classmethod
    def from_entry(cls, entry: MappingTraceEntry) -> "MappingTraceEntryResponse":
        return cls(
            mapping=PolicyComplianceMappingResponse(
                id=entry.mapping.id, policy_version_id=entry.mapping.policy_version_id,
                compliance_article_id=entry.mapping.compliance_article_id,
                status=entry.mapping.status, confidence=entry.mapping.confidence,
                recommendation=entry.mapping.recommendation, created_at=entry.mapping.created_at,
            ),
            requirement_reference=entry.article.article_number,
            requirement_title=entry.article.title,
            framework_code=entry.framework.code,
            framework_name=entry.framework.name,
        )


class PolicyTraceabilityResponse(BaseModel):
    items: list[MappingTraceEntryResponse]


# -- Assessment / Gap ----------------------------------------------------


class PerformAssessmentRequest(BaseModel):
    framework_id: uuid.UUID = Field(alias="frameworkId")
    assessment_type: AssessmentType = Field(alias="assessmentType", default=AssessmentType.AUTOMATIC)

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "frameworkId": "8a1b2c3d-4e5f-4a6b-9c7d-1e2f3a4b5c6d",
                "assessmentType": "AUTOMATIC",
            }
        },
    )


class ComplianceGapResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    assessment_id: uuid.UUID
    article_id: uuid.UUID
    severity: Severity
    description: str
    status: GapStatus


class ComplianceAssessmentResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "3f2a1c9e-4b7d-4e2a-9c1a-8f6e2d5b7a10",
                "workspace_id": "8a1b2c3d-4e5f-4a6b-9c7d-1e2f3a4b5c6d",
                "framework_id": "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
                "assessment_date": "2026-07-13T08:00:00Z",
                "assessment_type": "AUTOMATIC",
                "score": 78.5,
                "verdict": "PARTIALLY_COMPLIANT",
                "run_status": "COMPLETED",
            }
        }
    )

    id: uuid.UUID
    workspace_id: uuid.UUID
    framework_id: uuid.UUID
    assessment_date: datetime
    assessment_type: AssessmentType
    score: float | None
    verdict: ComplianceStatus | None
    run_status: str

    @classmethod
    def from_entity(cls, assessment: ComplianceAssessment) -> "ComplianceAssessmentResponse":
        overall = float(assessment.score) if assessment.score is not None else None
        return cls(
            id=assessment.id, workspace_id=assessment.workspace_id,
            framework_id=assessment.framework_id, assessment_date=assessment.assessment_date,
            assessment_type=assessment.assessment_type, score=overall,
            verdict=classify_score(overall) if overall is not None else None,
            run_status=assessment.status.value,
        )


class ComplianceAssessmentResultResponse(BaseModel):
    assessment: ComplianceAssessmentResponse
    gaps: list[ComplianceGapResponse]

    @classmethod
    def from_entities(
        cls, assessment: ComplianceAssessment, gaps: list[ComplianceGap]
    ) -> "ComplianceAssessmentResultResponse":
        return cls(
            assessment=ComplianceAssessmentResponse.from_entity(assessment),
            gaps=[ComplianceGapResponse.model_validate(gap) for gap in gaps],
        )


class ComplianceAssessmentListResponse(BaseModel):
    items: list[ComplianceAssessmentResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int


class UpdateGapStatusRequest(BaseModel):
    status: GapStatus

    model_config = ConfigDict(json_schema_extra={"example": {"status": "IN_PROGRESS"}})


# -- Gap Analysis ------------------------------------------------------


class GapAnalysisRequest(BaseModel):
    framework_id: uuid.UUID = Field(alias="frameworkId")

    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={"example": {"frameworkId": "8a1b2c3d-4e5f-4a6b-9c7d-1e2f3a4b5c6d"}},
    )


class GapAnalysisEntryResponse(BaseModel):
    requirement_reference: str
    requirement_title: str
    severity: Severity
    missing_control_names: list[str]
    recommendation: str

    @classmethod
    def from_entry(cls, entry: GapAnalysisEntry) -> "GapAnalysisEntryResponse":
        return cls(
            requirement_reference=entry.article.article_number,
            requirement_title=entry.article.title,
            severity=entry.severity,
            missing_control_names=[c.name for c in entry.missing_controls],
            recommendation=entry.recommendation,
        )


class GapAnalysisResponse(BaseModel):
    assessment_id: uuid.UUID
    missing_requirement_count: int
    missing_control_count: int
    entries: list[GapAnalysisEntryResponse]

    @classmethod
    def from_entries(
        cls, assessment_id: uuid.UUID, entries: list[GapAnalysisEntry]
    ) -> "GapAnalysisResponse":
        return cls(
            assessment_id=assessment_id,
            missing_requirement_count=len(entries),
            missing_control_count=sum(len(e.missing_controls) for e in entries),
            entries=[GapAnalysisEntryResponse.from_entry(e) for e in entries],
        )


# -- Compliance Score / Coverage -----------------------------------------


class ComplianceScoreResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "overall": 78.5,
                "covered_requirements": 33,
                "missing_requirements": 9,
                "total_requirements": 42,
            }
        }
    )

    overall: float
    covered_requirements: int
    missing_requirements: int
    total_requirements: int

    @classmethod
    def from_result(cls, result: ComplianceScoreResult) -> "ComplianceScoreResponse":
        return cls(
            overall=result.overall, covered_requirements=result.covered_requirements,
            missing_requirements=result.missing_requirements,
            total_requirements=result.total_requirements,
        )


class CoverageEntryResponse(BaseModel):
    requirement_reference: str
    requirement_title: str
    control_names: list[str]
    status: ComplianceStatus
    policy_version_id: uuid.UUID | None

    @classmethod
    def from_entry(cls, entry: CoverageEntry) -> "CoverageEntryResponse":
        return cls(
            requirement_reference=entry.article.article_number,
            requirement_title=entry.article.title,
            control_names=[c.name for c in entry.controls],
            status=entry.status,
            policy_version_id=entry.policy_version_id,
        )


class ComplianceCoverageResponse(BaseModel):
    items: list[CoverageEntryResponse]


# -- Evidence -----------------------------------------------------------


class ComplianceEvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    assessment_id: uuid.UUID | None
    evidence_type: EvidenceType
    title: str
    description: str | None
    file_name: str | None
    content_type: str | None
    size_bytes: int | None
    created_at: datetime


class ComplianceEvidenceListResponse(BaseModel):
    items: list[ComplianceEvidenceResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int
