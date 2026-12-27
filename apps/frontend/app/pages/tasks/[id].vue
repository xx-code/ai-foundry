<script setup lang="ts">
import type { Agent } from '~/types/ui/agent'
import type { Task, TaskDraft } from '~/types/ui/task'
import type { Trigger } from '~/types/ui/trigger'
import ModalSetupTaskTrigger from '~/components/modal/ModalSetupTaskTrigger.vue'
import { TriggerStatus } from '~/shared/constants/trigger'
import { getErrorMessage } from '~/utils/error'

const route = useRoute()
const taskId = computed(() => String(route.params.id))
const isNew = computed(() => taskId.value === 'new')
const tasksApi = useTasks()
const agentsApi = useAgents()
const triggerApi = useTrigger()

// TODO(chore:code-refactor) setup trigger modal -- useState
const overlay = useOverlay()
const triggerModal = overlay.create(ModalSetupTaskTrigger) 
//----

const task = ref<Task | null>(null)
const name = ref('')
const agentId = ref('')
const inputJson = ref('{}')
const outputSchemaJson = ref(JSON.stringify({ type: 'object', properties: {}, required: [] }, null, 2))

const pending = ref(true)
const saving = ref(false)
const error = ref<string | null>(null)
const actionError = ref<string | null>(null)

const agentItems = computed(() => agentsApi.agents.value.map((agent: Agent) => ({
    label: agent.name,
    value: agent.id,
})))
const taskTriggers = computed(() => triggerApi.triggers.value.filter((trigger) => trigger.targetId === task.value?.id))

async function load() {
    pending.value = true
    error.value = null
    try {
        await agentsApi.refresh()
        if (agentsApi.error.value) throw new Error(agentsApi.error.value)
        if (!isNew.value) {
            const [loadedTask] = await Promise.all([
                tasksApi.get(taskId.value),
                triggerApi.refresh(),
            ])
            task.value = loadedTask
            name.value = loadedTask.name
            agentId.value = loadedTask.agentId
            inputJson.value = JSON.stringify(loadedTask.input, null, 2)
            outputSchemaJson.value = JSON.stringify(loadedTask.outputSchema, null, 2)
        }
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de charger la tâche.')
    } finally {
        pending.value = false
    }
}

onMounted(load)
watch(taskId, load)

function parseObject(value: string, label: string): Record<string, unknown> {
    const parsed: unknown = JSON.parse(value)
    if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
        throw new Error(`${label} doit être un objet JSON.`)
    }
    return parsed as Record<string, unknown>
}

async function onSave() {
    actionError.value = null
    if (!name.value.trim()) {
        actionError.value = 'Le nom de la tâche est obligatoire.'
        return
    }
    if (!agentId.value) {
        actionError.value = 'Sélectionne un agent pour cette tâche.'
        return
    }

    let draft: TaskDraft
    try {
        draft = {
            name: name.value.trim(),
            agentId: agentId.value,
            input: parseObject(inputJson.value, 'Les entrées'),
            outputSchema: parseObject(outputSchemaJson.value, 'Le schéma de sortie'),
        }
    } catch (e) {
        actionError.value = getErrorMessage(e, 'Vérifie les objets JSON.')
        return
    }

    saving.value = true
    try {
        if (isNew.value) {
            const id = await tasksApi.create(draft)
            await navigateTo(`/tasks/${id}`)
        } else {
            await tasksApi.update(taskId.value, draft)
            if (task.value) task.value = { ...task.value, ...draft }
        }
    } catch (e) {
        actionError.value = getErrorMessage(e, 'Impossible d’enregistrer la tâche.')
    } finally {
        saving.value = false
    }
}

function openTriggerModal(trigger?: Trigger) {
    if (!task.value) return
    triggerModal.open({
        taskId: task.value.id,
        trigger,
        onClose: (doRefresh: boolean) => {
            if (doRefresh) triggerApi.refresh()
        },
    })
}

async function deleteTrigger(trigger: Trigger) {
    if (!confirm(`Supprimer le déclencheur « ${trigger.name} » ?`)) return
    actionError.value = null
    try {
        await triggerApi.remove(trigger.id)
        await triggerApi.refresh()
    } catch (e) {
        actionError.value = getErrorMessage(e, 'Impossible de supprimer le déclencheur.')
    }
}

function displayDate(date: string | null) {
    return date ? new Date(date).toLocaleString() : 'Non planifié'
}
</script>

