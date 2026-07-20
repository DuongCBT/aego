from beanie import PydanticObjectId

from domain.entities.ai import AISuggestion
from domain.repositories.ai_suggestion_repository import AISuggestionRepository
from domain.value_objects.ai import SuggestionStatus, SuggestionType
from infrastructure.database.mongodb.documents.ai_suggestion_document import AISuggestionDocument


class MongoAISuggestionRepository(AISuggestionRepository):
    async def add(self, suggestion: AISuggestion) -> AISuggestion:
        document = AISuggestionDocument(
            policy_version_id=suggestion.policy_version_id,
            suggestion_type=suggestion.suggestion_type.value,
            status=suggestion.status.value,
            confidence=suggestion.confidence,
            content=suggestion.content,
            references=suggestion.references,
            created_at=suggestion.created_at,
        )
        await document.insert()
        suggestion.id = str(document.id)
        return suggestion

    async def get_by_id(self, suggestion_id: str) -> AISuggestion | None:
        document = await AISuggestionDocument.get(PydanticObjectId(suggestion_id))
        return _to_entity(document) if document else None

    async def list_by_policy_version(self, policy_version_id: str) -> list[AISuggestion]:
        documents = (
            await AISuggestionDocument.find(
                AISuggestionDocument.policy_version_id == policy_version_id
            )
            .sort(-AISuggestionDocument.created_at)
            .to_list()
        )
        return [_to_entity(d) for d in documents]

    async def update(self, suggestion: AISuggestion) -> None:
        if suggestion.id is None:
            return
        document = await AISuggestionDocument.get(PydanticObjectId(suggestion.id))
        if document is None:
            return
        document.status = suggestion.status.value
        await document.save()


def _to_entity(document: AISuggestionDocument) -> AISuggestion:
    return AISuggestion(
        id=str(document.id),
        policy_version_id=document.policy_version_id,
        suggestion_type=SuggestionType(document.suggestion_type),
        status=SuggestionStatus(document.status),
        content=document.content,
        created_at=document.created_at,
        confidence=document.confidence,
        references=document.references,
    )
