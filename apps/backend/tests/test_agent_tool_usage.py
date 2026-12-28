from uuid import uuid4

from langchain.messages import AIMessage, AIMessageChunk, HumanMessage, ToolMessage

from app.application.services.agents.agent import AgentService
from app.application.services.dto.agent import AskAgentDto
from app.domain.entities.agent import Agent


def _agent_repository(agent_id):
    class _Repository:
        def get(self, requested_id):
            if requested_id != agent_id:
                return None
            return Agent(
                id=agent_id,
                user_id=uuid4(),
                name="agent",
                model_id=uuid4(),
            )

    return _Repository()


def test_non_streamed_agent_run_returns_tool_usage_from_result_messages():
    class FakeAgent:
        def invoke(self, payload, **kwargs):
            assert payload == {}
            assert kwargs["context"] == {}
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
        def get_conversation_session(self, session_id):
            assert session_id == "session-1"
            return []

        def save_session(self, session_id, history):
            assert isinstance(history, list)
            return session_id

    service = object.__new__(AgentService)
    agent_id = uuid4()
    def fake_prepare(ask, response_format=None, agent_path=None):
        assert ask.session_id == "session-1"
        assert response_format is None
        assert agent_path is None
        return FakeAgent(), [], {}, {}

    setattr(service, "_prepare_agent", fake_prepare)
    setattr(service, "_chat_session", FakeChatSession())
    setattr(service, "_agent_repo", _agent_repository(agent_id))
    ask = AskAgentDto(
        agent_id=agent_id,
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
        def stream(self, payload, **kwargs):
            assert payload == {}
            assert kwargs["stream_mode"] == "messages"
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
        def get_conversation_session(self, session_id):
            assert session_id == "session-1"
            return []

        def save_session(self, session_id, history):
            assert isinstance(history, list)
            return session_id

    service = object.__new__(AgentService)
    agent_id = uuid4()
    def fake_prepare(ask, response_format=None, agent_path=None):
        assert ask.session_id == "session-1"
        assert response_format is None
        assert agent_path is None
        return FakeAgent(), [], {}, {}

    setattr(service, "_prepare_agent", fake_prepare)
    setattr(service, "_chat_session", FakeChatSession())
    setattr(service, "_agent_repo", _agent_repository(agent_id))
    ask = AskAgentDto(
        agent_id=agent_id,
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
