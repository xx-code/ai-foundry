from uuid import uuid4

import pytest
from langchain.messages import AIMessage, HumanMessage
from langchain.agents.structured_output import ToolStrategy

from app.api.schemas.agent import UpdateAgentRequest
from app.application.services.agents.agent import AgentService
from app.application.services.dto.agent import AskAgentDto
from app.domain.entities.agent import Agent
from app.domain.exception import ValidationException
from app.infra.persistence.sqlalchemy.models.agent import AgentModel


SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "integer"}},
    "required": ["answer"],
}


class _AgentRepository:
    def __init__(self, agent: Agent) -> None:
        self.agent = agent

    def get(self, agent_id):
        return self.agent if agent_id == self.agent.id else None


class _ChatSession:
    def __init__(self) -> None:
        self.saved_history = None

    def save_session(self, session_id, history):
        self.saved_history = history
        return session_id


def _configured_agent(output_schema: dict | None = SCHEMA) -> Agent:
    return Agent(
        user_id=uuid4(),
        name="structured",
        model_id=uuid4(),
        output_schema=output_schema,
    )


def _ask(agent: Agent) -> AskAgentDto:
    return AskAgentDto(
        agent_id=agent.id,
        message=HumanMessage("Give me an answer"),
        session_id="session-1",
    )


def test_agent_model_round_trips_output_schema():
    agent = _configured_agent()

    restored = AgentModel.from_domain(agent).to_domain()

    assert restored.output_schema == SCHEMA


def test_agent_response_format_uses_configured_json_schema():
    response_format = AgentService._agent_response_format({
        "name": "Answer",
        "schema": SCHEMA,
    })

    assert isinstance(response_format, ToolStrategy)
    assert response_format.schema["type"] == "object"
    assert response_format.schema["title"] == "Answer"


def test_agent_response_format_is_unset_without_schema():
    assert AgentService._agent_response_format(None) is None


def test_update_request_distinguishes_clearing_schema_from_omitting_it():
    clear_schema = UpdateAgentRequest(output_schema=None).to_domain("agent-id", "user-id")
    leave_unchanged = UpdateAgentRequest().to_domain("agent-id", "user-id")

    assert clear_schema.output_schema is None
    assert clear_schema.output_schema_provided is True
    assert leave_unchanged.output_schema_provided is False


def test_run_agent_returns_structured_response_and_saves_json_history():
    agent_entity = _configured_agent()
    service = object.__new__(AgentService)
    chat_session = _ChatSession()
    service._agent_repo = _AgentRepository(agent_entity)
    service._chat_session = chat_session

    class _CompiledAgent:
        def invoke(self, payload, context=None):
            return {
                "structured_response": {"answer": 42},
                "messages": [AIMessage(content="")],
            }

    service._prepare_agent = lambda ask: (_CompiledAgent(), [], {}, {})

    result = service.run_agent(_ask(agent_entity)).get_or_throw()

    assert result.response == {"answer": 42}
    assert chat_session.saved_history[-1].content == '{"answer": 42}'


def test_run_agent_rejects_structured_response_that_violates_schema():
    agent_entity = _configured_agent()
    service = object.__new__(AgentService)
    service._agent_repo = _AgentRepository(agent_entity)
    service._chat_session = _ChatSession()

    class _CompiledAgent:
        def invoke(self, payload, context=None):
            return {"structured_response": {"answer": "forty-two"}, "messages": []}

    service._prepare_agent = lambda ask: (_CompiledAgent(), [], {}, {})

    with pytest.raises(ValidationException) as exc:
        service.run_agent(_ask(agent_entity)).get_or_throw()

    assert exc.value.keyError == "AGENT_OUTPUT_SCHEMA_MISMATCH"


def test_streamed_agent_returns_structured_response_as_single_chunk():
    agent_entity = _configured_agent()
    service = object.__new__(AgentService)
    chat_session = _ChatSession()
    service._agent_repo = _AgentRepository(agent_entity)
    service._chat_session = chat_session

    class _CompiledAgent:
        def invoke(self, payload, context=None):
            return {
                "structured_response": {"answer": 42},
                "messages": [AIMessage(content="")],
            }

    service._prepare_agent = lambda ask: (_CompiledAgent(), [], {}, {})

    chunks = list(service.run_agent_stream(_ask(agent_entity)))

    assert len(chunks) == 1
    assert chunks[0].response == {"answer": 42}
    assert chat_session.saved_history[-1].content == '{"answer": 42}'
