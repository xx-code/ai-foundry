import { toDeployModelRequest, toListModels, toModel } from '~/mappers/model'
import { toListAiProviderKeys } from '~/mappers/aiProviderKey'
import { API_ROUTES } from '~/shared/routes'
import type { ListResponse } from '~/types/api'
import type { AiProviderKeyResponse } from '~/types/api/aiProviderKey'
import type { ModelResponse } from '~/types/api/model'
import type { AiProviderKey } from '~/types/ui/aiProviderKey'
import type { DeployModelDraft, Model, ModelTableItem } from '~/types/ui/model'
import { toListModelCards, toUpdateModelRequest } from '~/mappers/model'
import { getErrorMessage } from '~/utils/error'

export function useModels() {
    const models = ref<Model[]>([])
    const providerKeys = ref<AiProviderKey[]>([])
    const pending = ref(false)
    const error = ref<string | null>(null)

    const cards = computed<ModelTableItem[]>(() => toListModelCards(models.value, providerKeys.value))

    async function refresh() {
        pending.value = true
        error.value = null
        try {
            const [modelList, keyList] = await Promise.all([
                ApiLinkBuilder
                    .route<ListResponse<ModelResponse>>(API_ROUTES.MODEL.GET_ALL_MODELS)
                    .mapper(toListModels)
                    .execute(),
                ApiLinkBuilder
                    .route<ListResponse<AiProviderKeyResponse>>(API_ROUTES.AI_PROVIDER_KEYS.LIST)
                    .mapper(toListAiProviderKeys)
                    .execute()
            ])
            models.value = modelList.items
            providerKeys.value = keyList.items
        } catch (e) {
            error.value = getErrorMessage(e, 'Impossible de charger les modèles.')
        } finally {
            pending.value = false
        }
    }

    async function get(id: string): Promise<Model> {
        return ApiLinkBuilder
            .route<ModelResponse>(API_ROUTES.MODEL.GET_MODEL)
            .params({ id })
            .mapper(toModel)
            .execute()
    }

    async function deploy(draft: DeployModelDraft): Promise<string> {
        const created = await ApiLinkBuilder
            .route<{ id: string }>(API_ROUTES.MODEL.DEPLOY_MODEL)
            .body(toDeployModelRequest(draft))
            .execute()
        await refresh()
        return created.id
    }

    async function update(id: string, draft: Pick<Model, 'name' | 'defaultInstruction' | 'params'>) {
        await ApiLinkBuilder
            .route(API_ROUTES.MODEL.UPDATE_MODEL)
            .params({ id })
            .body(toUpdateModelRequest(draft))
            .execute()
        await refresh()
    }

    async function remove(id: string) {
        await ApiLinkBuilder
            .route(API_ROUTES.MODEL.DELETE_MODEL)
            .params({ id })
            .execute()
        await refresh()
    }

    return { models, providerKeys, cards, pending, error, refresh, get, deploy, update, remove }
}
