import pytest

from domain.entities.builder import ConditionData
from domain.services.rule_matchers import evaluate_condition
from domain.value_objects.builder import ConditionDataType, ConditionOperator
from infrastructure.repositories.in_memory_dictionary_provider import InMemoryDictionaryProvider

PROVIDER = InMemoryDictionaryProvider()


def _condition(field, operator, value, data_type):
    return ConditionData(field=field, operator=operator, value=value, data_type=data_type)


async def test_missing_field_never_matches():
    c = _condition("missing", ConditionOperator.EQUALS, "x", ConditionDataType.STRING)
    assert not await evaluate_condition(c, {}, PROVIDER)


@pytest.mark.parametrize(
    "operator,expected,actual,should_match",
    [
        (ConditionOperator.EQUALS, "Confidential", "Confidential", True),
        (ConditionOperator.EQUALS, "Confidential", "Public", False),
        (ConditionOperator.NOT_EQUALS, "Confidential", "Public", True),
        (ConditionOperator.CONTAINS, "conf", "This is Confidential data", True),
        (ConditionOperator.NOT_CONTAINS, "secret", "This is Confidential data", True),
        (ConditionOperator.IN, "a,b,c", "b", True),
        (ConditionOperator.IN, "a,b,c", "z", False),
        (ConditionOperator.NOT_IN, "a,b,c", "z", True),
    ],
)
async def test_generic_string_operators(operator, expected, actual, should_match):
    c = _condition("field", operator, expected, ConditionDataType.STRING)
    assert await evaluate_condition(c, {"field": actual}, PROVIDER) is should_match


@pytest.mark.parametrize(
    "operator,expected,actual,should_match",
    [
        (ConditionOperator.GREATER_THAN, "100", 150, True),
        (ConditionOperator.GREATER_THAN, "100", 50, False),
        (ConditionOperator.LESS_THAN, "100", 50, True),
        (ConditionOperator.EQUALS, "100", 100, True),
    ],
)
async def test_numeric_operators(operator, expected, actual, should_match):
    c = _condition("size", operator, expected, ConditionDataType.NUMBER)
    assert await evaluate_condition(c, {"size": actual}, PROVIDER) is should_match


async def test_numeric_operator_on_non_numeric_value_fails_gracefully():
    c = _condition("size", ConditionOperator.GREATER_THAN, "100", ConditionDataType.NUMBER)
    assert not await evaluate_condition(c, {"size": "not-a-number"}, PROVIDER)


async def test_boolean_coercion():
    c = _condition("flag", ConditionOperator.EQUALS, "true", ConditionDataType.BOOLEAN)
    assert await evaluate_condition(c, {"flag": "TRUE"}, PROVIDER)
    assert await evaluate_condition(c, {"flag": True}, PROVIDER)
    assert not await evaluate_condition(c, {"flag": "false"}, PROVIDER)


async def test_date_comparison():
    c = _condition("createdAt", ConditionOperator.GREATER_THAN, "2024-01-01", ConditionDataType.DATE)
    assert await evaluate_condition(c, {"createdAt": "2024-06-01"}, PROVIDER)
    assert not await evaluate_condition(c, {"createdAt": "2023-01-01"}, PROVIDER)


async def test_regex_matcher():
    c = _condition("content", ConditionOperator.EQUALS, r"\d{3}-\d{2}-\d{4}", ConditionDataType.REGEX)
    assert await evaluate_condition(c, {"content": "call 123-45-6789 now"}, PROVIDER)
    assert not await evaluate_condition(c, {"content": "no ssn here"}, PROVIDER)


async def test_malformed_regex_never_raises():
    c = _condition("content", ConditionOperator.EQUALS, "(unclosed", ConditionDataType.REGEX)
    assert not await evaluate_condition(c, {"content": "anything"}, PROVIDER)


async def test_keyword_matcher_is_case_insensitive_any_match():
    c = _condition("body", ConditionOperator.EQUALS, "urgent, confidential", ConditionDataType.KEYWORD)
    assert await evaluate_condition(c, {"body": "This is URGENT news"}, PROVIDER)
    assert not await evaluate_condition(c, {"body": "This is routine news"}, PROVIDER)


async def test_dictionary_matcher_uses_provider():
    c = _condition("body", ConditionOperator.EQUALS, "restricted-terms", ConditionDataType.DICTIONARY)
    assert await evaluate_condition(c, {"body": "marked Do-Not-Distribute please"}, PROVIDER)
    assert not await evaluate_condition(c, {"body": "totally normal email"}, PROVIDER)


async def test_dictionary_matcher_unknown_dictionary_never_matches():
    c = _condition("body", ConditionOperator.EQUALS, "no-such-dictionary", ConditionDataType.DICTIONARY)
    assert not await evaluate_condition(c, {"body": "anything at all"}, PROVIDER)


async def test_sensitive_data_matcher():
    c = _condition("content", ConditionOperator.EQUALS, "SSN", ConditionDataType.SENSITIVE_DATA)
    assert await evaluate_condition(c, {"content": "my ssn is 123-45-6789"}, PROVIDER)
    assert not await evaluate_condition(c, {"content": "no sensitive data"}, PROVIDER)


async def test_sensitive_data_matcher_unknown_pattern_never_matches():
    c = _condition("content", ConditionOperator.EQUALS, "NOT_A_REAL_PATTERN", ConditionDataType.SENSITIVE_DATA)
    assert not await evaluate_condition(c, {"content": "123-45-6789"}, PROVIDER)


@pytest.mark.parametrize(
    "allowed,filename,should_match",
    [
        ("pdf,docx", "quarterly-report.pdf", True),
        ("pdf,docx", "quarterly-report.PDF", True),
        ("pdf,docx", "quarterly-report.xlsx", False),
        ("pdf", "pdf", True),  # bare extension, no dot
    ],
)
async def test_file_type_matcher(allowed, filename, should_match):
    c = _condition("fileName", ConditionOperator.EQUALS, allowed, ConditionDataType.FILE_TYPE)
    assert await evaluate_condition(c, {"fileName": filename}, PROVIDER) is should_match
