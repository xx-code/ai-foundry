<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import ModalAddAgent from '~/components/modal/ModalAddAgent.vue'
import type { AgentTableItem } from '~/types/ui/agent'
import { getErrorMessage } from '~/utils/error'

const { rows, pending, error, refresh, remove } = useAgents()
const overlay = useOverlay()
const addAgentModal = overlay.create(ModalAddAgent)

const columns: TableColumn<AgentTableItem>[] = [
    { accessorKey: 'name', header: 'Nom' },
    { accessorKey: 'model', header: 'Modèle' },
    { accessorKey: 'instruction', header: 'Instruction' }
]

const actionError = ref<string>()
const busyId = ref<string | null>(null)

onMounted(refresh)

function openAddModal() {
    addAgentModal.open({
        onClose: (doRefresh: boolean, createdId?: string) => {
            if (createdId) navigateTo(`/agents/${createdId}`)
            else if (doRefresh) refresh()
        }
    })
}

function openAgent(agent: AgentTableItem) {
    navigateTo(`/agents/${agent.id}`)
}

async function deleteAgent(agent: AgentTableItem) {
    busyId.value = agent.id
    actionError.value = undefined
    try {
        await remove(agent.id)
    } catch (e) {
        actionError.value = getErrorMessage(e, 'Impossible de supprimer cet agent.')
    } finally {
        busyId.value = null
    }
}
</script>

<template>
    <div class="space-y-4">
        <div class="flex items-center justify-between">
            <div>
                <h1 class="font-display text-lg font-medium">Agents</h1>
                <p class="font-mono text-[11px] text-neutral-600">Crée tes agents, attache des outils et des playbooks, puis teste-les.</p>
            </div>
            <UButton
                class="rounded-xs"
                color="secondary"
                icon="i-lucide-plus"
                label="Créer un agent"
                @click="openAddModal"
            />
        </div>

        <UAlert v-if="error || actionError" color="error" variant="soft" :title="error || actionError" />

        <UiDataTable :data="rows" :columns="columns" :loading="pending" @select="openAgent">
            <template #name-cell="{ row }">
                <div class="flex items-center justify-between gap-3">
                    <NuxtLink :to="`/agents/${row.original.id}`" class="font-medium hover:underline" @click.stop>
                        {{ row.original.name }}
                    </NuxtLink>
                    <div class="flex items-center gap-1">
                        <UButton
                            size="xs"
                            variant="ghost"
                            icon="i-lucide-pencil"
                            aria-label="Modifier"
                            @click.stop="openAgent(row.original)"
                        />
                        <UButton
                            size="xs"
                            variant="ghost"
                            color="error"
                            icon="i-lucide-trash-2"
                            aria-label="Supprimer"
                            :loading="busyId === row.original.id"
                            @click.stop="deleteAgent(row.original)"
                        />
                    </div>
                </div>
            </template>
            <template #instruction-cell="{ row }">
                <span class="block max-w-md truncate">{{ row.original.instruction }}</span>
            </template>
            <template #empty>
                Aucun agent. Déploie un modèle puis crée ton premier agent.
            </template>
        </UiDataTable>
    </div>
</template>
