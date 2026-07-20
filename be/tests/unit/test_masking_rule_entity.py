import uuid

from domain.entities.masking_rule import MaskingRule

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


def test_create_defaults_enabled_true():
    rule = MaskingRule.create(WORKSPACE_ID, "Credit Card", "CREDIT_CARD", r"\d{16}", "****", ACTOR_ID)
    assert rule.is_enabled is True
    assert rule.use_token_vault is False
    assert rule.created_by == ACTOR_ID


def test_create_with_token_vault():
    rule = MaskingRule.create(
        WORKSPACE_ID, "SSN", "SSN", r"\d{3}-\d{2}-\d{4}", "XXX-XX-XXXX", ACTOR_ID, use_token_vault=True
    )
    assert rule.use_token_vault is True


def test_update_changes_only_given_fields():
    rule = MaskingRule.create(WORKSPACE_ID, "Credit Card", "CREDIT_CARD", r"\d{16}", "****", ACTOR_ID)
    other_actor = uuid.uuid4()
    rule.update(other_actor, name="Updated Name")
    assert rule.name == "Updated Name"
    assert rule.sensitive_type == "CREDIT_CARD"
    assert rule.updated_by == other_actor


def test_set_enabled_toggles_flag():
    rule = MaskingRule.create(WORKSPACE_ID, "Credit Card", "CREDIT_CARD", r"\d{16}", "****", ACTOR_ID)
    rule.set_enabled(False, ACTOR_ID)
    assert rule.is_enabled is False
    rule.set_enabled(True, ACTOR_ID)
    assert rule.is_enabled is True
