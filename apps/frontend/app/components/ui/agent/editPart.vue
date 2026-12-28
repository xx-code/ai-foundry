<script setup lang="ts">
import { ModelToolType } from '~/shared/constants/model'
import type { Agent, AgentDraft } from '~/types/ui/agent'
import type { Model } from '~/types/ui/model'
import type { UserMcpServer } from '~/types/ui/userMcpServer'
import { getErrorMessage } from '~/utils/error'

const props = defineProps<{
    agent: Agent
    allowedTools: string[] | null
    models: Model[]
    mcpServers: UserMcpServer[]
    saving?: boolean
    error?: string | null
}>()

const emit = defineEmits<{
    save: [draft: AgentDraft]
    addTool: [type: ModelToolType, toolId?: string]
    removeTool: [toolRowId: string]
    resetAllowedTools: []
    delete: []
}>()

function toDraft(agent: Agent, allowedTools = agent.allowedTools): AgentDraft {
    return {
        name: agent.name,
        modelId: agent.modelId,
        instruction: agent.instruction ?? '',
        allowedTools: allowedTools === null ? null : [...allowedTools],
        outputSchema: agent.outputSchema === null ? null : { ...agent.outputSchema }
    }
}

const draft = ref<AgentDraft>(toDraft(props.agent, props.allowedTools))
const outputSchemaJson = ref(formatOutputSchema(props.agent.outputSchema))
const outputSchemaError = ref<string | null>(null)
const selectedMcp = ref<string>('')

watch(() => props.agent, (agent) => {
    draft.value = toDraft(agent, props.allowedTools)
    outputSchemaJson.value = formatOutputSchema(agent.outputSchema)
    outputSchemaError.value = null
}, { deep: true })
watch(() => props.allowedTools, (allowedTools) => {
    draft.value.allowedTools = allowedTools === null ? null : [...allowedTools]
}, { deep: true })

const isDirty = computed(() => (
    JSON.stringify(draft.value) !== JSON.stringify(toDraft(props.agent))
    || outputSchemaJson.value !== formatOutputSchema(props.agent.outputSchema)
))
const modelItems = computed(() => props.models.map((m) => ({ label: m.name, value: m.id })))
const mcpItems = computed(() => props.mcpServers.map((m) => ({ label: m.app, value: m.id })))
const mcpTools = computed(() => props.agent.tools.filter((t) => t.toolType === ModelToolType.MCP_SERVER))
const usedMcpIds = computed(() => new Set(mcpTools.value.map((t) => t.toolId)))
const availableMcpItems = computed(() => mcpItems.value.filter((item) => !usedMcpIds.value.has(item.value)))

const hasWebSearch = computed(() => props.agent.tools.some((t) => t.toolType === ModelToolType.WEB_SEARCH))
const hasCodeInterpreter = computed(() => props.agent.tools.some((t) => t.toolType === ModelToolType.CODE_INTERPRETOR))

function reset() {
    draft.value = toDraft(props.agent, props.agent.allowedTools)
    outputSchemaJson.value = formatOutputSchema(props.agent.outputSchema)
    outputSchemaError.value = null
    emit('resetAllowedTools')
}

function formatOutputSchema(schema: Record<string, unknown> | null): string {
    return schema === null ? '' : JSON.stringify(schema, null, 2)
}

function parseOutputSchema(value: string): Record<string, unknown> | null {
    if (!value.trim()) return null
    const parsed: unknown = JSON.parse(value)
    if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
        throw new Error('Le schéma de sortie doit être un objet JSON.')
    }
    return parsed as Record<string, unknown>
}

function save() {
    outputSchemaError.value = null
    try {
        emit('save', {
            ...draft.value,
            outputSchema: parseOutputSchema(outputSchemaJson.value)
        })
    } catch (e) {
        outputSchemaError.value = getErrorMessage(e, 'Vérifie le schéma de sortie JSON.')
    }
}

function onToggleSystemTool(checked: boolean, type: ModelToolType) {
    const existing = props.agent.tools.find((t) => t.toolType === type)
    if (checked && !existing) emit('addTool', type)
    else if (!checked && existing) emit('removeTool', existing.id)
}

function attachMcp() {
    if (!selectedMcp.value) return
    emit('addTool', ModelToolType.MCP_SERVER, selectedMcp.value)
    selectedMcp.value = ''
}
</script>

