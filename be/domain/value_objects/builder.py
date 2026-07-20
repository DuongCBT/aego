from enum import StrEnum


class NodeType(StrEnum):
    """React Flow's node.type discriminator. Values are lowercase to match
    the custom node component names the frontend registers with React Flow.
    Trigger and Action are not named explicitly in the request that spawned
    this module, but are included because a Rule is invalid without them
    (BR-RULE-003: 'every Rule must contain >=1 Condition and >=1 Action')."""

    TRIGGER = "trigger"
    CONDITION = "condition"
    OPERATOR = "operator"
    ACTION = "action"
    EXCEPTION = "exception"


class OperatorKind(StrEnum):
    AND = "AND"
    OR = "OR"
    NOT = "NOT"


class ConditionOperator(StrEnum):
    EQUALS = "EQUALS"
    NOT_EQUALS = "NOT_EQUALS"
    CONTAINS = "CONTAINS"
    NOT_CONTAINS = "NOT_CONTAINS"
    GREATER_THAN = "GREATER_THAN"
    LESS_THAN = "LESS_THAN"
    MATCHES_REGEX = "MATCHES_REGEX"
    IN = "IN"
    NOT_IN = "NOT_IN"


class ConditionDataType(StrEnum):
    """docs/03-domain/01-domain-model.md: 'Data types: String, Number,
    Boolean, Date, Classification, Location, Regex'. KEYWORD/DICTIONARY/
    SENSITIVE_DATA/FILE_TYPE extend that list for the Rule Engine — each
    selects a distinct matcher strategy (domain/services/rule_matchers.py)."""

    STRING = "STRING"
    NUMBER = "NUMBER"
    BOOLEAN = "BOOLEAN"
    DATE = "DATE"
    CLASSIFICATION = "CLASSIFICATION"
    LOCATION = "LOCATION"
    REGEX = "REGEX"
    KEYWORD = "KEYWORD"
    DICTIONARY = "DICTIONARY"
    SENSITIVE_DATA = "SENSITIVE_DATA"
    FILE_TYPE = "FILE_TYPE"


class ActionKind(StrEnum):
    """docs/03-domain business-rules: 'Supported Action types: Allow, Block,
    Notify, Encrypt, Quarantine, Require Approval, Log'."""

    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    NOTIFY = "NOTIFY"
    ENCRYPT = "ENCRYPT"
    QUARANTINE = "QUARANTINE"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"
    LOG = "LOG"