<template>
    <div class="flex h-full min-h-0 flex-col">
        <div class="h-14 flex-none flex items-center gap-3 px-6 border-b border-neutral-900">
            <NuxtLink
                to="/tasks"
                class="grid place-items-center size-7 border border-neutral-900 bg-white
                       transition-all duration-150 hover:bg-secondary-500 hover:-translate-x-px hover:-translate-y-px
                       hover:shadow-[2px_2px_0_#171717]"
                aria-label="Retour aux tâches"
            >
                <UIcon name="i-lucide-arrow-left" class="size-4" />
            </NuxtLink>
            <h1 class="font-display text-sm font-medium">{{ isNew ? 'Nouvelle tâche' : task?.name ?? 'Tâche' }}</h1>
        </div>

        <UAlert v-if="error" class="m-4" color="error" variant="soft" :title="error" />
        <USkeleton v-else-if="pending" class="m-6 h-96" />

        <div v-else class="flex-1 min-h-0 overflow-y-auto">
            <div class="mx-auto max-w-4xl space-y-6 p-6">
                <UAlert v-if="actionError" color="error" variant="soft" :title="actionError" />

                <section class="space-y-4 border border-neutral-900 bg-[#fff9ec] p-5">
                    <div>
                        <h2 class="font-display text-sm font-medium">Configuration</h2>
                        <p class="mt-1 font-mono text-[10px] text-neutral-600">Définis l’agent, les entrées et le format attendu.</p>
                    </div>

                    <UFormField label="Nom" name="name" required>
                        <UInput v-model="name" class="w-full" placeholder="Résumé hebdomadaire" />
                    </UFormField>
                    <UFormField label="Agent" name="agentId" required>
                        <USelect
                            v-model="agentId"
                            :items="agentItems"
                            value-key="value"
                            label-key="label"
                            class="w-full"
                            placeholder="Sélectionner un agent"
                        />
                    </UFormField>
                    <UFormField label="Entrées (objet JSON)" name="input">
                        <UTextarea v-model="inputJson" :rows="6" class="w-full font-mono" />
                    </UFormField>
                    <UFormField label="Schéma de sortie (JSON Schema)" name="outputSchema" required>
                        <UTextarea v-model="outputSchemaJson" :rows="10" class="w-full font-mono" />
                    </UFormField>

                    <div class="flex justify-end border-t border-neutral-900 pt-4">
                        <div class="flex gap-2">
                            <UButton label="Annuler" color="neutral" variant="ghost" to="/tasks" />
                            <UButton
                                :label="isNew ? 'Créer la tâche' : 'Enregistrer'"
                                color="secondary"
                                :loading="saving"
                                :disabled="!agentItems.length"
                                @click="onSave"
                            />
                        </div>
                    </div>
                </section>

                <section v-if="!isNew" class="space-y-4 border border-neutral-900 bg-[#fff9ec] p-5">
                    <div class="flex items-start justify-between gap-3">
                        <div>
                            <h2 class="font-display text-sm font-medium">Déclencheurs</h2>
                            <p class="mt-1 font-mono text-[10px] text-neutral-600">Planifie cette tâche sans quitter sa page.</p>
                        </div>
                        <UButton
                            label="Ajouter"
                            size="sm"
                            color="secondary"
                            icon="i-lucide-plus"
                            @click="openTriggerModal()"
                        />
                    </div>

                    <UAlert v-if="triggerApi.error.value" color="error" variant="soft" :title="triggerApi.error.value" />
                    <p v-else-if="!taskTriggers.length" class="font-mono text-xs text-neutral-500">Aucun déclencheur configuré.</p>
                    <ul v-else class="divide-y divide-neutral-900 border border-neutral-900">
                        <li v-for="trigger in taskTriggers" :key="trigger.id" class="flex items-center gap-3 p-3">
                            <div class="min-w-0 flex-1">
                                <div class="truncate font-mono text-xs font-medium">{{ trigger.name }}</div>
                                <div class="mt-1 font-mono text-[10px] text-neutral-600">
                                    {{ trigger.triggerType }} · {{ trigger.status }} · Prochaine exécution : {{ displayDate(trigger.nextRunAt) }}
                                </div>
                            </div>
                            <UButton
                                v-if="trigger.status !== TriggerStatus.COMPLETED"
                                size="xs"
                                variant="ghost"
                                icon="i-lucide-pencil"
                                aria-label="Modifier le déclencheur"
                                @click="openTriggerModal(trigger)"
                            />
                            <UButton
                                size="xs"
                                variant="ghost"
                                color="error"
                                icon="i-lucide-trash-2"
                                aria-label="Supprimer le déclencheur"
                                @click="deleteTrigger(trigger)"
                            />
                        </li>
                    </ul>
                </section>
            </div>
        </div>
    </div>
</template>
