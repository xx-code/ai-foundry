import json
import logging
from typing import Any
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from starlette import status

from app.api.dependencies import AgentServiceDep, CurrentUserIdDep
from app.api.schemas.agent import (
    AddAgentToolRequest,
    AgentTeamMemberResponse,
    AgentResponse,
    AgentRunResponse,
    AskAgentRequest,
    CreateAgentRequest,
    UpdateAgentRequest,
)
from app.api.schemas.base import CreatedResponse, ListResponse
from app.api.schemas.playbook import AgentPlaybookResponse
from app.application.services.dto.agent import AddAgentPlaybookDto

router = APIRouter(prefix="/agents", tags=["agents"])
logger = logging.getLogger(__name__)


@router.get("/", response_model=ListResponse[AgentResponse])
def get_agents(
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> ListResponse[AgentResponse]:
    agents = service.get_agents(UUID(user_id)).get_or_throw()
    return ListResponse(
        items=[AgentResponse.from_service(item) for item in agents.items],
        total=agents.total,
    )


@router.post("/", response_model=CreatedResponse, status_code=status.HTTP_201_CREATED)
def create_agent(
    request: CreateAgentRequest,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> CreatedResponse:
    created = service.register_agent(request.to_domain(user_id)).get_or_throw()
    return CreatedResponse.from_service(created)


@router.get("/{agent_id}", response_model=AgentResponse)
def get_agent(
    agent_id: str,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> AgentResponse:
    agent = service.get_agent(agent_id, user_id).get_or_throw()
    return AgentResponse.from_service(agent)


@router.put("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_agent(
    agent_id: str,
    request: UpdateAgentRequest,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> None:
    service.update_agent(request.to_domain(agent_id, user_id)).get_or_throw()


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_agent(
    agent_id: str,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> None:
    service.delete_agent(agent_id, user_id).get_or_throw()


@router.put("/{agent_id}/tool", status_code=status.HTTP_201_CREATED)
def add_tool(
    agent_id: str,
    request: AddAgentToolRequest,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> None:
    service.add_tool(request.to_domain(agent_id, user_id)).get_or_throw()


@router.delete("/{agent_id}/tool/{tool_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_tool(
    agent_id: str,
    tool_id: str,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> None:
    service.remove_tool(agent_id, tool_id, user_id).get_or_throw()


@router.get(
    "/{agent_id}/tools/{tool_id}/functions",
    response_model=ListResponse[dict[str, Any]],
)
def list_mcp_tool_functions(
    agent_id: UUID,
    tool_id: UUID,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> ListResponse[dict[str, Any]]:
    functions = service.list_tool_function_mcp(
        tool_id,
        agent_id,
        UUID(user_id),
    ).get_or_throw()
    return ListResponse(items=functions.items, total=functions.total)


@router.put(
    "/{agent_id}/sub-agents/{sub_agent_id}",
    status_code=status.HTTP_201_CREATED,
)
def add_sub_agent(
    agent_id: UUID,
    sub_agent_id: UUID,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> None:
    service.add_sub_agent(agent_id, sub_agent_id, UUID(user_id)).get_or_throw()


@router.delete("/{agent_id}/sub-agents/{sub_agent_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_sub_agent(
    agent_id: UUID,
    sub_agent_id: UUID,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> None:
    service.remove_sub_agent(agent_id, sub_agent_id, UUID(user_id)).get_or_throw()


@router.get(
    "/{agent_id}/team",
    response_model=ListResponse[AgentTeamMemberResponse],
)
def get_agent_team(
    agent_id: UUID,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> ListResponse[AgentTeamMemberResponse]:
    team = service.display_agent_team(agent_id, UUID(user_id)).get_or_throw()
    return ListResponse(
        items=[AgentTeamMemberResponse.from_service(member) for member in team.items],
        total=team.total,
    )


@router.get("/{agent_id}/playbooks", response_model=ListResponse[AgentPlaybookResponse])
def get_agent_playbooks(
    agent_id: UUID,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> ListResponse[AgentPlaybookResponse]:
    playbooks = service.get_agent_playbooks(agent_id, UUID(user_id)).get_or_throw()
    return ListResponse(
        items=[AgentPlaybookResponse.from_service(item) for item in playbooks.items],
        total=playbooks.total,
    )


@router.put("/{agent_id}/playbook/{playbook_id}", status_code=status.HTTP_201_CREATED)
def add_playbook(
    agent_id: UUID,
    playbook_id: UUID,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> None:
    service.add_playbook(AddAgentPlaybookDto(
        agent_id=agent_id,
        user_id=UUID(user_id),
        playbook_id=playbook_id,
    )).get_or_throw()


@router.delete("/{agent_id}/playbook/{agent_playbook_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_playbook(
    agent_id: UUID,
    agent_playbook_id: UUID,
    user_id: CurrentUserIdDep,
    service: AgentServiceDep,
) -> None:
    service.remove_playbook(UUID(user_id), agent_playbook_id).get_or_throw()


@router.post("/{agent_id}/run", response_model=AgentRunResponse)
def run_agent(
    agent_id: str,
    request: AskAgentRequest,
    _: CurrentUserIdDep,
    service: AgentServiceDep,
) -> AgentRunResponse:
    result = service.run_agent(request.to_domain(agent_id)).get_or_throw()
    return AgentRunResponse.from_service(result)


@router.post("/{agent_id}/stream-run", response_class=StreamingResponse)
def run_stream_agent(
    agent_id: str,
    request: AskAgentRequest,
    _: CurrentUserIdDep,
    service: AgentServiceDep,
) -> StreamingResponse:
    stream = service.run_agent_stream(request.to_domain(agent_id))

    def event_stream():
        try:
            for dto in stream:
                response = AgentRunResponse.from_service(dto)
                yield f"data: {response.model_dump_json()}\n\n"
        except Exception:
            logger.exception("agent stream failed")
            yield f'event: error\ndata: {json.dumps({"detail": "Agent stream failed."})}\n\n'

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
