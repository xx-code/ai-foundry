import logging
from functools import lru_cache
from typing import Annotated, Iterator

from app.application.adapters.ai_code_interpretor_tool import AiCodeInterpretorTool
from app.application.adapters.ai_web_tool import AiWebTool
from app.application.adapters.mcp_client_tool import McpClientTool
from app.application.services.ai_tool import AiToolService
from app.infra.adapters.ai_code_interpretor_tool import CapsuleAiCodeInterpretor
from app.infra.adapters.ai_web_tool import DiffBotAiWebTool
from app.infra.adapters.auth0_jwt_token_adapter import Auth0JwtTokenService
from cachetools import TTLCache

from app.application.adapters.chat_temporal_session import ChatTemporalSession
from app.application.adapters.agent_hierarchy import AgentHierarchyAdapter
from app.application.services.chat import ChatService
from app.application.services.agents.agent import AgentService
from app.application.services.playbook import PlaybookService
from app.application.services.task import TaskService
from app.application.services.trigger import TriggerService
from app.domain.repositories.model_repository import ModelRepository
from app.infra.adapters.chat_temporal_session import ChatTemporalSessionTTLCache
from app.infra.persistence.sqlalchemy.repositories.model import SqlAlchemyModelRepository
from app.infra.persistence.sqlalchemy.repositories.model_tool import (
    SqlAlchemyModelToolRepository,
)
from app.infra.persistence.sqlalchemy.repositories.agent import SqlAlchemyAgentRepository
from app.infra.persistence.sqlalchemy.repositories.agent_tool import SqlAlchemyAgentToolRepository
from app.infra.persistence.sqlalchemy.repositories.agent_playbook import SqlAlchemyAgentPlaybookRepository
from app.infra.persistence.sqlalchemy.repositories.playbook import SqlAlchemyPlaybookRepository
from app.infra.persistence.sqlalchemy.repositories.trigger import SqlAlchemyTriggerRepository
from app.infra.persistence.sqlalchemy.repositories.trigger_run import SqlAlchemyTriggerRunRepository
from app.infra.persistence.sqlalchemy.repositories.task import SqlAlchemyTaskRepository
from app.infra.persistence.sqlalchemy.repositories.workflow import SqlAlchemyWorkflowRepository
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.application.adapters.audit_logger import AuditLogger
from app.application.adapters.crypto import Crypto
from app.application.adapters.cron_translator import CronTranslator
from app.application.adapters.model_adapter import ProviderAiModelRepository
from app.application.adapters.password_hasher import PasswordHasher
from app.application.adapters.token_adapter import TokenAdapter
from app.application.services.ai_provider_key import AiProviderKeyService
from app.application.services.model import ModelService
from app.application.services.user import UserService
from app.application.services.user_mcp_tool import UserMcpToolServerService
from app.domain.entities.ai_provider_key import AiProviderKey
from app.domain.entities.audit import Audit
from app.domain.entities.agent import Agent
from app.domain.entities.agent_playbook import AgenPlaybook
from app.domain.entities.agent_tool import AgentTool
from app.domain.entities.model_tool import ModelTool
from app.domain.entities.playbook import Playbook
from app.domain.entities.user_mcp_server import UserMcpServer
from app.domain.entities.trigger import Trigger
from app.domain.entities.trigger_run import TriggerRun
from app.domain.entities.task import Task
from app.domain.entities.workflow import Workflow
from app.domain.repositories.repository import Repository
from app.domain.repositories.unit_of_work import UnitOfWork
from app.domain.repositories.user_password_repository import UserPasswordRepository
from app.domain.repositories.user_repository import UserRepository
from app.infra.adapters.audit_logger_adapter import AuditLoggerAdapter
from app.infra.adapters.agent_hierarchy import RepositoryAgentHierarchyAdapter
from app.infra.adapters.crypto import CryptoAdpater
from app.infra.adapters.cron_translator import CroniterCronTranslator
from app.infra.adapters.jwt_token_adapter import JwtTokenService
from app.infra.adapters.provider_model_adapter import FactoryProviderAiModelRepository
from app.infra.config import Settings, get_settings
from app.infra.adapters.password_hasher import ScryptPasswordHasher
from app.infra.runners.task_runner import AgentTaskRunner
from app.infra.runners.workflow_runner import PlaceholderWorkflowRunner
from app.application.adapters.runners import TaskRunner, WorkflowRunner
from app.infra.persistence.sqlalchemy.database import Database
from app.infra.persistence.sqlalchemy.repositories.ai_provider import SqlAlchemyAiProviderkeyRepository
from app.infra.persistence.sqlalchemy.repositories.audit import SqlAlchemyAuditRepository
from app.infra.persistence.sqlalchemy.repositories.user import SqlAlchemyUserRepository
from app.infra.persistence.sqlalchemy.repositories.user_password import (
    SqlAlchemyUserPasswordRepository,
)
from app.infra.persistence.sqlalchemy.repositories.user_mcp_server import (
    SqlAlchemyUserMcpServerRepository,
)
from app.infra.persistence.sqlalchemy.unit_of_work import SqlAlchemyUnitOfWork
from app.infra.tools.mcp import SystemMcpClientTool

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

