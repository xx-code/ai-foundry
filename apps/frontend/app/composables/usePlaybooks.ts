import {
    toAgentPlaybook,
    toCreatePlaybookRequest,
    toListAgentPlaybooks,
    toListPlaybooks,
    toPlaybook,
    toUpdatePlaybookRequest
} from '~/mappers/playbook'
import { API_ROUTES } from '~/shared/routes'
import type { ListResponse } from '~/types/api'
import type { AgentPlaybookResponse, PlaybookResponse } from '~/types/api/playbook'
import type { AgentPlaybook, Playbook, PlaybookDraft } from '~/types/ui/playbook'

export function usePlaybooks() {
    const playbooks = ref<Playbook[]>([])
    const agentPlaybooks = ref<AgentPlaybook[]>([])
    const pending = ref(false)
    const error = ref<string | null>(null)

    async function refresh(agentId?: string) {
        pending.value = true
        error.value = null
        try {
            const requests: Promise<void>[] = [
                ApiLinkBuilder
                    .route<ListResponse<PlaybookResponse>>(API_ROUTES.PLAYBOOK.LIST)
                    .mapper(toListPlaybooks)
                    .execute()
                    .then((res) => { playbooks.value = res.items })
            ]
            if (agentId) {
                requests.push(
                    ApiLinkBuilder
                        .route<ListResponse<AgentPlaybookResponse>>(API_ROUTES.AGENT.PLAYBOOKS)
                        .params({ id: agentId })
                        .mapper(toListAgentPlaybooks)
                        .execute()
                        .then((res) => { agentPlaybooks.value = res.items })
                )
            } else {
                agentPlaybooks.value = []
            }
            await Promise.all(requests)
        } finally {
            pending.value = false
        }
    }

    async function get(id: string): Promise<Playbook> {
        return ApiLinkBuilder
            .route<PlaybookResponse>(API_ROUTES.PLAYBOOK.GET)
            .params({ id })
            .mapper(toPlaybook)
            .execute()
    }

    async function create(draft: PlaybookDraft): Promise<string> {
        const created = await ApiLinkBuilder
            .route<{ id: string }>(API_ROUTES.PLAYBOOK.CREATE)
            .body(toCreatePlaybookRequest(draft))
            .execute()
        return created.id
    }

    async function update(id: string, draft: Partial<PlaybookDraft>) {
        await ApiLinkBuilder
            .route(API_ROUTES.PLAYBOOK.UPDATE)
            .params({ id })
            .body(toUpdatePlaybookRequest(draft))
            .execute()
    }

    async function remove(id: string) {
        await ApiLinkBuilder
            .route(API_ROUTES.PLAYBOOK.DELETE)
            .params({ id })
            .execute()
    }

    async function attach(agentId: string, playbookId: string) {
        await ApiLinkBuilder
            .route(API_ROUTES.AGENT.ATTACH_PLAYBOOK)
            .params({ id: agentId, playbook_id: playbookId })
            .execute()
    }

    async function detach(agentId: string, agentPlaybookId: string) {
        await ApiLinkBuilder
            .route(API_ROUTES.AGENT.DETACH_PLAYBOOK)
            .params({ id: agentId, playbook_id: agentPlaybookId })
            .execute()
    }

    return {
        playbooks,
        agentPlaybooks,
        pending,
        error,
        refresh,
        get,
        create,
        update,
        remove,
        attach,
        detach
    }
}
