import type { ModelToolType } from "~/shared/constants/model"

export type AgentToolResponse = {
    id: string
    tool_id: string
    name: string
    tool_type: ModelToolType
}

export type AgentResponse = {
    id: string
    name: string
    model_id: string
    model_name: string
    instruction: string
    allowed_tools: string[] | null
    output_schema: Record<string, unknown> | null
    tools: AgentToolResponse[]
}

export type AgentToolFunctionResponse = {
    name: string
    description?: string | null
    inputSchema?: Record<string, unknown>
}

export type AgentTeamMemberResponse = {
    parent_agent_id: string
    agent_id: string
    name: string
}

export type CreateAgentRequest = {
    name: string
    model_id: string
    instruction?: string | null
    output_schema?: Record<string, unknown> | null
}

export type UpdateAgentRequest = {
    name?: string | null
    model_id?: string | null
    instruction?: string | null
    allowed_tools?: string[] | null
    output_schema?: Record<string, unknown> | null
}

export type AddAgentToolRequest = {
    tool_id: string
    type: ModelToolType
}

export type AskAgentRequest = {
    message: string
    session_id: string
}

export type AgentRunResponse = {
    response: any
    usage_metadata?: any
    session_id: string
    tool_usage?: any
}
