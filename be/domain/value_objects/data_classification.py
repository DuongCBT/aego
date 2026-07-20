from enum import StrEnum


class DataClassification(StrEnum):
    """docs/07-security/04-data-classification.md §4."""

    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    CONFIDENTIAL = "CONFIDENTIAL"
    RESTRICTED = "RESTRICTED"
