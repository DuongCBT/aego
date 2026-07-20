from pydantic import BaseModel

from domain.value_objects.data_classification import DataClassification


class DataClassificationEntryResponse(BaseModel):
    resource_type: str
    classification: DataClassification
    requires_encryption: bool
    requires_audit: bool
    requires_rbac: bool


class DataClassificationRegistryResponse(BaseModel):
    items: list[DataClassificationEntryResponse]
