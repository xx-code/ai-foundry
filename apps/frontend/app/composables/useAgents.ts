import { toAgent, toAgentTableItems, toCreateAgentRequest, toListAgents } from '~/mappers/agent'
import { API_ROUTES } from '~/shared/routes'
import type { ListResponse } from '~/types/api'
import type { AgentResponse } from '~/types/api/agent'
import type { Agent, AgentDraft, AgentTableItem } from '~/types/ui/agent'
import { getErrorMessage } from '~/utils/error'

export function useAgents() {
    const agents = ref<Agent[]>([])
    const pending = ref(false)
    const error = ref<string | null>(null)

    const rows = computed<AgentTableItem[]>(() => toAgentTableItems(agents.value))

    async function refresh() {
        pending.value = true
        error.value = null
        try {
            const res = await ApiLinkBuilder
                .route<ListResponse<AgentResponse>>(API_ROUTES.AGENT.LIST)
                .mapper(toListAgents)
                .execute()
            agents.value = res.items
        } catch (e) {
            error.value = getErrorMessage(e, 'Impossible de charger les agents.')
        } finally {
            pending.value = false
        }
    }

    async function create(draft: AgentDraft): Promise<string> {
        const created = await ApiLinkBuilder
            .route<{ id: string }>(API_ROUTES.AGENT.CREATE)
            .body(toCreateAgentRequest(draft))
            .execute()
        await refresh()
        return created.id
    }

    async function remove(id: string) {
        await ApiLinkBuilder
            .route(API_ROUTES.AGENT.DELETE)
            .params({ id })
            .execute()
        await refresh()
    }

    async function get(id: string): Promise<Agent> {
        return ApiLinkBuilder
            .route<AgentResponse>(API_ROUTES.AGENT.GET)
            .params({ id })
            .mapper(toAgent)
            .execute()
    }

    return { agents, rows, pending, error, refresh, create, remove, get }
}