logger = logging.getLogger("depensediece")


# --- Singletons (one per process): engine/pool and stateless hasher -----------
@lru_cache
def get_database() -> Database:
    settings: Settings = get_settings()
    return Database(create_engine(settings.database_url, pool_pre_ping=True))


@lru_cache
def get_password_hasher() -> ScryptPasswordHasher:
    return ScryptPasswordHasher()


@lru_cache
def get_token_adapter() -> TokenAdapter:
    s = get_settings()
    if s.is_local_auth:
        return JwtTokenService(s.jwt_secret, s.jwt_algorithm, s.jwt_expire_minutes)

    return Auth0JwtTokenService(s.auth_authority, s.auth_audience)


@lru_cache
def get_crypto() -> Crypto:
    s = get_settings()
    return CryptoAdpater(s.crypt_secret)


@lru_cache
def get_ai_provider_model_repository() -> ProviderAiModelRepository:
    return FactoryProviderAiModelRepository()


@lru_cache
def get_chat_session() -> TTLCache:
    return TTLCache(maxsize=100, ttl=86400)


@lru_cache
def get_ai_web_tool() -> AiWebTool:
    s = get_settings()
    return DiffBotAiWebTool(s.diff_bot_api_token)


@lru_cache
def get_ai_code_interpretor() -> AiCodeInterpretorTool:
    return CapsuleAiCodeInterpretor()


@lru_cache
def get_mcp_client_tools() -> McpClientTool:
    s = get_settings()
    return SystemMcpClientTool(s.agni_mcp_url, s.agni_mcp_auth_endpoint_url)


@lru_cache
def get_cron_translator() -> CronTranslator:
    return CroniterCronTranslator()


DatabaseDep = Annotated[Database, Depends(get_database)]
HasherDep = Annotated[PasswordHasher, Depends(get_password_hasher)]
TokenAdapterDep = Annotated[TokenAdapter, Depends(get_token_adapter)]
CryptoDep = Annotated[Crypto, Depends(get_crypto)]
ChatSessionDep = Annotated[TTLCache, Depends(get_chat_session)]
AiWebToolDep = Annotated[AiWebTool, Depends(get_ai_web_tool)]
AiCodeInterpretorToolDep = Annotated[AiCodeInterpretorTool, Depends(
    get_ai_code_interpretor)]
McpClientToolDep = Annotated[McpClientTool, Depends(get_mcp_client_tools)]
CronTranslatorDep = Annotated[CronTranslator, Depends(get_cron_translator)]


