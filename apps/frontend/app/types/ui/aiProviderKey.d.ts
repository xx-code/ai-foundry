import type { AiProviderType } from "~/shared/constants/aiProviderKey"

export interface AiProviderKey {
    id: string
    name: string
    provider: AiProviderType
    /** Masqué par l'API (ex: sk-p••••9sAA), jamais la vraie clé secrète. */
    apiKey: string
}

export interface AiProviderKeyDraft {
    name: string
    provider: AiProviderType
    apiKey: string
}
