export interface Task {
    id: string
    name: string
    agentId: string
    input: Record<string, unknown>
    outputSchema: Record<string, unknown>
}

export interface TaskDraft {
    name: string
    agentId: string
    input: Record<string, unknown>
    outputSchema: Record<string, unknown>
}

export interface TaskTableItem {
    id: string
    name: string
    agentName: string
}