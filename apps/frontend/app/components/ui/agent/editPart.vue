<script setup lang="ts">
import { ModelToolType } from '~/shared/constants/model'
import type { Agent, AgentDraft } from '~/types/ui/agent'
import type { Model } from '~/types/ui/model'
import type { UserMcpServer } from '~/types/ui/userMcpServer'

const props = defineProps<{
    agent: Agent
    models: Model[]
    mcpServers: UserMcpServer[]
    saving?: boolean
    error?: string | null
}>()

const emit = defineEmits<{
    save: [draft: AgentDraft]
    addTool: [type: ModelToolType, toolId?: string]
    removeTool: [toolRowId: string]
    delete: []
}>()

function toDraft(agent: Agent): AgentDraft {
    return {
        name: agent.name,
        modelId: agent.modelId,
        instruction: agent.instruction ?? ''
    }
}

const draft = ref<AgentDraft>(toDraft(props.agent))
const selectedMcp = ref<string>('')

watch(() => props.agent, (agent) => { draft.value = toDraft(agent) }, { deep: true })

const isDirty = computed(() => JSON.stringify(draft.value) !== JSON.stringify(toDraft(props.agent)))
const modelItems = computed(() => props.models.map((m) => ({ label: m.name, value: m.id })))
const mcpItems = computed(() => props.mcpServers.map((m) => ({ label: m.app, value: m.id })))
const mcpTools = computed(() => props.agent.tools.filter((t) => t.toolType === ModelToolType.MCP_SERVER))
const usedMcpIds = computed(() => new Set(mcpTools.value.map((t) => t.toolId)))
const availableMcpItems = computed(() => mcpItems.value.filter((item) => !usedMcpIds.value.has(item.value)))

const hasWebSearch = computed(() => props.agent.tools.some((t) => t.toolType === ModelToolType.WEB_SEARCH))
const hasCodeInterpreter = computed(() => props.agent.tools.some((t) => t.toolType === ModelToolType.CODE_INTERPRETOR))

function reset() {
    draft.value = toDraft(props.agent)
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
                    @click="emit('save', draft)"
                />
            </div>
        </div>
    </section>
</template>
