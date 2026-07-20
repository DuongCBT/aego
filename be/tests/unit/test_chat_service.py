import uuid

import pytest

from application.services.chat_service import ChatService
from domain.exceptions.errors import EntityNotFoundError
from domain.services.prompt_templates import PromptTemplateRegistry
from domain.value_objects.ai import MessageRole
from tests.fakes import FakeAIConversationRepository, FakeAuditLogRepository, FakeModelProvider

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
USER_ID = uuid.uuid4()
OTHER_USER_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    conversations = FakeAIConversationRepository()
    model = FakeModelProvider()
    audit = FakeAuditLogRepository()
    service = ChatService(conversations, model, PromptTemplateRegistry(), audit)
    return service, conversations, model, audit


async def test_start_conversation_and_send_message_persists_both_turns(service_ctx):
    service, conversations, model, audit = service_ctx
    conversation = await service.start_conversation(WORKSPACE_ID, USER_ID, "PDPL question")
    assert conversation.id is not None

    model.queue_response("Here is the answer.")
    reply = await service.send_message(WORKSPACE_ID, USER_ID, conversation.id, "What is PDPL?", USER_ID)

    assert reply.role == MessageRole.ASSISTANT
    assert reply.content == "Here is the answer."

    history = await service.list_messages(WORKSPACE_ID, USER_ID, conversation.id)
    assert [m.role for m in history] == [MessageRole.USER, MessageRole.ASSISTANT]
    assert "AI_CHAT_MESSAGE" in audit.actions()


async def test_conversation_history_is_sent_to_the_model_on_next_turn(service_ctx):
    service, conversations, model, audit = service_ctx
    conversation = await service.start_conversation(WORKSPACE_ID, USER_ID, "Chat")

    model.queue_response("first reply")
    await service.send_message(WORKSPACE_ID, USER_ID, conversation.id, "first question", USER_ID)

    model.queue_response("second reply")
    await service.send_message(WORKSPACE_ID, USER_ID, conversation.id, "second question", USER_ID)

    second_request = model.requests[1]
    contents = [m.content for m in second_request.messages]
    assert contents == ["first question", "first reply", "second question"]


async def test_send_message_to_unknown_conversation_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.send_message(WORKSPACE_ID, USER_ID, "no-such-id", "hi", USER_ID)


async def test_cannot_access_another_users_conversation(service_ctx):
    service, *_ = service_ctx
    conversation = await service.start_conversation(WORKSPACE_ID, USER_ID, "Private")
    with pytest.raises(EntityNotFoundError):
        await service.send_message(WORKSPACE_ID, OTHER_USER_ID, conversation.id, "hi", OTHER_USER_ID)


async def test_cannot_access_conversation_from_another_workspace(service_ctx):
    service, *_ = service_ctx
    conversation = await service.start_conversation(WORKSPACE_ID, USER_ID, "Private")
    with pytest.raises(EntityNotFoundError):
        await service.send_message(OTHER_WORKSPACE_ID, USER_ID, conversation.id, "hi", USER_ID)


async def test_streaming_yields_chunks_and_persists_full_reply(service_ctx):
    service, conversations, model, audit = service_ctx
    conversation = await service.start_conversation(WORKSPACE_ID, USER_ID, "Streamed chat")
    model.queue_response("streamed response here")

    chunks = [
        chunk
        async for chunk in service.send_message_streaming(
            WORKSPACE_ID, USER_ID, conversation.id, "stream this", USER_ID
        )
    ]
    assert "".join(chunks).strip() == "streamed response here"

    history = await service.list_messages(WORKSPACE_ID, USER_ID, conversation.id)
    assert history[-1].role == MessageRole.ASSISTANT
    assert history[-1].content == "streamed response here "  # trailing space from word-join
    assert "AI_CHAT_MESSAGE" in audit.actions()


async def test_list_conversations_scoped_to_workspace_and_user(service_ctx):
    service, *_ = service_ctx
    await service.start_conversation(WORKSPACE_ID, USER_ID, "Mine")
    await service.start_conversation(WORKSPACE_ID, OTHER_USER_ID, "Not mine")
    await service.start_conversation(OTHER_WORKSPACE_ID, USER_ID, "Different workspace")

    mine = await service.list_conversations(WORKSPACE_ID, USER_ID)
    assert [c.title for c in mine] == ["Mine"]
