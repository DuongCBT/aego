from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from config.settings import get_settings
from infrastructure.database.mongodb.documents.ai_conversation_document import AIConversationDocument
from infrastructure.database.mongodb.documents.ai_message_document import AIMessageDocument
from infrastructure.database.mongodb.documents.ai_suggestion_document import AISuggestionDocument
from infrastructure.database.mongodb.documents.builder_document import BuilderDocument
from infrastructure.database.mongodb.documents.policy_document import PolicyDocument

_client: AsyncIOMotorClient | None = None


async def connect_to_mongo() -> None:
    global _client
    settings = get_settings()
    _client = AsyncIOMotorClient(settings.mongodb_uri)
    database = _client[settings.mongodb_db_name]
    await init_beanie(
        database=database,
        document_models=[
            PolicyDocument,
            BuilderDocument,
            AIConversationDocument,
            AIMessageDocument,
            AISuggestionDocument,
        ],
    )


async def close_mongo_connection() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None
