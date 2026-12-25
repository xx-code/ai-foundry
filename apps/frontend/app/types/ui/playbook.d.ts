export interface Playbook {
    id: string
    userId: string
    name: string
    description: string
    instructionMd: string
    createdAt?: Date | null
    updatedAt?: Date | null
}

export interface AgentPlaybook {
    id: string
    agentId: string
    playbook: Playbook
}

export interface PlaybookDraft {
    name: string
    description: string
    instructionMd: string
}
