import type { AiProviderType } from "~/shared/constants/aiProviderKey"

export type AddAiProviderKeyRequest = {
    name: string
    api_key: string
    provider: AiProviderType
}

export type UpdateAiProviderKeyRequest = {
    name?: string
    api_key?: string
    provider?: AiProviderType
}

export type AiProviderKeyResponse = {
    id: string
    name: string
    provider: AiProviderType
    api_key: string
}
