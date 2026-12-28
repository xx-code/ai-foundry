import { toAgentTeamMember } from '~/mappers/agent'
import { API_ROUTES } from '~/shared/routes'
import type { ListResponse } from '~/types/api'
import type { AgentTeamMemberResponse } from '~/types/api/agent'
import type { AgentTeamMember } from '~/types/ui/agent'
import { getErrorMessage } from '~/utils/error'

export function useAgentTeam(agentId: MaybeRefOrGetter<string>) {
    const members = ref<AgentTeamMember[]>([])
    const pending = ref(false)
    const error = ref<string | null>(null)
    const id = computed(() => toValue(agentId))

    async function refresh() {
        pending.value = true
        error.value = null
        try {
            const response = await ApiLinkBuilder
                .route<ListResponse<AgentTeamMemberResponse>>(API_ROUTES.AGENT.TEAM)
                .params({ id: id.value })
                .execute()
            members.value = response.items.map(toAgentTeamMember)
        } catch (e) {
            error.value = getErrorMessage(e, 'Impossible de charger l’équipe de l’agent.')
            throw e
        } finally {
            pending.value = false
        }
    }

    async function add(subAgentId: string) {
        await ApiLinkBuilder
            .route(API_ROUTES.AGENT.ADD_SUB_AGENT)
            .params({ id: id.value, sub_agent_id: subAgentId })
            .execute()
    }

    async function remove(subAgentId: string) {
        await ApiLinkBuilder
            .route(API_ROUTES.AGENT.REMOVE_SUB_AGENT)
            .params({ id: id.value, sub_agent_id: subAgentId })
            .execute()
    }

    return { members, pending, error, refresh, add, remove }
}
