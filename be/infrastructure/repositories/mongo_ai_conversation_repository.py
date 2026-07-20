import uuid

from beanie import PydanticObjectId

from domain.entities.ai import AIConversation, AIMessage
from domain.repositories.ai_conversation_repository import AIConversationRepository
from domain.value_objects.ai import ConversationStatus, MessageRole
from infrastructure.database.mongodb.documents.ai_conversation_document import (
    AIConversationDocument,
)
from infrastructure.database.mongodb.documents.ai_message_document import AIMessageDocument


class MongoAIConversationRepository(AIConversationRepository):
    async def add_conversation(self, conversation: AIConversation) -> AIConversation:
        document = AIConversationDocument(
            workspace_id=str(conversation.workspace_id),
            user_id=str(conversation.user_id),
            title=conversation.title,
            status=conversation.status.value,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
        )
        await document.insert()
        conversation.id = str(document.id)
        return conversation

    async def get_conversation(self, conversation_id: str) -> AIConversation | None:
        document = await AIConversationDocument.get(PydanticObjectId(conversation_id))
        return _conversation_to_entity(document) if document else None

    async def list_conversations(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID
    ) -> list[AIConversation]:
        documents = (
            await AIConversationDocument.find(
                AIConversationDocument.workspace_id == str(workspace_id),
                AIConversationDocument.user_id == str(user_id),
            )
            .sort(-AIConversationDocument.updated_at)
            .to_list()
        )
        return [_conversation_to_entity(d) for d in documents]

    async def update_conversation(self, conversation: AIConversation) -> None:
        if conversation.id is None:
            return
        document = await AIConversationDocument.get(PydanticObjectId(conversation.id))
        if document is None:
            return
        document.title = conversation.title
        document.status = conversation.status.value
        document.updated_at = conversation.updated_at
        await document.save()

    async def add_message(self, message: AIMessage) -> AIMessage:
        document = AIMessageDocument(
            conversation_id=PydanticObjectId(message.conversation_id),
            role=message.role.value,
            content=message.content,
            tokens=message.tokens,
            citations=message.citations,
            created_at=message.created_at,
        )
        await document.insert()
        message.id = str(document.id)
        return message

    async def list_messages(self, conversation_id: str) -> list[AIMessage]:
        documents = (
            await AIMessageDocument.find(
                AIMessageDocument.conversation_id == PydanticObjectId(conversation_id)
            )
            .sort(+AIMessageDocument.created_at)
            .to_list()
        )
        return [_message_to_entity(d) for d in documents]


def _conversation_to_entity(document: AIConversationDocument) -> AIConversation:
    return AIConversation(
        id=str(document.id),
        workspace_id=uuid.UUID(document.workspace_id),
        user_id=uuid.UUID(document.user_id),
        title=document.title,
        status=ConversationStatus(document.status),
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


def _message_to_entity(document: AIMessageDocument) -> AIMessage:
    return AIMessage(
        id=str(document.id),
        conversation_id=str(document.conversation_id),
        role=MessageRole(document.role),
        content=document.content,
        created_at=document.created_at,
        tokens=document.tokens,
        citations=list(document.citations),
    )