# --- Cheap objects, built per request (the session lives in Database's ContextVar)
def get_session(db: DatabaseDep) -> Iterator[Session]:
    session = db.session_factory()
    try:
        yield session
    finally:
        session.close()  # annule automatiquement tout ce qui n'a pas été commité


SessionDep = Annotated[Session, Depends(get_session)]


def get_user_repository(session: SessionDep) -> UserRepository:
    return SqlAlchemyUserRepository(session)


def get_user_password_repository(session: SessionDep) -> UserPasswordRepository:
    return SqlAlchemyUserPasswordRepository(session)


def get_audit_logger_repository(session: SessionDep) -> Repository[Audit]:
    return SqlAlchemyAuditRepository(session)


def get_ai_provider_repository(sesion: SessionDep) -> Repository[AiProviderKey]:
    return SqlAlchemyAiProviderkeyRepository(sesion)


def get_model_repository(session: SessionDep) -> ModelRepository:
    return SqlAlchemyModelRepository(session)


def get_model_tool_repository(session: SessionDep) -> Repository[ModelTool]:
    return SqlAlchemyModelToolRepository(session)


def get_user_mcp_server_repository(session: SessionDep) -> Repository[UserMcpServer]:
    return SqlAlchemyUserMcpServerRepository(session)


def get_agent_repository(session: SessionDep) -> Repository[Agent]:
    return SqlAlchemyAgentRepository(session)


def get_agent_hierarchy_adapter(
    agent_repo: Annotated[Repository[Agent], Depends(get_agent_repository)],
) -> AgentHierarchyAdapter:
    return RepositoryAgentHierarchyAdapter(agent_repo)


def get_agent_tool_repository(session: SessionDep) -> Repository[AgentTool]:
    return SqlAlchemyAgentToolRepository(session)


def get_playbook_repository(session: SessionDep) -> Repository[Playbook]:
    return SqlAlchemyPlaybookRepository(session)


def get_agent_playbook_repository(session: SessionDep) -> Repository[AgenPlaybook]:
    return SqlAlchemyAgentPlaybookRepository(session)


def get_trigger_repository(session: SessionDep) -> Repository[Trigger]:
    return SqlAlchemyTriggerRepository(session)


def get_trigger_run_repository(session: SessionDep) -> Repository[TriggerRun]:
    return SqlAlchemyTriggerRunRepository(session)


def get_task_repository(session: SessionDep) -> Repository[Task]:
    return SqlAlchemyTaskRepository(session)


def get_workflow_repository(session: SessionDep) -> Repository[Workflow]:
    return SqlAlchemyWorkflowRepository(session)


def get_uow(session: SessionDep) -> UnitOfWork:
    return SqlAlchemyUnitOfWork(session)


def get_audit_logger(audit_repo: Annotated[Repository[Audit], Depends(get_audit_logger_repository)]) -> AuditLogger:
    return AuditLoggerAdapter(audit_repo)


def get_chat_temporal_session_cache(session: ChatSessionDep) -> ChatTemporalSession:
    return ChatTemporalSessionTTLCache(session)


AuditLoggerDep = Annotated[AuditLogger, Depends(get_audit_logger)]


def get_user_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    user_pwd_repo: Annotated[UserPasswordRepository, Depends(get_user_password_repository)],
    hasher: HasherDep,
    audit_logger: Annotated[AuditLogger, Depends(get_audit_logger)],
    uow: Annotated[UnitOfWork, Depends(get_uow)],
) -> UserService:
    return UserService(user_repo, user_pwd_repo, hasher, audit_logger, uow)


def get_ai_provider_key_service(
    ai_provider_key_repo: Annotated[Repository[AiProviderKey], Depends(get_ai_provider_repository)],
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    crypto: CryptoDep,
    uow: Annotated[UnitOfWork, Depends(get_uow)],
) -> AiProviderKeyService:
    return AiProviderKeyService(
        ai_provider_key_repo=ai_provider_key_repo,
        user_repo=user_repo,
        crypto=crypto,
        uow=uow
    )


