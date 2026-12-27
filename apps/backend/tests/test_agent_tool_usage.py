from uuid import uuid4

from langchain.messages import AIMessage, AIMessageChunk, HumanMessage, ToolMessage

from app.application.services.agent import AgentService
from app.application.services.dto.agent import AskAgentDto


def test_non_streamed_agent_run_returns_tool_usage_from_result_messages():
    class FakeAgent:
        def invoke(self, *_args, **_kwargs):
            return {
                "messages": [
                    AIMessage(
                        content="",
                        tool_calls=[{
                            "name": "search",
                            "args": {"query": "weather"},
                            "id": "call-1",
                        }],
                    ),
                    ToolMessage(
                        content='{"temperature": 18}',
                        tool_call_id="call-1",
                        name="search",
                    ),
                    AIMessage(content="It is 18 degrees."),
                ],
            }

    class FakeChatSession:
        def save_session(self, session_id, _history):
            return session_id

    service = object.__new__(AgentService)
    service._prepare_agent = lambda _ask: (FakeAgent(), [], {}, {})
    service._chat_session = FakeChatSession()
    ask = AskAgentDto(
        agent_id=uuid4(),
        message=HumanMessage("What's the weather?"),
        session_id="session-1",
    )

    result = service.run_agent(ask).get_or_throw()

    assert result.tool_usage == [
        {
            "tool_name": "search",
            "arguments": {"query": "weather"},
            "status": "started",
        },
        {
            "tool_name": "search",
            "arguments": {"query": "weather"},
            "result": '{"temperature": 18}',
            "status": "completed",
        },
    ]


def test_streamed_tool_call_chunks_are_aggregated_and_returned_with_result():
    class FakeAgent:
        def stream(self, *_args, **_kwargs):
            yield AIMessageChunk(
                content="",
                tool_call_chunks=[{
                    "name": "search",
                    "args": '{"query":',
                    "id": "call-1",
                    "index": 0,
                }],
            ), {}
            yield AIMessageChunk(
                content="",
                tool_call_chunks=[{
                    "name": None,
                    "args": '"weather"}',
                    "id": None,
                    "index": 0,
                }],
            ), {}
            yield ToolMessage(
                content='{"temperature": 18}',
                tool_call_id="call-1",
                name="search",
            ), {}
            yield AIMessageChunk(content="It is 18 degrees."), {}

    class FakeChatSession:
        def save_session(self, session_id, _history):
            return session_id

    service = object.__new__(AgentService)
    service._prepare_agent = lambda _ask: (FakeAgent(), [], {}, {})
    service._chat_session = FakeChatSession()
    ask = AskAgentDto(
        agent_id=uuid4(),
        message=HumanMessage("What's the weather?"),
        session_id="session-1",
    )

    streamed = list(service.run_agent_stream(ask))

    assert streamed[0].response == "It is 18 degrees."
    assert streamed[-1].tool_usage == [
        {
            "tool_name": "search",
            "arguments": {"query": "weather"},
            "status": "started",
        },
        {
            "tool_name": "search",
            "arguments": {"query": "weather"},
            "result": '{"temperature": 18}',
            "status": "completed",
        },
    ]
