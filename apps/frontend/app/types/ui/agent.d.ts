import type { ModelToolType } from "~/shared/constants/model"

export interface AgentTool {
    id: string
    toolId: string
    name: string
    toolType: ModelToolType
}

export interface Agent {
    id: string
    name: string
    modelId: string
    modelName: string
    instruction: string
    tools: AgentTool[]
}

export interface AgentTableItem {
    id: string
    name: string
    model: string
    instruction: string
}

export interface AgentDraft {
    name: string
    modelId: string
    instruction: string
}

export interface AskAgent {
    message: string
    sessionId: string
}

export interface AgentRun {
    response: any
    usageMetadata?: any
    sessionId: string
    toolUsage?: any
}
