import uuid
from abc import ABC, abstractmethod

from domain.entities.ai import AIConversation, AIMessage


class AIConversationRepository(ABC):
    """Conversation Memory: chat sessions + their messages, stored in
    MongoDB (ai_conversations / ai_messages collections)."""

    @abstractmethod
    async def add_conversation(self, conversation: AIConversation) -> AIConversation:
        """Returns the conversation with `id` populated."""

    @abstractmethod
    async def get_conversation(self, conversation_id: str) -> AIConversation | None: ...

    @abstractmethod
    async def list_conversations(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID
    ) -> list[AIConversation]: ...

    @abstractmethod
    async def update_conversation(self, conversation: AIConversation) -> None: ...

    @abstractmethod
    async def add_message(self, message: AIMessage) -> AIMessage:
        """Returns the message with `id` populated."""

    @abstractmethod
    async def list_messages(self, conversation_id: str) -> list[AIMessage]: ...