<template>
    <section class="flex flex-col min-h-0 overflow-y-auto">
        <div class="p-5 border-b border-neutral-900 space-y-2">
            <label for="agent-name" class="block font-display text-xs font-medium">Nom</label>
            <UInput id="agent-name" v-model="draft.name" class="w-full" />
        </div>

        <div class="p-5 border-b border-neutral-900 space-y-2">
            <label for="agent-model" class="block font-display text-xs font-medium">Modèle</label>
            <USelect
                id="agent-model"
                v-model="draft.modelId"
                :items="modelItems"
                value-key="value"
                label-key="label"
                class="w-full"
            />
        </div>

        <div class="p-5 border-b border-neutral-900 space-y-2">
            <label for="agent-instruction" class="block font-display text-xs font-medium">Instruction système</label>
            <UTextarea
                id="agent-instruction"
                v-model="draft.instruction"
                :rows="8"
                autoresize
                class="w-full"
                placeholder="Décris le rôle et le comportement attendus de l’agent."
            />
        </div>

        <div class="p-5 border-b border-neutral-900 space-y-2">
            <label for="agent-output-schema" class="block font-display text-xs font-medium">
                Schéma de sortie (JSON Schema, optionnel)
            </label>
            <p class="font-mono text-[10px] text-neutral-500">
                Défini pour demander une réponse JSON structurée; laisse vide pour une réponse libre.
            </p>
            <UTextarea
                id="agent-output-schema"
                v-model="outputSchemaJson"
                :rows="7"
                class="w-full font-mono"
                placeholder='{"type":"object","properties":{},"required":[]}'
            />
            <p v-if="outputSchemaError" class="font-mono text-xs text-red-600">
                {{ outputSchemaError }}
            </p>
        </div>

        <div class="p-5 border-b border-neutral-900 space-y-3">
            <div class="flex items-center justify-between">
                <h2 class="font-display text-xs font-medium">Outils</h2>
                <span class="font-mono text-[10px]">{{ agent.tools.length }}</span>
            </div>

            <div class="space-y-2">
                <div class="flex items-center justify-between border border-neutral-900 bg-white px-3 py-2">
                    <span class="font-mono text-xs">Web Search</span>
                    <USwitch
                        :model-value="hasWebSearch"
                        @update:model-value="(val: boolean) => onToggleSystemTool(val, ModelToolType.WEB_SEARCH)"
                    />
                </div>
                <div class="flex items-center justify-between border border-neutral-900 bg-white px-3 py-2">
                    <span class="font-mono text-xs">Code Interpreter</span>
                    <USwitch
                        :model-value="hasCodeInterpreter"
                        @update:model-value="(val: boolean) => onToggleSystemTool(val, ModelToolType.CODE_INTERPRETOR)"
                    />
                </div>
            </div>

            <div class="space-y-2">
                <div class="font-mono text-[10px] text-neutral-600">Serveurs MCP</div>
                <ul v-if="mcpTools.length" class="space-y-1.5">
                    <li
                        v-for="tool in mcpTools"
                        :key="tool.id"
                        class="flex items-center justify-between border border-neutral-900 bg-white px-3 py-2 font-mono text-xs"
                    >
                        <span class="truncate">{{ tool.name }}</span>
                        <UButton size="xs" variant="ghost" color="error" icon="i-lucide-trash-2" @click="emit('removeTool', tool.id)" />
                    </li>
                </ul>
                <p v-else class="font-mono text-xs text-neutral-500">Aucun MCP attaché.</p>

                <div v-if="availableMcpItems.length" class="flex items-center gap-2">
                    <USelect
                        v-model="selectedMcp"
                        :items="availableMcpItems"
                        value-key="value"
                        label-key="label"
                        class="flex-1"
                        placeholder="Choisir un MCP"
                    />
                    <UButton
                        class="rounded-xs"
                        color="secondary"
                        size="sm"
                        icon="i-lucide-plus"
                        :disabled="!selectedMcp"
                        @click="attachMcp"
                    />
                </div>
            </div>
        </div>

        <UAlert v-if="error" class="m-4" color="error" variant="soft" :title="error" />

        <div class="sticky bottom-0 mt-auto flex items-center justify-between gap-2 p-4 border-t border-neutral-900 bg-[#fff9ec]">
            <UButton
                class="rounded-xs"
                color="error"
                variant="ghost"
                icon="i-lucide-trash-2"
                label="Supprimer"
                @click="emit('delete')"
            />
            <div class="flex items-center gap-2">
                <UButton
                    class="rounded-xs"
                    color="neutral"
                    variant="ghost"
                    label="Annuler"
                    :disabled="!isDirty || saving"
                    @click="reset"
                />
                <UButton
                    class="rounded-xs"
                    color="secondary"
                    label="Enregistrer"
                    :loading="saving"
                    :disabled="!isDirty"
                    @click="save"
                />
            </div>
        </div>
    </section>
</template>
