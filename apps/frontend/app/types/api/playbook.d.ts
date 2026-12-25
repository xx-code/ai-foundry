export type PlaybookResponse = {
    id: string
    user_id: string
    name: string
    description: string
    instruction_md: string
    created_at?: string | null
    updated_at?: string | null
}

export type AgentPlaybookResponse = {
    id: string
    agent_id: string
    playbook: PlaybookResponse
}

export type CreatePlaybookRequest = {
    name: string
    description: string
    instruction_md: string
}

export type UpdatePlaybookRequest = {
    name?: string | null
    description?: string | null
    instruction_md?: string | null
}
