import type { AddAiProviderKeyRequest, AiProviderKeyResponse, UpdateAiProviderKeyRequest } from "~/types/api/aiProviderKey";
import type { AiProviderKey, AiProviderKeyDraft } from "~/types/ui/aiProviderKey";

export function toAiProviderKey(data: AiProviderKeyResponse): AiProviderKey {
    return {
        id: data.id,
        name: data.name,
        provider: data.provider,
        apiKey: data.api_key
    }
}

export function toListAiProviderKeys(data: { items: AiProviderKeyResponse[], total: number }) {
    return {
        items: data.items.map(toAiProviderKey),
        total: data.total
    }
}

export function toAddAiProviderKeyRequest(draft: AiProviderKeyDraft): AddAiProviderKeyRequest {
    return {
        name: draft.name,
        provider: draft.provider,
        api_key: draft.apiKey
    }
}

export function toUpdateAiProviderKeyRequest(draft: Partial<AiProviderKeyDraft>): UpdateAiProviderKeyRequest {
    const request: UpdateAiProviderKeyRequest = {}
    if (draft.name !== undefined) request.name = draft.name
    if (draft.provider !== undefined) request.provider = draft.provider
    if (draft.apiKey) request.api_key = draft.apiKey
    return request
}
