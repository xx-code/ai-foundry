<script setup lang="ts">
import ModalAddPlaybook from '~/components/modal/ModalAddPlaybook.vue'
import ModalEditPlaybook from '~/components/modal/ModalEditPlaybook.vue'
import type { Playbook } from '~/types/ui/playbook'
import { getErrorMessage } from '~/utils/error'

const { agent } = useAgentContext()
const agentId = computed(() => agent.value?.id ?? '')
const { playbooks, agentPlaybooks, pending, refresh, remove, attach, detach } = usePlaybooks()
const overlay = useOverlay()

const addModal = overlay.create(ModalAddPlaybook)
const editModal = overlay.create(ModalEditPlaybook)

const error = ref<string | null>(null)
const busyId = ref<string | null>(null)

onMounted(() => refresh(agentId.value))
watch(agentId, (id) => { if (id) refresh(id) })

const attachedIds = computed(() => new Set(agentPlaybooks.value.map((link) => link.playbook.id)))
const availablePlaybooks = computed(() => playbooks.value.filter((p) => !attachedIds.value.has(p.id)))

function reload() {
    return refresh(agentId.value)
}

function openAdd() {
    addModal.open({ agentId: agentId.value, onClose: (doRefresh: boolean) => { if (doRefresh) reload() } })
}

function openEdit(playbook: Playbook) {
    editModal.open({ playbook, onClose: (doRefresh: boolean) => { if (doRefresh) reload() } })
}

async function runAction(id: string, action: () => Promise<void>, fallback: string) {
    busyId.value = id
    error.value = null
    try {
        await action()
        await reload()
    } catch (e) {
        error.value = getErrorMessage(e, fallback)
    } finally {
        busyId.value = null
    }
}

function onDelete(playbook: Playbook) {
    const isOk = confirm()
    if (isOk)
        return runAction(playbook.id, () => remove(playbook.id), 'Impossible de supprimer ce playbook.')
    return
}

function onAttach(playbook: Playbook) {
    return runAction(playbook.id, () => attach(agentId.value, playbook.id), 'Impossible d’attacher ce playbook.')
}

function onDetach(linkId: string) {
    return runAction(linkId, () => detach(agentId.value, linkId), 'Impossible de détacher ce playbook.')
}
</script>

<template>
    <div class="space-y-8 p-6">
        <div class="flex items-center justify-between">
            <div>
                <h2 class="font-display text-base font-medium">Playbooks de l’agent</h2>
                <p class="font-mono text-[11px] text-neutral-600">
                    Les instructions Markdown des playbooks attachés guident l’agent pendant ses exécutions.
                </p>
            </div>
            <UButton class="rounded-xs" color="secondary" icon="i-lucide-plus" label="Créer un playbook" @click="openAdd" />
        </div>

        <UAlert v-if="error" color="error" variant="soft" :title="error" />

        <section class="space-y-3">
            <h3 class="font-display text-xs font-medium uppercase tracking-wide">
                Attachés ({{ agentPlaybooks.length }})
            </h3>
            <div v-if="pending && !agentPlaybooks.length" class="grid gap-4 md:grid-cols-2">
                <USkeleton v-for="n in 2" :key="n" class="h-48" />
            </div>
            <div v-else-if="agentPlaybooks.length" class="grid gap-4 md:grid-cols-2">
                <UiPlaybookCard
                    v-for="link in agentPlaybooks"
                    :key="link.id"
                    :playbook="link.playbook"
                    :link-id="link.id"
                    attached
                    :busy="busyId === link.id || busyId === link.playbook.id"
                    @edit="openEdit"
                    @delete="onDelete"
                    @detach="onDetach"
                />
            </div>
            <div v-else class="border border-neutral-900 bg-white p-8 text-center font-mono text-xs text-neutral-500">
                Aucun playbook attaché à cet agent.
            </div>
        </section>

        <section class="space-y-3">
            <div class="flex items-center justify-between">
                <h3 class="font-display text-xs font-medium uppercase tracking-wide">
                    Bibliothèque disponible ({{ availablePlaybooks.length }})
                </h3>
                <NuxtLink to="/playbooks" class="font-mono text-[11px] underline">Gérer tous les playbooks</NuxtLink>
            </div>
            <div v-if="availablePlaybooks.length" class="grid gap-4 md:grid-cols-2">
                <UiPlaybookCard
                    v-for="playbook in availablePlaybooks"
                    :key="playbook.id"
                    :playbook="playbook"
                    :busy="busyId === playbook.id"
                    @edit="openEdit"
                    @delete="onDelete"
                    @attach="onAttach"
                />
            </div>
            <p v-else class="font-mono text-xs text-neutral-500">Tous tes playbooks sont déjà attachés.</p>
        </section>
    </div>
</template>
