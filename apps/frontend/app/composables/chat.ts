import { toAskChatModelRequest, toChatModel } from '~/mappers/chat'
import { API_ROUTES } from '~/shared/routes'
import type { ChatModelResponse } from '~/types/api/chat'
import type { AskChatModel, ChatModel } from '~/types/ui/chat'
import { consumeEventStream } from '~/utils/sse'

export function useModelChat(modelId: MaybeRefOrGetter<string>) {
    async function ask(data: AskChatModel): Promise<ChatModel> {
        const res = await ApiLinkBuilder
            .route<ChatModelResponse>(API_ROUTES.MODEL_CHAT.CHAT_ASK)
            .params({ id: toValue(modelId) })
            .body(toAskChatModelRequest(data))
            .execute()
        return toChatModel(res)
    }

    async function stream(data: AskChatModel, onChunk: (chunk: ChatModel) => void): Promise<void> {
        await consumeEventStream<ChatModelResponse>(
            ApiLinkBuilder
                .route<ChatModelResponse>(API_ROUTES.MODEL_CHAT.STREAM_CHAT_ASK)
                .params({ id: toValue(modelId) })
                .body(toAskChatModelRequest(data)),
            { onChunk: (chunk) => onChunk(toChatModel(chunk)) }
        )
    }

    return { ask, stream }
}