def get_user_mcp_tool_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    user_mcp_server_repo: Annotated[
        Repository[UserMcpServer], Depends(get_user_mcp_server_repository)
    ],
    crypto: CryptoDep,
    uow: Annotated[UnitOfWork, Depends(get_uow)],
) -> UserMcpToolServerService:
    return UserMcpToolServerService(user_repo, user_mcp_server_repo, crypto, uow)


def get_model_service(
            provider_model_repository: Annotated[ProviderAiModelRepository, Depends(get_ai_provider_model_repository)],
            ai_provider_key_repo: Annotated[Repository[AiProviderKey], Depends(get_ai_provider_repository)],
            user_repo: Annotated[UserRepository, Depends(get_user_repository)],
            model_repo: Annotated[ModelRepository, Depends(get_model_repository)],
            model_tool_repo: Annotated[Repository[ModelTool], Depends(get_model_tool_repository)],
            user_mcp_tool_service: Annotated[
                UserMcpToolServerService, Depends(get_user_mcp_tool_service)
            ],
            crypto: CryptoDep,
            uow: Annotated[UnitOfWork, Depends(get_uow)],
        ) -> ModelService:
    return ModelService(
        model_adapter=provider_model_repository,
        model_repo=model_repo,
        ai_provider_key_repo=ai_provider_key_repo,
        model_tool_repo=model_tool_repo,
        user_mcp_tool_service=user_mcp_tool_service,
        user_repo=user_repo,
        crypto=crypto,
        uow=uow
    )


def get_ai_tool_service(
            ai_web_tool: AiWebToolDep,
            ai_code_interpretor: AiCodeInterpretorToolDep,
            mcp_client_tool: McpClientToolDep,
            user_mcp_service: Annotated[
                UserMcpToolServerService, Depends(get_user_mcp_tool_service)
            ]
        ) -> AiToolService:
    return AiToolService(
        ai_web_tools=ai_web_tool,
        ai_code_interpretor_tools=ai_code_interpretor,
        user_mcp_service=user_mcp_service,
        mcp_client_tools=mcp_client_tool
    )


def get_chat_service(
            model_service: Annotated[ModelService, Depends(get_model_service)],
            ai_provider_key_service: Annotated[AiProviderKeyService, Depends(get_ai_provider_key_service)],
            ai_tool_service: Annotated[AiToolService, Depends(get_ai_tool_service)],
            cache_session: Annotated[ChatTemporalSession, Depends(get_chat_temporal_session_cache)],
            uow: Annotated[UnitOfWork, Depends(get_uow)],
        ):
    return ChatService(
        model_service=model_service,
        ai_tool_service=ai_tool_service,
        ai_provider_key_service=ai_provider_key_service,
        chat_temporal_session=cache_session,
        uow=uow
    )


def get_playbook_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    playbook_repo: Annotated[Repository[Playbook], Depends(get_playbook_repository)],
    uow: Annotated[UnitOfWork, Depends(get_uow)],
) -> PlaybookService:
    return PlaybookService(user_repo=user_repo, playbook_repo=playbook_repo, uow=uow)


