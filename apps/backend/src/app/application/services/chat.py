from collections.abc import Iterator

from langchain.messages import SystemMessage
from langchain_core.runnables import RunnableConfig

from app.application.adapters.chat_temporal_session import ChatTemporalSession
from app.application.services.ai_provider_key import AiProviderKeyService
from app.application.services.ai_tool import AiToolService
from app.application.services.chat_agent import ChatRun, build_chat_agent
from app.application.services.chat_callbacks import ChatLoggingCallback
from app.application.services.chat_model_factory import ChatModelFactory, ChatSetup
from app.application.services.dto.base import Result
from app.application.services.dto.chat import AskModelDto, ChatModelDto
from app.application.services.model import ModelService
from app.domain.repositories.unit_of_work import UnitOfWork


class ChatService:

    def __init__(
        self,
        model_service: ModelService,
        ai_provider_key_service: AiProviderKeyService,
        chat_temporal_session: ChatTemporalSession,
        ai_tool_service: AiToolService,
        uow: UnitOfWork,
    ) -> None:
        self._model_factory = ChatModelFactory(
            model_service, ai_provider_key_service, ai_tool_service)
        self._sessions = chat_temporal_session
        self._uow = uow

    def chat_model(self, ask: AskModelDto) -> Result[ChatModelDto]:
        try:
            setup = self._model_factory.create(ask.model_id)
            run = self._start_run(setup, ask, ask.session_id, streaming=False)

            events = build_chat_agent(setup).stream(run, config=self._config())
            tool_usage = [e.tool_usage for e in events if e.tool_usage]
            session_id = self._sessions.save_session(
                ask.session_id, run.conversation)

            return Result.success(ChatModelDto(
                response=run.answer.content, 
                session_id=session_id,
                usage_info=run.answer.usage_metadata,
                tool_usage=tool_usage or None,
            ))
        except Exception as e:
            return Result.fail(e)

    def stream_chat_with_model(self, ask: AskModelDto) -> Iterator[ChatModelDto]:
        setup = self._model_factory.create(ask.model_id)
        # Save first so a new conversation has an id to send with the first event.
        history = self._sessions.get_conversation_session(ask.session_id)
        session_id = self._sessions.save_session(ask.session_id, history)
        run = self._start_run(setup, ask, session_id,
                              streaming=True, history=history)

        yield ChatModelDto(response="", session_id=session_id, usage_info=None)
        yield from build_chat_agent(setup).stream(run, config=self._config())
        self._sessions.save_session(session_id, run.conversation)

    def _start_run(
        self,
        setup: ChatSetup,
        ask: AskModelDto,
        session_id: str,
        streaming: bool,
        history: list | None = None,
    ) -> ChatRun:
        if history is None:
            history = self._sessions.get_conversation_session(session_id)
        if not history and setup.instruction.strip():
            history.append(SystemMessage(setup.instruction))
        history.append(ask.message)
        return ChatRun(conversation=history, session_id=session_id, streaming=streaming)

    @staticmethod
    def _config() -> RunnableConfig:
        return {"callbacks": [ChatLoggingCallback()]}
