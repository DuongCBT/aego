"""Condition/Exception evaluators — the 'Expression' layer of the Rule
Engine. Each matcher takes the runtime value pulled from an Event and
decides whether a single Condition (or Exception, which shares the same
shape) matches. AND/OR/NOT combination and graph traversal live one layer up
in evaluation_engine.py; matchers here never see the graph, only one
condition + one event."""

import re
from datetime import date, datetime
from typing import Any

from domain.entities.builder import ConditionData, ExceptionData
from domain.repositories.dictionary_provider import DictionaryProvider
from domain.value_objects.builder import ConditionDataType, ConditionOperator
from domain.value_objects.sensitive_data_patterns import match_sensitive_data

Event = dict[str, Any]


async def evaluate_condition(
    condition: ConditionData | ExceptionData,
    event: Event,
    dictionary_provider: DictionaryProvider,
) -> bool:
    """A missing field in the event is treated as no-match, never an error —
    an evaluation engine that crashes on sparse input events is unusable."""
    if condition.field not in event:
        return False
    actual = event[condition.field]

    match condition.data_type:
        case ConditionDataType.REGEX:
            return _match_regex(condition.value, actual)
        case ConditionDataType.KEYWORD:
            return _match_keyword(condition.value, actual)
        case ConditionDataType.DICTIONARY:
            return await _match_dictionary(condition.value, actual, dictionary_provider)
        case ConditionDataType.SENSITIVE_DATA:
            return match_sensitive_data(condition.value, str(actual))
        case ConditionDataType.FILE_TYPE:
            return _match_file_type(condition.value, actual)
        case _:
            return _match_generic(condition.operator, condition.data_type, condition.value, actual)


def _match_regex(pattern: str, actual: Any) -> bool:
    try:
        return re.search(pattern, str(actual)) is not None
    except re.error:
        return False  # malformed pattern authored in the Builder - never crash evaluation


def _match_keyword(value_csv: str, actual: Any) -> bool:
    keywords = [k.strip().lower() for k in value_csv.split(",") if k.strip()]
    haystack = str(actual).lower()
    return any(keyword in haystack for keyword in keywords)


async def _match_dictionary(name: str, actual: Any, provider: DictionaryProvider) -> bool:
    terms = await provider.get_terms(name)
    if not terms:
        return False
    haystack = str(actual).lower()
    return any(term.lower() in haystack for term in terms)


def _match_file_type(value_csv: str, actual: Any) -> bool:
    allowed = {ext.strip().lower().lstrip(".") for ext in value_csv.split(",") if ext.strip()}
    text = str(actual).lower()
    extension = text.rsplit(".", 1)[-1] if "." in text else text
    return extension in allowed


_NUMERIC_OPERATORS = {ConditionOperator.GREATER_THAN, ConditionOperator.LESS_THAN}


def _match_generic(
    operator: ConditionOperator, data_type: ConditionDataType, expected: str, actual: Any
) -> bool:
    if operator == ConditionOperator.MATCHES_REGEX:
        return _match_regex(expected, actual)
    if operator in (ConditionOperator.IN, ConditionOperator.NOT_IN):
        allowed = {v.strip().lower() for v in expected.split(",") if v.strip()}
        is_in = str(actual).strip().lower() in allowed
        return is_in if operator == ConditionOperator.IN else not is_in
    if operator in (ConditionOperator.CONTAINS, ConditionOperator.NOT_CONTAINS):
        contains = expected.lower() in str(actual).lower()
        return contains if operator == ConditionOperator.CONTAINS else not contains

    coerced_actual = _coerce(data_type, actual)
    coerced_expected = _coerce(data_type, expected)
    if coerced_actual is None or coerced_expected is None:
        return False

    if operator == ConditionOperator.EQUALS:
        return coerced_actual == coerced_expected
    if operator == ConditionOperator.NOT_EQUALS:
        return coerced_actual != coerced_expected
    if operator in _NUMERIC_OPERATORS:
        try:
            return (
                coerced_actual > coerced_expected
                if operator == ConditionOperator.GREATER_THAN
                else coerced_actual < coerced_expected
            )
        except TypeError:
            return False  # e.g. comparing a bool/string that couldn't be coerced to a number/date
    return False  # pragma: no cover - exhaustive over ConditionOperator


def _coerce(data_type: ConditionDataType, raw: Any) -> Any:
    try:
        if data_type == ConditionDataType.NUMBER:
            return float(raw)
        if data_type == ConditionDataType.BOOLEAN:
            if isinstance(raw, bool):
                return raw
            return str(raw).strip().lower() in ("true", "1", "yes")
        if data_type == ConditionDataType.DATE:
            if isinstance(raw, (date, datetime)):
                return raw
            return datetime.fromisoformat(str(raw))
        return str(raw)
    except (ValueError, TypeError):
        return None