def get_agent_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    agent_repo: Annotated[Repository[Agent], Depends(get_agent_repository)],
    agent_tool_repo: Annotated[Repository[AgentTool], Depends(get_agent_tool_repository)],
    model_repo: Annotated[ModelRepository, Depends(get_model_repository)],
    playbook_repo: Annotated[Repository[Playbook], Depends(get_playbook_repository)],
    agent_playbook_repo: Annotated[Repository[AgenPlaybook], Depends(get_agent_playbook_repository)],
    user_mcp_service: Annotated[UserMcpToolServerService, Depends(get_user_mcp_tool_service)],
    mcp_client_tools: McpClientToolDep,
    ai_tool_service: Annotated[AiToolService, Depends(get_ai_tool_service)],
    ai_provider_key_service: Annotated[AiProviderKeyService, Depends(get_ai_provider_key_service)],
    chat_session: Annotated[ChatTemporalSession, Depends(get_chat_temporal_session_cache)],
    agent_hierarchy_adapter: Annotated[
        AgentHierarchyAdapter, Depends(get_agent_hierarchy_adapter)
    ],
    uow: Annotated[UnitOfWork, Depends(get_uow)],
) -> AgentService:
    return AgentService(
        user_repo=user_repo,
        agent_repo=agent_repo,
        agent_tool_repo=agent_tool_repo,
        model_repo=model_repo,
        playbook_repo=playbook_repo,
        agent_playbook_repo=agent_playbook_repo,
        user_mcp_service=user_mcp_service,
        mcp_client_tools=mcp_client_tools,
        ai_tool_service=ai_tool_service,
        ai_provider_key_service=ai_provider_key_service,
        chat_session=chat_session,
        agent_hierarchy_adapter=agent_hierarchy_adapter,
        uow=uow,
    )


def get_task_service(
    user_repo: Annotated[UserRepository, Depends(get_user_repository)],
    task_repo: Annotated[Repository[Task], Depends(get_task_repository)],
    agent_repo: Annotated[Repository[Agent], Depends(get_agent_repository)],
    uow: Annotated[UnitOfWork, Depends(get_uow)],
) -> TaskService:
    return TaskService(
        user_repo=user_repo,
        task_repo=task_repo,
        agent_repo=agent_repo,
        uow=uow,
    )


def get_task_runner(
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
) -> TaskRunner:
    return AgentTaskRunner(agent_service)


@lru_cache
def get_workflow_runner() -> WorkflowRunner:
    return PlaceholderWorkflowRunner()


def get_trigger_service(
    trigger_repo: Annotated[Repository[Trigger], Depends(get_trigger_repository)],
    trigger_run_repo: Annotated[Repository[TriggerRun], Depends(get_trigger_run_repository)],
    task_repo: Annotated[Repository[Task], Depends(get_task_repository)],
    workflow_repo: Annotated[Repository[Workflow], Depends(get_workflow_repository)],
    cron_translator: CronTranslatorDep,
    task_runner: Annotated[TaskRunner, Depends(get_task_runner)],
    workflow_runner: Annotated[WorkflowRunner, Depends(get_workflow_runner)],
    uow: Annotated[UnitOfWork, Depends(get_uow)],
) -> TriggerService:
    return TriggerService(
        trigger_repo=trigger_repo,
        trigger_run_repo=trigger_run_repo,
        task_repo=task_repo,
        workflow_repo=workflow_repo,
        cron_translator=cron_translator,
        task_runner=task_runner,
        workflow_runner=workflow_runner,
        uow=uow,
    )


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
PlaybookServiceDep = Annotated[PlaybookService, Depends(get_playbook_service)]
UserMcpServerServiceDep = Annotated[UserMcpToolServerService, Depends(
    get_user_mcp_tool_service)]
AiProviderKeyServiceDep = Annotated[AiProviderKeyService, Depends(
    get_ai_provider_key_service)]
ModelServiceDep = Annotated[ModelService, Depends(get_model_service)]
ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]
AgentServiceDep = Annotated[AgentService, Depends(get_agent_service)]
TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
TriggerServiceDep = Annotated[TriggerService, Depends(get_trigger_service)]


def get_current_user_id(
    token: Annotated[str, Depends(oauth2_scheme)],
    tokens: TokenAdapterDep,
    user_service: UserServiceDep,
) -> str:
    s = get_settings()
    if s.is_local_auth:
        return tokens.verify(token)

    claims = tokens.verify_claims(token)
    return user_service.get_or_create_from_auth0_claims(claims).get_or_throw().id


CurrentUserIdDep = Annotated[str, Depends(get_current_user_id)]
