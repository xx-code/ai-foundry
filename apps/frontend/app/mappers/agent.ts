import { ModelToolType } from "~/shared/constants/model"
import type { ListResponse } from "~/types/api"
import type {
    AddAgentToolRequest,
    AgentResponse,
    AgentTeamMemberResponse,
    AgentRunResponse,
    AgentToolFunctionResponse,
    AskAgentRequest,
    CreateAgentRequest,
    UpdateAgentRequest,
} from "~/types/api/agent"
import type { List } from "~/types/ui"
import type {
    Agent,
    AgentDraft,
    AgentTeamMember,
    AgentToolFunction,
    AgentRun,
    AgentTableItem,
    AskAgent,
} from "~/types/ui/agent"

export function toAgent(data: AgentResponse): Agent {
    return {
        id: data.id,
        name: data.name,
        modelId: data.model_id,
        modelName: data.model_name,
        instruction: data.instruction ?? '',
        allowedTools: data.allowed_tools ?? null,
        outputSchema: data.output_schema ?? null,
        tools: (data.tools ?? []).map((tool) => ({
            id: tool.id,
            toolId: tool.tool_id,
            name: tool.name,
            toolType: tool.tool_type,
        })),
    }
}

export function toAgentTeamMember(data: AgentTeamMemberResponse): AgentTeamMember {
    return {
        parentAgentId: data.parent_agent_id,
        agentId: data.agent_id,
        name: data.name,
    }
}

export function toAgentToolFunction(data: AgentToolFunctionResponse): AgentToolFunction {
    return {
        name: data.name,
        description: data.description,
        inputSchema: data.inputSchema,
    }
}

export function toListAgents(data: ListResponse<AgentResponse>): List<Agent> {
    return {
        items: data.items.map(toAgent),
        total: data.total,
    }
}

export function toAgentTableItems(agents: Agent[]): AgentTableItem[] {
    return agents.map((agent) => ({
        id: agent.id,
        name: agent.name,
        model: agent.modelName,
        instruction: agent.instruction,
    }))
}

export function toCreateAgentRequest(draft: AgentDraft): CreateAgentRequest {
    return {
        name: draft.name,
        model_id: draft.modelId,
        instruction: draft.instruction,
        output_schema: draft.outputSchema,
    }
}

export function toUpdateAgentRequest(draft: AgentDraft): UpdateAgentRequest {
    return {
        name: draft.name,
        model_id: draft.modelId,
        instruction: draft.instruction,
        allowed_tools: draft.allowedTools,
        output_schema: draft.outputSchema,
    }
}

export function toAddAgentToolRequest(type: ModelToolType, toolId?: string): AddAgentToolRequest {
    const isSystemTool = type === ModelToolType.WEB_SEARCH || type === ModelToolType.CODE_INTERPRETOR
    return {
        tool_id: isSystemTool ? type : (toolId ?? ''),
        type,
    }
}

export function toAskAgentRequest(data: AskAgent): AskAgentRequest {
    return {
        message: data.message,
        session_id: data.sessionId,
    }
}

export function toAgentRun(data: AgentRunResponse): AgentRun {
    return {
        response: data.response,
        usageMetadata: data.usage_metadata,
        sessionId: data.session_id,
        toolUsage: data.tool_usage,
    }
}
