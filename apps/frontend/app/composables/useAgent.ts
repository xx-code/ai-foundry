import { toAddAgentToolRequest, toAgent, toAgentToolFunction, toUpdateAgentRequest } from '~/mappers/agent'
import { ModelToolType } from '~/shared/constants/model'
import { API_ROUTES } from '~/shared/routes'
import type { ListResponse } from '~/types/api'
import type { AgentResponse, AgentToolFunctionResponse } from '~/types/api/agent'
import type { Agent, AgentDraft, AgentToolFunction } from '~/types/ui/agent'
import { getErrorMessage } from '~/utils/error'

export function useAgent(agentId: MaybeRefOrGetter<string>) {
    const agent = ref<Agent | null>(null)
    const pending = ref(false)
    const error = ref<string | null>(null)
    const actionError = ref<string | null>(null)

    const id = computed(() => toValue(agentId))

    async function refresh() {
        pending.value = true
        error.value = null
        try {
            agent.value = await ApiLinkBuilder
                .route<AgentResponse>(API_ROUTES.AGENT.GET)
                .params({ id: id.value })
                .mapper(toAgent)
                .execute()
        } catch (e) {
            agent.value = null
            error.value = getErrorMessage(e, 'Impossible de charger cet agent.')
        } finally {
            pending.value = false
        }
    }

    async function runAction(action: () => Promise<void>, fallback: string) {
        actionError.value = null
        try {
            await action()
            await refresh()
        } catch (e) {
            actionError.value = getErrorMessage(e, fallback)
            throw e
        }
    }

    async function update(draft: AgentDraft) {
        await runAction(
            () => ApiLinkBuilder
                .route(API_ROUTES.AGENT.UPDATE)
                .params({ id: id.value })
                .body(toUpdateAgentRequest(draft))
                .execute(),
            'Impossible de mettre à jour l’agent.'
        )
    }

    async function remove() {
        await ApiLinkBuilder
            .route(API_ROUTES.AGENT.DELETE)
            .params({ id: id.value })
            .execute()
    }

    async function addTool(type: ModelToolType, toolId?: string) {
        await runAction(
            () => ApiLinkBuilder
                .route(API_ROUTES.AGENT.ADD_TOOL)
                .params({ id: id.value })
                .body(toAddAgentToolRequest(type, toolId))
                .execute(),
            'Impossible d’ajouter cet outil.'
        )
    }

    async function removeTool(toolRowId: string) {
        await runAction(
            () => ApiLinkBuilder
                .route(API_ROUTES.AGENT.REMOVE_TOOL)
                .params({ id: id.value, tool_id: toolRowId })
                .execute(),
            'Impossible de retirer cet outil.'
        )
    }

    async function listToolFunctions(toolRowId: string): Promise<AgentToolFunction[]> {
        const response = await ApiLinkBuilder
            .route<ListResponse<AgentToolFunctionResponse>>(API_ROUTES.AGENT.TOOL_FUNCTIONS)
            .params({ id: id.value, tool_id: toolRowId })
            .execute()
        return response.items.map(toAgentToolFunction)
    }

    return {
        agent,
        pending,
        error,
        actionError,
        refresh,
        update,
        remove,
        addTool,
        removeTool,
        listToolFunctions,
    }
}

export type AgentContext = ReturnType<typeof useAgent>

const AGENT_CONTEXT_KEY: InjectionKey<AgentContext> = Symbol('agent-context')

export function provideAgentContext(context: AgentContext) {
    provide(AGENT_CONTEXT_KEY, context)
}

export function useAgentContext(): AgentContext {
    const context = inject(AGENT_CONTEXT_KEY)
    if (!context) throw new Error('useAgentContext doit être appelé dans une page agent.')
    return context
}
