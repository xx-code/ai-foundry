<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { TaskTableItem } from '~/types/ui/task'
import { toTaskTableItems } from '~/mappers/task'

const tasksApi = useTasks()
const agentsApi = useAgents()
const agentNames = computed(() => new Map(agentsApi.agents.value.map((agent) => [agent.id, agent.name])))
const rows = computed(() => toTaskTableItems(tasksApi.tasks.value, agentNames.value))
const loading = computed(() => tasksApi.pending.value || agentsApi.pending.value)
const error = computed(() => tasksApi.error.value || agentsApi.error.value)

const columns: TableColumn<TaskTableItem>[] = [
    { accessorKey: 'name', header: 'Nom' },
    { accessorKey: 'agentName', header: 'Agent' },
]

onMounted(() => Promise.all([tasksApi.refresh(), agentsApi.refresh()]))

function openTask(task: TaskTableItem) {
    navigateTo(`/tasks/${task.id}`)
}

</script>

<template>
    <div class="space-y-4">
        <div class="flex items-center justify-between">
            <div>
                <h1 class="font-display text-lg font-medium">Tâches</h1>
                <p class="font-mono text-[11px] text-neutral-600">Configure les entrées, le résultat attendu et les déclencheurs de tes tâches.</p>
            </div>
            <UButton
                class="rounded-xs"
                color="secondary"
                icon="i-lucide-plus"
                label="Créer une tâche"
                to="/tasks/new"
            />
        </div>

        <UAlert v-if="error" color="error" variant="soft" :title="error" />

        <UiDataTable :data="rows" :columns="columns" :loading="loading" @select="openTask">
            <template #name-cell="{ row }">
                <div class="flex items-center justify-between gap-3">
                    <NuxtLink :to="`/tasks/${row.original.id}`" class="font-medium hover:underline" @click.stop>
                        {{ row.original.name }}
                    </NuxtLink>
                    <div class="flex items-center gap-1">
                        <UButton
                            size="xs"
                            variant="ghost"
                            icon="i-lucide-pencil"
                            aria-label="Modifier"
                            @click.stop="openTask(row.original)"
                        />
                    </div>
                </div>
            </template>
            <template #empty>
                Aucune tâche. Crée ta première tâche pour la configurer et l’automatiser.
            </template>
        </UiDataTable>
    </div>
</template>
