from uuid import uuid4

import pytest
from langchain.messages import AIMessage

from app.application.adapters.runners import ExecutionResult
from app.application.services.agents.agent import AgentService
from app.domain.entities.task import Task
from app.domain.exception import ValidationException
from app.infra.runners.task_runner import AgentTaskRunner


SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "integer"}},
    "required": ["answer"],
}


def _task() -> Task:
    return Task(
        user_id=uuid4(),
        name="sum",
        agent_id=uuid4(),
        input={"a": 2, "b": 2},
        output_schema=SCHEMA,
    )


def _task_from_schema(output_schema: dict) -> Task:
    return Task(
        user_id=uuid4(),
        name="sum",
        agent_id=uuid4(),
        input={"a": 2, "b": 2},
        output_schema=output_schema,
    )


def _agent_service_with_fake_prepare(result: dict) -> AgentService:
    service = object.__new__(AgentService)

    class FakeAgent:
        def invoke(self, payload, context=None):
            assert payload
            assert context is not None
            return result

    def fake_prepare(ask, response_format=None):
        assert ask.agent_id
        assert response_format is not None
        return FakeAgent(), [], {"messages": []}, {"agent_id": str(ask.agent_id)}

    setattr(service, "_prepare_agent", fake_prepare)
    return service


def test_run_task_returns_structured_output():
    service = _agent_service_with_fake_prepare({"structured_response": {"answer": 4}})
    result = service.run_task(_task()).get_or_throw()
    assert result == {"answer": 4}


def test_run_task_parses_json_text_when_structured_response_missing():
    service = _agent_service_with_fake_prepare({"messages": [AIMessage(content='{"answer": 4}')]})
    result = service.run_task(_task()).get_or_throw()
    assert result == {"answer": 4}


def test_run_task_rejects_output_not_matching_schema():
    service = _agent_service_with_fake_prepare({"structured_response": {"answer": "four"}})
    with pytest.raises(ValidationException) as exc:
        service.run_task(_task()).get_or_throw()
    assert exc.value.keyError == "TASK_OUTPUT_SCHEMA_MISMATCH"


def test_run_task_unwraps_langchain_style_output_schema():
    captured = {}

    service = object.__new__(AgentService)

    class FakeAgent:
        def invoke(self, payload, context=None):
            assert payload
            assert context is not None
            return {"structured_response": {"answer": 4}}

    def fake_prepare(ask, response_format=None):
        assert ask.agent_id
        captured["schema"] = response_format.schema  # type: ignore
        return FakeAgent(), [], {"messages": []}, {"agent_id": str(ask.agent_id)}

    setattr(service, "_prepare_agent", fake_prepare)
    task = _task_from_schema({"name": "Answer", "schema": SCHEMA})

    assert service.run_task(task).get_or_throw() == {"answer": 4}
    assert captured["schema"]["type"] == "object"
    assert captured["schema"]["title"] == "Answer"
    assert "schema" not in captured["schema"]


def test_task_runner_wraps_success_and_failure():
    ok = AgentTaskRunner(_agent_service_with_fake_prepare({"structured_response": {"answer": 4}})).run(_task())
    assert ok == ExecutionResult(status="SUCCEEDED", output={"answer": 4})

    failing = AgentTaskRunner(
        _agent_service_with_fake_prepare({"messages": [AIMessage(content="not json")]})
        ).run(_task())
    assert failing.status == "FAILED"
    assert failing.output is None
    assert "TASK_OUTPUT_INVALID" in (failing.error or "")


def test_task_runner_logs_truncated_output_preview(caplog):
    caplog.set_level("INFO", logger="app.infra.runners.task_runner")
    output = {"answer": "x" * 1500}
    task = _task_from_schema(
        {
            "type": "object",
            "properties": {"answer": {"type": "string"}},
            "required": ["answer"],
        }
    )
    runner = AgentTaskRunner(
        _agent_service_with_fake_prepare({"structured_response": output})
    )

    result = runner.run(task)

    assert result == ExecutionResult(status="SUCCEEDED", output=output)
    assert "output_preview=" in caplog.text
    assert "[truncated]" in caplog.text
    assert "x" * 1500 not in caplog.text
