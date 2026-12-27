import { toCreateTriggerRequest, toListTriggers, toUpdateTriggerRequest } from '~/mappers/trigger'
import { API_ROUTES } from '~/shared/routes'
import type { ListResponse } from '~/types/api'
import type { TriggerResponse } from '~/types/api/trigger'
import type { Trigger, TriggerDraft } from '~/types/ui/trigger'
import { getErrorMessage } from '~/utils/error'

export function useTrigger() {
    const triggers = ref<Trigger[]>([])
    const pending = ref(false)
    const error = ref<string | null>(null)

    async function refresh() {
        pending.value = true
        error.value = null
        try {
            const result = await ApiLinkBuilder
                .route<ListResponse<TriggerResponse>>(API_ROUTES.TRIGGER.LIST)
                .mapper(toListTriggers)
                .execute()
            triggers.value = result.items
        } catch (e) {
            error.value = getErrorMessage(e, 'Impossible de charger les déclencheurs.')
        } finally {
            pending.value = false
        }
    }

    async function create(taskId: string, draft: TriggerDraft): Promise<string> {
        const result = await ApiLinkBuilder
            .route<{ id: string }>(API_ROUTES.TRIGGER.CREATE)
            .body(toCreateTriggerRequest(taskId, draft))
            .execute()
        return result.id
    }

    async function update(id: string, draft: TriggerDraft) {
        await ApiLinkBuilder
            .route(API_ROUTES.TRIGGER.UPDATE)
            .params({ id })
            .body(toUpdateTriggerRequest(draft))
            .execute()
    }

    async function remove(id: string) {
        await ApiLinkBuilder
            .route(API_ROUTES.TRIGGER.DELETE)
            .params({ id })
            .execute()
    }

    return { triggers, pending, error, refresh, create, update, remove }
}