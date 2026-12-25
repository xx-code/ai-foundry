import type { ListResponse } from "~/types/api"
import type {
    AgentPlaybookResponse,
    CreatePlaybookRequest,
    PlaybookResponse,
    UpdatePlaybookRequest,
} from "~/types/api/playbook"
import type { List } from "~/types/ui"
import type { AgentPlaybook, Playbook, PlaybookDraft } from "~/types/ui/playbook"

function toDate(value?: string | null): Date | null {
    return value ? new Date(value) : null
}

export function toPlaybook(data: PlaybookResponse): Playbook {
    return {
        id: data.id,
        userId: data.user_id,
        name: data.name,
        description: data.description,
        instructionMd: data.instruction_md ?? '',
        createdAt: toDate(data.created_at),
        updatedAt: toDate(data.updated_at),
    }
}

export function toListPlaybooks(data: ListResponse<PlaybookResponse>): List<Playbook> {
    return {
        items: data.items.map(toPlaybook),
        total: data.total,
    }
}

export function toAgentPlaybook(data: AgentPlaybookResponse): AgentPlaybook {
    return {
        id: data.id,
        agentId: data.agent_id,
        playbook: toPlaybook(data.playbook),
    }
}

export function toListAgentPlaybooks(data: ListResponse<AgentPlaybookResponse>): List<AgentPlaybook> {
    return {
        items: data.items.map(toAgentPlaybook),
        total: data.total,
    }
}

export function toCreatePlaybookRequest(draft: PlaybookDraft): CreatePlaybookRequest {
    return {
        name: draft.name,
        description: draft.description,
        instruction_md: draft.instructionMd,
    }
}

export function toUpdatePlaybookRequest(draft: Partial<PlaybookDraft>): UpdatePlaybookRequest {
    const request: UpdatePlaybookRequest = {}
    if (draft.name !== undefined) request.name = draft.name
    if (draft.description !== undefined) request.description = draft.description
    if (draft.instructionMd !== undefined) request.instruction_md = draft.instructionMd
    return request
}
