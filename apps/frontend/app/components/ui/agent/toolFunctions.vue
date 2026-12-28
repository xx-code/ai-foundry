<script setup lang="ts">
import type { Agent, AgentToolFunction } from '~/types/ui/agent'
import { getErrorMessage } from '~/utils/error'

const props = defineProps<{
    agent: Agent
    modelValue: string[] | null
}>()

const emit = defineEmits<{
    'update:modelValue': [allowedTools: string[] | null]
}>()

const { listToolFunctions } = useAgentContext()
const toolFunctions = ref<AgentToolFunction[]>([])
const pending = ref(false)
const error = ref<string | null>(null)
let requestSequence = 0

const allToolsAllowed = computed(() => props.modelValue === null)

watch(
    () => props.agent.tools.map((tool) => tool.id).join('|'),
    loadToolFunctions,
    { immediate: true }
)

async function loadToolFunctions() {
    const sequence = ++requestSequence
    pending.value = true
    error.value = null
    try {
        const catalogs = await Promise.all(
            props.agent.tools.map((tool) => listToolFunctions(tool.id))
        )
        if (sequence !== requestSequence) return

        const byName = new Map<string, AgentToolFunction>()
        for (const fn of catalogs.flat()) {
            if (!byName.has(fn.name)) byName.set(fn.name, fn)
        }
        toolFunctions.value = [...byName.values()].sort((a, b) => a.name.localeCompare(b.name))
    } catch (e) {
        if (sequence !== requestSequence) return
        toolFunctions.value = []
        error.value = getErrorMessage(e, 'Impossible de charger les fonctions des outils.')
    } finally {
        if (sequence === requestSequence) pending.value = false
    }
}

function setAllToolsAllowed(allowed: boolean) {
    emit('update:modelValue', allowed ? null : [])
}

function setToolAllowed(name: string, checked: boolean | 'indeterminate') {
    const selected = new Set(props.modelValue ?? toolFunctions.value.map((fn) => fn.name))
    if (checked === true) selected.add(name)
    else selected.delete(name)
    emit('update:modelValue', [...selected])
}

function isToolAllowed(name: string): boolean {
    return props.modelValue === null || props.modelValue.includes(name)
}
</script>

<template>
    <section class="space-y-4 border border-neutral-900 bg-white p-5">
        <div class="flex items-center justify-between gap-4">
            <div>
                <h2 class="font-display text-sm font-medium">Fonctions autorisées</h2>
                <p class="font-mono text-[10px] text-neutral-500">
                    Les noms correspondent aux fonctions exposées par les outils attachés.
                </p>
            </div>
            <USwitch
                :model-value="allToolsAllowed"
                aria-label="Autoriser toutes les fonctions"
                @update:model-value="setAllToolsAllowed"
            />
        </div>

        <UAlert v-if="error" color="error" variant="soft" :title="error" />
        <div v-else-if="pending" class="space-y-2">
            <USkeleton v-for="n in 3" :key="n" class="h-11" />
        </div>
        <ul v-else-if="toolFunctions.length" class="max-h-96 divide-y divide-neutral-200 overflow-y-auto border border-neutral-200">
            <li
                v-for="fn in toolFunctions"
                :key="fn.name"
                class="flex items-center gap-4 px-3 py-2.5"
            >
                <UCheckbox
                    :model-value="isToolAllowed(fn.name)"
                    :label="fn.name"
                    class="shrink-0"
                    @update:model-value="(checked: boolean | 'indeterminate') => setToolAllowed(fn.name, checked)"
                />
                <span 
                    v-if="fn.description" 
                    class="ml-auto min-w-0 truncate font-mono text-[10px] text-neutral-500"
                    :title="fn.description">
                    {{ fn.description }}
                </span>
            </li>
        </ul>
        <p v-else class="border border-dashed border-neutral-300 p-4 font-mono text-xs text-neutral-500">
            Aucun outil attaché avec des fonctions disponibles.
        </p>
    </section>
</template>
