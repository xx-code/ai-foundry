<script setup lang="ts">
import ModalAddPlaybook from '~/components/modal/ModalAddPlaybook.vue'
import ModalEditPlaybook from '~/components/modal/ModalEditPlaybook.vue'
import type { Playbook } from '~/types/ui/playbook'
import { getErrorMessage } from '~/utils/error'

const { playbooks, pending, refresh, remove } = usePlaybooks()
const overlay = useOverlay()
const addModal = overlay.create(ModalAddPlaybook)
const editModal = overlay.create(ModalEditPlaybook)

const error = ref<string | null>(null)
const busyId = ref<string | null>(null)

onMounted(() => refresh())

function openAdd() {
    addModal.open({ onClose: (doRefresh: boolean) => { if (doRefresh) refresh() } })
}

function openEdit(playbook: Playbook) {
    editModal.open({ playbook, onClose: (doRefresh: boolean) => { if (doRefresh) refresh() } })
}

async function onDelete(playbook: Playbook) {
    busyId.value = playbook.id
    error.value = null
    try {
        await remove(playbook.id)
        await refresh()
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de supprimer ce playbook.')
    } finally {
        busyId.value = null
    }
}
</script>

<template>
    <div class="space-y-6">
        <div class="flex items-center justify-between">
            <div>
                <h1 class="font-display text-lg font-medium">Playbooks</h1>
                <p class="font-mono text-[11px] text-neutral-600">
                    Instructions Markdown réutilisables à attacher à tes agents.
                </p>
            </div>
            <UButton class="rounded-xs" color="secondary" icon="i-lucide-plus" label="Créer un playbook" @click="openAdd" />
        </div>

        <UAlert v-if="error" color="error" variant="soft" :title="error" />

        <div v-if="pending && !playbooks.length" class="grid gap-4 md:grid-cols-2">
            <USkeleton v-for="n in 2" :key="n" class="h-48" />
        </div>
        <div v-else-if="playbooks.length" class="grid gap-4 md:grid-cols-2">
            <UiPlaybookCard
                v-for="playbook in playbooks"
                :key="playbook.id"
                :playbook="playbook"
                :busy="busyId === playbook.id"
                @edit="openEdit"
                @delete="onDelete"
            />
        </div>
        <div v-else class="border border-neutral-900 bg-white p-12 text-center font-mono text-xs text-neutral-500">
            Aucun playbook pour le moment.
        </div>
    </div>
</template>
