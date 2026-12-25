import type { ListResponse } from "~/types/api"
import type {
    AiProviderModelResponse,
    DeployModelRequest,
    ModelResponse,
    UpdateModelRequest,
} from "~/types/api/model"
import type { List } from "~/types/ui"
import type { AiProviderKey } from "~/types/ui/aiProviderKey"
import type { DeployModelDraft, Model, ModelParams, ModelTableItem } from "~/types/ui/model"

export function toModel(data: ModelResponse): Model {
    return {
        id: data.id,
        name: data.name,
        providerKeyId: data.provider_key_id,
        providerModel: data.provider_model_id,
        defaultInstruction: data.default_instruction,
        params: {
            temperature: data.params.temperature,
            maxTokens: data.params.max_tokens,
            timeout: data.params.timeout,
            reasoning: data.params.reasoning,
        },
        tools: (data.tools ?? []).map((tool) => ({
            id: tool.id,
            name: tool.name,
            toolId: tool.tool_id,
            toolType: tool.tool_type,
        })),
    }
}

export function toListModels(data: ListResponse<ModelResponse>): List<Model> {
    return {
        items: data.items.map(toModel),
        total: data.total,
    }
}

export function toListProviderModels(data: ListResponse<AiProviderModelResponse>) {
    return {
        items: data.items.map((item) => ({
            id: item.model_id,
            label: item.type || item.model_id,
        })),
        total: data.total,
    }
}

export function toListModelCards(
    data: Model[],
    providerKeys: AiProviderKey[] = []
): ModelTableItem[] {
    const keysById = new Map(providerKeys.map((key) => [key.id, key]))
    return data.map((item) => ({
        id: item.id,
        name: item.name,
        model: item.providerModel,
        provider: keysById.get(item.providerKeyId)?.name ?? item.providerKeyId,
    }))
}

export function toModelParamsRequest(params: ModelParams) {
    return {
        temperature: params.temperature,
        max_tokens: params.maxTokens,
        timeout: params.timeout,
        reasoning: params.reasoning,
    }
}

export function toDeployModelRequest(draft: DeployModelDraft): DeployModelRequest {
    return {
        name: draft.name,
        provider_key_id: draft.providerKeyId,
        provider_model_id: draft.providerModelId,
        default_instruction: draft.defaultInstruction,
        params: toModelParamsRequest(draft.params),
    }
}

export function toUpdateModelRequest(
    draft: Pick<Model, 'name' | 'defaultInstruction' | 'params'>
): UpdateModelRequest {
    return {
        name: draft.name,
        default_instruction: draft.defaultInstruction ?? '',
        params: toModelParamsRequest(draft.params),
    }
}
