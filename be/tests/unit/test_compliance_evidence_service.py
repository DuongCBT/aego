import uuid

import pytest

from application.services.compliance_evidence_service import ComplianceEvidenceService
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.value_objects.compliance import EvidenceType
from tests.fakes import FakeAuditLogRepository, FakeComplianceEvidenceRepository, FakeFileStorage

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    evidence_repo = FakeComplianceEvidenceRepository()
    storage = FakeFileStorage()
    audit = FakeAuditLogRepository()
    service = ComplianceEvidenceService(evidence_repo, storage, audit, max_size_bytes=1024)
    return service, evidence_repo, storage, audit


async def test_upload_evidence_with_file_persists_metadata_and_content(service_ctx):
    service, _repo, storage, audit = service_ctx

    evidence = await service.upload_evidence(
        WORKSPACE_ID, "Approval screenshot", ACTOR_ID,
        file_name="approval.png", content_type="image/png", content=b"fake-bytes",
    )

    assert evidence.storage_path in storage.saved
    assert storage.saved[evidence.storage_path] == b"fake-bytes"
    assert evidence.size_bytes == len(b"fake-bytes")
    assert "EVIDENCE_UPLOADED" in audit.actions()


async def test_upload_evidence_without_file_records_metadata_only(service_ctx):
    service, _repo, storage, _audit = service_ctx

    evidence = await service.upload_evidence(
        WORKSPACE_ID, "Manual attestation", ACTOR_ID, evidence_type=EvidenceType.MANUAL,
    )

    assert evidence.storage_path is None
    assert storage.saved == {}


async def test_upload_evidence_rejects_unsupported_content_type(service_ctx):
    service, *_ = service_ctx

    with pytest.raises(BusinessRuleViolationError):
        await service.upload_evidence(
            WORKSPACE_ID, "Malware?", ACTOR_ID, file_name="evil.exe",
            content_type="application/x-msdownload", content=b"x",
        )


async def test_upload_evidence_rejects_oversized_file(service_ctx):
    service, *_ = service_ctx

    with pytest.raises(BusinessRuleViolationError):
        await service.upload_evidence(
            WORKSPACE_ID, "Too big", ACTOR_ID, file_name="big.pdf",
            content_type="application/pdf", content=b"x" * 2000,
        )


async def test_delete_evidence_soft_deletes_and_removes_stored_file(service_ctx):
    service, repo, storage, audit = service_ctx
    evidence = await service.upload_evidence(
        WORKSPACE_ID, "To delete", ACTOR_ID, file_name="f.pdf",
        content_type="application/pdf", content=b"data",
    )

    await service.delete_evidence(WORKSPACE_ID, evidence.id, ACTOR_ID)

    with pytest.raises(EntityNotFoundError):
        await service.get_evidence(WORKSPACE_ID, evidence.id)
    assert evidence.storage_path not in storage.saved
    assert "EVIDENCE_DELETED" in audit.actions()


async def test_get_evidence_from_another_workspace_raises(service_ctx):
    service, *_ = service_ctx
    evidence = await service.upload_evidence(WORKSPACE_ID, "Mine", ACTOR_ID)

    with pytest.raises(EntityNotFoundError):
        await service.get_evidence(uuid.uuid4(), evidence.id)


async def test_list_evidence_excludes_deleted(service_ctx):
    service, *_ = service_ctx
    kept = await service.upload_evidence(WORKSPACE_ID, "Kept", ACTOR_ID)
    deleted = await service.upload_evidence(WORKSPACE_ID, "Deleted", ACTOR_ID)
    await service.delete_evidence(WORKSPACE_ID, deleted.id, ACTOR_ID)

    items, total = await service.list_evidence(WORKSPACE_ID)

    assert total == 1
    assert items[0].id == kept.id
