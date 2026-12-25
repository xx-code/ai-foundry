import {
    toAddAiProviderKeyRequest,
    toAiProviderKey,
    toListAiProviderKeys,
    toUpdateAiProviderKeyRequest
} from '~/mappers/aiProviderKey'
import { API_ROUTES } from '~/shared/routes'
import type { ListResponse } from '~/types/api'
import type { AiProviderKeyResponse } from '~/types/api/aiProviderKey'
import type { AiProviderKey, AiProviderKeyDraft } from '~/types/ui/aiProviderKey'

export function useAiProviderKeys() {
    const keys = ref<AiProviderKey[]>([])
    const pending = ref(false)
    const error = ref<string | null>(null)

    async function refresh() {
        pending.value = true
        error.value = null
        try {
            const res = await ApiLinkBuilder
                .route<ListResponse<AiProviderKeyResponse>>(API_ROUTES.AI_PROVIDER_KEYS.LIST)
                .mapper(toListAiProviderKeys)
                .execute()
            keys.value = res.items
        } finally {
            pending.value = false
        }
    }

    async function get(id: string): Promise<AiProviderKey> {
        return ApiLinkBuilder
            .route<AiProviderKeyResponse>(API_ROUTES.AI_PROVIDER_KEYS.GET)
            .params({ id })
            .mapper(toAiProviderKey)
            .execute()
    }

    async function listProviderModels(providerKeyId: string) {
        const res = await ApiLinkBuilder
            .route<{ items: { model_id: string, type: string }[], total: number }>(API_ROUTES.MODEL.PROVIDER_MODELS)
            .params({ provider_id: providerKeyId })
            .execute()
        return res.items.map((item) => ({ id: item.model_id, label: item.type || item.model_id }))
    }

    async function add(draft: AiProviderKeyDraft): Promise<string> {
        const created = await ApiLinkBuilder
            .route<{ id: string }>(API_ROUTES.AI_PROVIDER_KEYS.ADD)
            .body(toAddAiProviderKeyRequest(draft))
            .execute()
        await refresh()
        return created.id
    }

    async function update(id: string, draft: Partial<AiProviderKeyDraft>) {
        await ApiLinkBuilder
            .route(API_ROUTES.AI_PROVIDER_KEYS.UPDATE)
            .params({ id })
            .body(toUpdateAiProviderKeyRequest(draft))
            .execute()
        await refresh()
    }

    async function remove(id: string) {
        await ApiLinkBuilder
            .route(API_ROUTES.AI_PROVIDER_KEYS.DELETE)
            .params({ id })
            .execute()
        await refresh()
    }

    return { keys, pending, error, refresh, get, listProviderModels, add, update, remove }
}
