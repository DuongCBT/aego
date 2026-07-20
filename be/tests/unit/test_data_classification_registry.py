from domain.services.data_classification_registry import (
    classify_resource,
    full_registry,
    requires_audit,
    requires_encryption,
    requires_rbac,
)
from domain.value_objects.data_classification import DataClassification


def test_known_resource_types_classified_per_docs_table():
    assert classify_resource("User") == DataClassification.CONFIDENTIAL
    assert classify_resource("Role") == DataClassification.INTERNAL
    assert classify_resource("Policy") == DataClassification.CONFIDENTIAL
    assert classify_resource("AuditLog") == DataClassification.CONFIDENTIAL
    assert classify_resource("RagDocument") == DataClassification.INTERNAL


def test_restricted_categories_never_downgraded():
    assert classify_resource("RefreshToken") == DataClassification.RESTRICTED
    assert classify_resource("PasswordHash") == DataClassification.RESTRICTED


def test_unknown_resource_type_defaults_to_internal():
    assert classify_resource("SomeFutureThing") == DataClassification.INTERNAL


def test_handling_requirements_by_classification():
    assert requires_encryption(DataClassification.RESTRICTED) is True
    assert requires_encryption(DataClassification.CONFIDENTIAL) is True
    assert requires_encryption(DataClassification.INTERNAL) is False
    assert requires_encryption(DataClassification.PUBLIC) is False

    assert requires_audit(DataClassification.RESTRICTED) is True
    assert requires_audit(DataClassification.INTERNAL) is False

    assert requires_rbac(DataClassification.PUBLIC) is False
    assert requires_rbac(DataClassification.INTERNAL) is True
    assert requires_rbac(DataClassification.CONFIDENTIAL) is True


def test_full_registry_returns_a_copy_not_the_live_dict():
    registry = full_registry()
    registry["User"] = DataClassification.PUBLIC
    assert classify_resource("User") == DataClassification.CONFIDENTIAL


def test_file_module_classified_confidential():
    assert classify_resource("File") == DataClassification.CONFIDENTIAL
    assert classify_resource("FileVersion") == DataClassification.CONFIDENTIAL
