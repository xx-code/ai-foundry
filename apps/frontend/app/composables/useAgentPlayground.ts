import { toAgentRun, toAskAgentRequest } from '~/mappers/agent'
import { API_ROUTES } from '~/shared/routes'
import type { AgentRunResponse, AskAgentRequest } from '~/types/api/agent'
import type { AgentRun, AskAgent } from '~/types/ui/agent'
import { consumeEventStream } from '~/utils/sse'
import { getErrorMessage } from '~/utils/error'

export interface PlaygroundMessage {
    id: string
    role: 'user' | 'assistant' | 'error'
    content: string
    usageMetadata?: any
    toolUsage?: any
}

function stringify(value: unknown): string {
    return typeof value === 'string' ? value : JSON.stringify(value, null, 2)
}

export function useAgentPlayground(agentId: MaybeRefOrGetter<string>) {
    const messages = ref<PlaygroundMessage[]>([])
    const sessionId = ref('')
    const loading = ref(false)
    const error = ref<string | null>(null)

    function newConversation() {
        messages.value = []
        sessionId.value = crypto.randomUUID()
        error.value = null
    }

    function push(role: PlaygroundMessage['role'], content: string, extra?: Partial<PlaygroundMessage>) {
        messages.value.push({ id: crypto.randomUUID(), role, content, ...extra })
    }

    function buildOptions(data: AskAgent) {
        return ApiLinkBuilder
            .route<AgentRunResponse>(API_ROUTES.AGENT.STREAM_RUN)
            .params({ id: toValue(agentId) })
            .body(toAskAgentRequest(data) satisfies AskAgentRequest)
    }

    async function send(text: string) {
        const message = text.trim()
        if (!message || loading.value) return

        if (!sessionId.value) sessionId.value = crypto.randomUUID()

        push('user', message)
        loading.value = true
        error.value = null

        const assistantId = crypto.randomUUID()
        let streamed = false

        try {
            await consumeEventStream<AgentRunResponse>(buildOptions({ message, sessionId: sessionId.value }), {
                onChunk: (chunk) => {
                    const run = toAgentRun(chunk)
                    if (run.sessionId) sessionId.value = run.sessionId
                    const content = run.response == null ? '' : stringify(run.response)
                    if (!streamed) {
                        messages.value.push({ id: assistantId, role: 'assistant', content })
                        streamed = true
                    } else {
                        const current = messages.value.find((m) => m.id === assistantId)
                        if (current && content) current.content += content
                    }
                    const current = messages.value.find((m) => m.id === assistantId)
                    if (current) {
                        if (run.usageMetadata !== undefined) current.usageMetadata = run.usageMetadata
                        if (run.toolUsage !== undefined) current.toolUsage = run.toolUsage
                    }
                }
            })

            if (!streamed) {
                push('assistant', 'Aucune réponse reçue.')
            }
        } catch (e) {
            if (!streamed) {
                try {
                    const res = await ApiLinkBuilder
                        .route<AgentRunResponse>(API_ROUTES.AGENT.RUN)
                        .params({ id: toValue(agentId) })
                        .body(toAskAgentRequest({ message, sessionId: sessionId.value }))
                        .execute()
                    const run = toAgentRun(res)
                    if (run.sessionId) sessionId.value = run.sessionId
                    push('assistant', stringify(run.response), {
                        usageMetadata: run.usageMetadata,
                        toolUsage: run.toolUsage
                    })
                    return
                } catch (fallbackError) {
                    error.value = getErrorMessage(fallbackError, 'L’agent n’a pas répondu.')
                }
            } else {
                error.value = getErrorMessage(e, 'Le flux a été interrompu.')
            }
            push('error', error.value!)
        } finally {
            loading.value = false
        }
    }

    return { messages, sessionId, loading, error, send, newConversation }
}
