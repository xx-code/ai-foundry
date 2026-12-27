export type TaskResponse = {
    id: string
    user_id: string
    name: string
    agent_id: string
    input: Record<string, unknown>
    output_schema: Record<string, unknown>
    created_at?: string | null
    updated_at?: string | null
}

export type CreateTaskRequest = {
    name: string
    agent_id: string
    input: Record<string, unknown>
    output_schema: Record<string, unknown>
}

export type UpdateTaskRequest = CreateTaskRequest
