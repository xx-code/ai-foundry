import { toUserMcpServer } from '~/mappers/userMcpServer'
import { API_ROUTES } from '~/shared/routes'
import type { ListResponse } from '~/types/api'
import type { UserMcpServerResponse } from '~/types/api/userMcpServer'
import type { UserMcpServer } from '~/types/ui/userMcpServer'

export function useUserMcpServers() {
    const servers = ref<UserMcpServer[]>([])
    const pending = ref(false)
    const error = ref<string | null>(null)

    async function refresh() {
        pending.value = true
        error.value = null
        try {
            const res = await ApiLinkBuilder
                .route<ListResponse<UserMcpServerResponse>>(API_ROUTES.USER_MCP_SERVER.GET_MCPS)
                .mapper((data) => ({
                    items: data.items.map(toUserMcpServer),
                    total: data.total
                }))
                .execute()
            servers.value = res.items
        } finally {
            pending.value = false
        }
    }

    return { servers, pending, error, refresh }
}
