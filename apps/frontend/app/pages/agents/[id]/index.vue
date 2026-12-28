<script setup lang="ts">
import type { AgentDraft } from '~/types/ui/agent'
import type { ModelToolType } from '~/shared/constants/model'
import { getErrorMessage } from '~/utils/error'

const { agent, actionError, update, remove, addTool, removeTool } = useAgentContext()
const { models, refresh: refreshModels } = useModels()
const { servers: mcpServers, refresh: refreshMcpServers } = useUserMcpServers()

const allowedToolsDraft = ref<string[] | null>(null)
const saving = ref(false)
const error = ref<string | null>(null)

watch(() => agent.value?.allowedTools, (allowedTools) => {
    allowedToolsDraft.value = allowedTools == null ? null : [...allowedTools]
}, { immediate: true, deep: true })

onMounted(async () => {
    await Promise.all([refreshModels(), refreshMcpServers()])
})

async function onSave(draft: AgentDraft) {
    saving.value = true
    error.value = null
    try {
        await update(draft)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de mettre à jour l’agent.')
    } finally {
        saving.value = false
    }
}

async function onAddTool(type: ModelToolType, toolId?: string) {
    error.value = null
    try {
        await addTool(type, toolId)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible d’ajouter cet outil.')
    }
}

async function onRemoveTool(toolRowId: string) {
    error.value = null
    try {
        await removeTool(toolRowId)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de retirer cet outil.')
    }
}

async function onDelete() {
    error.value = null
    try {
        await remove()
        await navigateTo('/agents')
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de supprimer cet agent.')
    }
}

function resetAllowedTools() {
    const allowedTools = agent.value?.allowedTools
    allowedToolsDraft.value = allowedTools == null ? null : [...allowedTools]
}
</script>

<template>
    <div class="h-full min-h-0">
        <div v-if="agent" class="grid flex-1 min-h-0 grid-cols-1 lg:grid-cols-[minmax(340px,2fr)_3fr]">
            <UiAgentEditPart
                class="border-b lg:border-b-0 lg:border-r border-neutral-900"
                :agent="agent"
                :allowed-tools="allowedToolsDraft"
                :models="models"
                :mcp-servers="mcpServers"
                :saving="saving"
                :error="error || actionError"
                @save="onSave"
                @add-tool="onAddTool"
                @remove-tool="onRemoveTool"
                @reset-allowed-tools="resetAllowedTools"
                @delete="onDelete"
            />

            <div class="min-w-0 space-y-4 p-6">
                <UiAgentToolFunctions
                    v-model="allowedToolsDraft"
                    :agent="agent"
                />
                <div class="border border-neutral-900 bg-white p-5 space-y-3">
                    <h2 class="font-display text-sm font-medium">Résumé</h2>
                    <dl class="grid grid-cols-[120px_1fr] gap-y-2 font-mono text-xs">
                        <dt class="text-neutral-600">Identifiant</dt>
                        <dd class="break-all">{{ agent.id }}</dd>
                        <dt class="text-neutral-600">Modèle</dt>
                        <dd>{{ agent.modelName }}</dd>
                        <dt class="text-neutral-600">Outils</dt>
                        <dd>{{ agent.tools.length }}</dd>
                    </dl>
                </div>
                <div class="flex flex-wrap gap-2">
                    <UButton class="rounded-xs" color="secondary" icon="i-lucide-book-open" label="Gérer les playbooks" :to="`/agents/${agent.id}/playbooks`" />
                    <UButton class="rounded-xs" color="neutral" icon="i-lucide-terminal" label="Ouvrir le playground" :to="`/agents/${agent.id}/playground`" />
                </div>
            </div>
        </div>
    </div>
</template>
