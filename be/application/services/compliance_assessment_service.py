import uuid
from decimal import Decimal

from domain.entities.audit_log import AuditLog
from domain.entities.compliance import ComplianceAssessment, ComplianceArticle, ComplianceControl, ComplianceGap
from domain.exceptions.errors import EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.compliance_assessment_repository import ComplianceAssessmentRepository
from domain.repositories.compliance_gap_repository import ComplianceGapRepository
from domain.repositories.compliance_reference_repository import (
    ComplianceArticleRepository,
    ComplianceControlRepository,
    ComplianceFrameworkRepository,
)
from domain.repositories.policy_compliance_repository import PolicyComplianceRepository
from domain.services.compliance_coverage import CoverageEntry, build_coverage
from domain.services.compliance_gap_analyzer import GapAnalysisEntry, analyze_gaps
from domain.services.compliance_score_calculator import ComplianceScoreResult, calculate_score
from domain.value_objects.compliance import AssessmentType, GapStatus

_MAX_FRAMEWORKS = 1000  # frameworks are a small, seed-maintained reference table


class ComplianceAssessmentService:
    """Orchestrates Compliance Assessment, Gap Analysis, Compliance Score and
    Policy Coverage (docs/06-api/06-compliance-api.md §14-§18). The scoring
    and comparison logic itself is pure (domain/services/
    compliance_score_calculator.py, compliance_gap_analyzer.py,
    compliance_coverage.py) — this service only loads the inputs those pure
    functions need and persists their results."""

    def __init__(
        self,
        assessment_repository: ComplianceAssessmentRepository,
        gap_repository: ComplianceGapRepository,
        mapping_repository: PolicyComplianceRepository,
        framework_repository: ComplianceFrameworkRepository,
        article_repository: ComplianceArticleRepository,
        control_repository: ComplianceControlRepository,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._assessments = assessment_repository
        self._gaps = gap_repository
        self._mappings = mapping_repository
        self._frameworks = framework_repository
        self._articles = article_repository
        self._controls = control_repository
        self._audit_logs = audit_log_repository

    # -- Assessment ------------------------------------------------------

    async def perform_assessment(
        self,
        workspace_id: uuid.UUID,
        framework_id: uuid.UUID,
        actor_id: uuid.UUID,
        assessment_type: AssessmentType = AssessmentType.AUTOMATIC,
    ) -> tuple[ComplianceAssessment, ComplianceScoreResult, list[ComplianceGap]]:
        assessment = ComplianceAssessment.start(workspace_id, framework_id, actor_id, assessment_type)
        await self._assessments.add(assessment)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "ComplianceAssessment", assessment.id, "ASSESSMENT_STARTED",
                {"frameworkId": str(framework_id)},
            )
        )

        articles, controls_by_article, latest_mapping_by_article = await self._load_inputs(
            workspace_id, framework_id
        )
        score = calculate_score(articles, controls_by_article, latest_mapping_by_article)
        gap_entries = analyze_gaps(articles, controls_by_article, latest_mapping_by_article)

        gaps: list[ComplianceGap] = []
        for entry in gap_entries:
            gap = ComplianceGap.create(
                assessment_id=assessment.id, article_id=entry.article.id,
                severity=entry.severity, description=entry.recommendation,
            )
            await self._gaps.add(gap)
            gaps.append(gap)

        assessment.complete(Decimal(str(score.overall)))
        await self._assessments.update(assessment)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "ComplianceAssessment", assessment.id, "ASSESSMENT_COMPLETED",
                {"score": score.overall, "gapCount": len(gaps)},
            )
        )
        return assessment, score, gaps

    async def get_assessment(
        self, workspace_id: uuid.UUID, assessment_id: uuid.UUID
    ) -> tuple[ComplianceAssessment, list[ComplianceGap]]:
        assessment = await self._assessments.get_by_id(workspace_id, assessment_id)
        if assessment is None:
            raise EntityNotFoundError("ComplianceAssessment", str(assessment_id))
        gaps = await self._gaps.list_by_assessment(assessment_id)
        return assessment, gaps

    async def list_assessments(
        self, workspace_id: uuid.UUID, *, page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceAssessment], int]:
        return await self._assessments.list_by_workspace(workspace_id, page=page, size=size)

    # -- Gap Analysis ------------------------------------------------------

    async def analyze_gaps_for_workspace(
        self, workspace_id: uuid.UUID, framework_id: uuid.UUID, actor_id: uuid.UUID,
    ) -> tuple[ComplianceAssessment, list[GapAnalysisEntry]]:
        """docs §18: compares current policies vs a selected regulation and
        returns missing controls/recommendations. Persists the same way a
        full assessment does (compliance_gaps.assessment_id is NOT NULL, so a
        gap can only exist attached to a run) but returns the richer,
        not-yet-persisted GapAnalysisEntry shape (includes recommendation
        text and the specific missing Control rows) rather than the bare
        ComplianceGap row."""
        articles, controls_by_article, latest_mapping_by_article = await self._load_inputs(
            workspace_id, framework_id
        )
        gap_entries = analyze_gaps(articles, controls_by_article, latest_mapping_by_article)
        score = calculate_score(articles, controls_by_article, latest_mapping_by_article)

        assessment = ComplianceAssessment.start(workspace_id, framework_id, actor_id, AssessmentType.AUTOMATIC)
        await self._assessments.add(assessment)
        for entry in gap_entries:
            gap = ComplianceGap.create(
                assessment_id=assessment.id, article_id=entry.article.id,
                severity=entry.severity, description=entry.recommendation,
            )
            await self._gaps.add(gap)
        assessment.complete(Decimal(str(score.overall)))
        await self._assessments.update(assessment)

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "ComplianceAssessment", assessment.id, "GAP_ANALYSIS_EXECUTED",
                {"frameworkId": str(framework_id), "gapCount": len(gap_entries)},
            )
        )
        return assessment, gap_entries

    async def update_gap_status(
        self, workspace_id: uuid.UUID, gap_id: uuid.UUID, target_status: GapStatus, actor_id: uuid.UUID,
    ) -> ComplianceGap:
        gap = await self._gaps.get_by_id(gap_id)
        if gap is None:
            raise EntityNotFoundError("ComplianceGap", str(gap_id))
        assessment = await self._assessments.get_by_id(workspace_id, gap.assessment_id)
        if assessment is None:
            raise EntityNotFoundError("ComplianceGap", str(gap_id))  # workspace-scoping guard

        gap.transition_to(target_status)
        await self._gaps.update(gap)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "ComplianceGap", gap.id, "GAP_STATUS_CHANGED", {"status": target_status.value}
            )
        )
        return gap

    # -- Compliance Score ---------------------------------------------------

    async def compliance_score(
        self, workspace_id: uuid.UUID, framework_id: uuid.UUID | None = None,
    ) -> ComplianceScoreResult:
        """docs §16: overall score. Scoped to one framework when framework_id
        is given, otherwise aggregated across every known framework."""
        framework_ids = (
            [framework_id] if framework_id is not None else await self._all_framework_ids()
        )
        results = []
        for fid in framework_ids:
            articles, controls_by_article, latest_mapping_by_article = await self._load_inputs(
                workspace_id, fid
            )
            results.append(calculate_score(articles, controls_by_article, latest_mapping_by_article))
        return _merge_scores(results)

    # -- Policy Coverage -----------------------------------------------------

    async def policy_coverage(
        self, workspace_id: uuid.UUID, framework_id: uuid.UUID | None = None,
    ) -> list[CoverageEntry]:
        """docs §17: coverage by Regulation/Requirement/Control/Policy."""
        framework_ids = (
            [framework_id] if framework_id is not None else await self._all_framework_ids()
        )
        entries: list[CoverageEntry] = []
        for fid in framework_ids:
            articles, controls_by_article, latest_mapping_by_article = await self._load_inputs(
                workspace_id, fid
            )
            entries.extend(build_coverage(articles, controls_by_article, latest_mapping_by_article))
        return entries

    # -- Shared loading --------------------------------------------------

    async def _load_inputs(self, workspace_id: uuid.UUID, framework_id: uuid.UUID):
        framework = await self._frameworks.get_by_id(framework_id)
        if framework is None:
            raise EntityNotFoundError("ComplianceFramework", str(framework_id))

        articles: list[ComplianceArticle] = await self._articles.list_by_framework(framework_id)
        article_ids = [article.id for article in articles]

        controls = await self._controls.list_by_articles(article_ids)
        controls_by_article: dict[uuid.UUID, list[ComplianceControl]] = {}
        for control in controls:
            controls_by_article.setdefault(control.article_id, []).append(control)

        mappings = await self._mappings.latest_by_workspace(workspace_id, article_ids)
        latest_mapping_by_article = {mapping.compliance_article_id: mapping for mapping in mappings}

        return articles, controls_by_article, latest_mapping_by_article

    async def _all_framework_ids(self) -> list[uuid.UUID]:
        frameworks, _ = await self._frameworks.list_all(size=_MAX_FRAMEWORKS)
        return [framework.id for framework in frameworks]


def _merge_scores(results: list[ComplianceScoreResult]) -> ComplianceScoreResult:
    if not results:
        return ComplianceScoreResult(0.0, 0, 0, 0, 0, 0)
    total_controls = sum(r.total_controls for r in results)
    satisfied_controls = sum(r.satisfied_controls for r in results)
    covered = sum(r.covered_requirements for r in results)
    total_requirements = sum(r.total_requirements for r in results)
    overall = round((satisfied_controls / total_controls) * 100, 2) if total_controls else 0.0
    return ComplianceScoreResult(
        overall=overall, covered_requirements=covered,
        missing_requirements=total_requirements - covered, total_requirements=total_requirements,
        satisfied_controls=satisfied_controls, total_controls=total_controls,
    )
