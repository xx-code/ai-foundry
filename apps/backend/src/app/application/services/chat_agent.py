from collections.abc import Generator, Iterator
from dataclasses import dataclass

from langchain.messages import AIMessage, AIMessageChunk, HumanMessage
from langchain_core.runnables import Runnable, RunnableConfig, RunnableLambda

from app.application.services.chat_model_factory import ChatSetup
from app.application.services.chat_tools import run_tool
from app.application.services.dto.chat import ChatModelDto

MAX_TOOL_STEPS = 3

EMPTY_RESPONSE_PROMPT = (
    "Your previous response was empty. Based on the conversation and tool "
    "results, explain why you could not find a result. Do not call tools. "
    "Respond in the same language as the user's request."
)
TOOL_LIMIT_PROMPT = (
    "You could not provide a result after three tool steps. Based on the "
    "conversation and tool results, explain why you found nothing. Do not "
    "call tools. Respond in the same language as the user's request."
)
FALLBACK_ANSWER = "I could not find a result, and the model did not provide an explanation."


@dataclass
class ChatRun:
    """State of a single request."""

    conversation: list
    session_id: str
    streaming: bool
    answer: AIMessage | None = None


def build_chat_agent(setup: ChatSetup) -> Runnable[ChatRun, ChatModelDto]:
    """Model -> tools -> model loop. Consume it with .stream()."""

    def event(run: ChatRun, response="", usage=None, tool_usage=None) -> ChatModelDto:
        return ChatModelDto(
            response=response,
            session_id=run.session_id,
            usage_info=usage,
            tool_usage=tool_usage,
        )

    def call_model(
        model: Runnable, run: ChatRun, config: RunnableConfig
    ) -> Generator[ChatModelDto, None, AIMessage]:
        if not run.streaming:
            return model.invoke(run.conversation, config=config)

        full: AIMessageChunk | None = None
        for chunk in model.stream(run.conversation, config=config):
            full = chunk if full is None else full + chunk
            yield event(run, chunk.content, chunk.usage_metadata)
        return full if full is not None else AIMessageChunk(content="")

    def call_tools(
        response: AIMessage, run: ChatRun, config: RunnableConfig
    ) -> Iterator[ChatModelDto]:
        run.conversation.append(response)
        for call in response.tool_calls:
            usage = {
                "tool_name": call["name"],
                "arguments": call.get("args") or {},
            }
            yield event(run, tool_usage={**usage, "status": "started"})

            message, status = run_tool(
                setup.tools.get(call["name"]), call, config)
            run.conversation.append(message)
            yield event(run, tool_usage={**usage, "result": message.content, "status": status})

    def to_history(response: AIMessage) -> AIMessage:
        """Drop unanswered tool calls and chunk types before saving."""
        if response.tool_calls or isinstance(response, AIMessageChunk):
            return AIMessage(content=response.content)
        return response

    def explain(
        prompt: str, run: ChatRun, config: RunnableConfig
    ) -> Generator[ChatModelDto, None, AIMessage]:
        run.conversation.append(HumanMessage(content=prompt))
        response = yield from call_model(setup.plain_model, run, config)
        if response.content:
            return response

        if run.streaming:
            yield event(run, FALLBACK_ANSWER)
        return AIMessage(content=FALLBACK_ANSWER)

    def agent(run: ChatRun, config: RunnableConfig) -> Iterator[ChatModelDto]:
        response = yield from call_model(setup.model, run, config)

        for _ in range(MAX_TOOL_STEPS):
            if not (setup.tools and response.tool_calls):
                break
            yield from call_tools(response, run, config)
            response = yield from call_model(setup.model, run, config)

        limit_reached = bool(setup.tools and response.tool_calls)
        response = to_history(response)
        run.conversation.append(response)

        if limit_reached or not response.content:
            prompt = TOOL_LIMIT_PROMPT if limit_reached else EMPTY_RESPONSE_PROMPT
            response = to_history((yield from explain(prompt, run, config)))
            run.conversation.append(response)

        run.answer = response

    return RunnableLambda(agent, name="chat_agent")
