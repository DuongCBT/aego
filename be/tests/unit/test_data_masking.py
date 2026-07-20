from domain.services.data_masking import mask_email, mask_secrets_in_text, mask_token


def test_mask_email_keeps_first_char_and_domain():
    assert mask_email("john@company.com") == "j***@company.com"


def test_mask_email_short_local_part_still_masks():
    result = mask_email("ab@company.com")
    assert result.startswith("a")
    assert result.endswith("@company.com")
    assert "*" in result
    assert "ab@company.com" not in result


def test_mask_email_without_at_sign_masks_entirely():
    assert mask_email("not-an-email") == "*" * len("not-an-email")


def test_mask_email_empty_string():
    assert mask_email("") == "****"


def test_mask_token_keeps_short_prefix():
    assert mask_token("sk-abcdef123456", keep=4) == "sk-a" + "*" * (len("sk-abcdef123456") - 4)


def test_mask_token_shorter_than_keep_masks_fully():
    assert mask_token("abc", keep=4) == "***"


def test_mask_secrets_in_text_redacts_openai_style_key():
    text = "Request failed with api_key=sk-proj-abcdefghijklmnop invalid"
    masked = mask_secrets_in_text(text)
    assert "sk-proj-abcdefghijklmnop" not in masked
    assert "sk-" in masked  # prefix stays visible for triage
    assert "*" in masked


def test_mask_secrets_in_text_redacts_bearer_token():
    text = "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload.signature failed"
    masked = mask_secrets_in_text(text)
    assert "eyJhbGciOiJIUzI1NiJ9.payload.signature" not in masked


def test_mask_secrets_in_text_leaves_ordinary_text_untouched():
    text = "The model timed out after 30 seconds"
    assert mask_secrets_in_text(text) == text


def test_mask_secrets_in_text_redacts_multiple_secrets():
    text = "key1=sk-aaaaaaaaaaaa key2=AIzaBBBBBBBBBBBB"
    masked = mask_secrets_in_text(text)
    assert "sk-aaaaaaaaaaaa" not in masked
    assert "AIzaBBBBBBBBBBBB" not in masked
