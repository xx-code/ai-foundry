<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import ModalAddAiProviderKey from '~/components/modal/ModalAddAiProviderKey.vue'
import ModalEditAiProviderKey from '~/components/modal/ModalEditAiProviderKey.vue'
import ModalAddUserMcpServer from '~/components/modal/ModalAddUserMcpServer.vue'
import ModalEditUserMcpServer from '~/components/modal/ModalEditUserMcpServer.vue'
import { API_ROUTES } from '~/shared/routes'
import type { AiProviderKey } from '~/types/ui/aiProviderKey'
import type { UserMcpServer } from '~/types/ui/userMcpServer'
import { getErrorMessage } from '~/utils/error'

const overlay = useOverlay()

const aiProviderKeyModal = overlay.create(ModalAddAiProviderKey)
const aiProviderKeyEditModal = overlay.create(ModalEditAiProviderKey)
const mcpModal = overlay.create(ModalAddUserMcpServer)
const mcpEditModal = overlay.create(ModalEditUserMcpServer)

const { keys: aiKeys, pending: pendingKeys, refresh: refreshKeys, remove: deleteAiKey } = useAiProviderKeys()
const { servers: mcps, pending: pendingMcps, refresh: refreshMcps } = useUserMcpServers()

const error = ref<string | null>(null)
const busyId = ref<string | null>(null)

onMounted(() => {
    Promise.all([refreshKeys(), refreshMcps()]).catch((e) => {
        error.value = getErrorMessage(e, 'Impossible de charger les réglages.')
    })
})

const aiColumns: TableColumn<AiProviderKey>[] = [
    { accessorKey: 'name', header: 'Nom' },
    { accessorKey: 'provider', header: 'Fournisseur' },
    { accessorKey: 'apiKey', header: 'Clé API (masquée)' }
]

const mcpColumns: TableColumn<UserMcpServer>[] = [
    { accessorKey: 'app', header: 'Application' },
    { accessorKey: 'cred.apiKey', header: 'Clé API' }
]

function openAddAiKey() {
    aiProviderKeyModal.open({ onClose: (refreshNeeded: boolean) => { if (refreshNeeded) refreshKeys() } })
}

function openEditAiKey(key: AiProviderKey) {
    aiProviderKeyEditModal.open({ aiKey: key, onClose: (refreshNeeded: boolean) => { if (refreshNeeded) refreshKeys() } })
}

function openAddMcp() {
    mcpModal.open({ onClose: (refreshNeeded: boolean) => { if (refreshNeeded) refreshMcps() } })
}

function openEditMcp(mcp: UserMcpServer) {
    mcpEditModal.open({ mcp, onClose: (refreshNeeded: boolean) => { if (refreshNeeded) refreshMcps() } })
}

async function onDeleteAiKey(key: AiProviderKey) {
    busyId.value = key.id
    error.value = null
    try {
        await deleteAiKey(key.id)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de supprimer cette clé.')
    } finally {
        busyId.value = null
    }
}

async function onDeleteMcp(mcp: UserMcpServer) {
    busyId.value = mcp.id
    error.value = null
    try {
        await ApiLinkBuilder.route(API_ROUTES.USER_MCP_SERVER.DELETE_MCP)
            .params({ mcp_id: mcp.id })
            .execute()
        await refreshMcps()
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de supprimer ce serveur MCP.')
    } finally {
        busyId.value = null
    }
}
</script>

<template>
    <div class="space-y-8">
        <div class="flex items-center justify-between">
            <h1 class="font-display text-lg font-medium">Réglages</h1>
        </div>

        <UAlert v-if="error" color="error" variant="soft" :title="error" />

        <section class="space-y-3">
            <div class="flex items-center justify-between">
                <h2 class="font-display text-sm font-medium">Clés API des fournisseurs IA</h2>
                <UButton label="Ajouter une clé" icon="i-lucide-plus" size="sm" color="primary" @click="openAddAiKey" />
            </div>
            <UiDataTable :data="aiKeys" :columns="aiColumns" :loading="pendingKeys">
                <template #name-cell="{ row }">
                    <div class="flex items-center justify-between">
                        <span>{{ row.original.name }}</span>
                        <div class="flex items-center gap-2">
                            <UButton size="xs" variant="ghost" icon="i-lucide-pencil" @click.stop="openEditAiKey(row.original)" />
                            <UButton
                                size="xs"
                                variant="ghost"
                                color="error"
                                icon="i-lucide-trash-2"
                                :loading="busyId === row.original.id"
                                @click.stop="onDeleteAiKey(row.original)"
                            />
                        </div>
                    </div>
                </template>
                <template #apiKey-cell="{ row }">
                    <span class="truncate max-w-[200px] block font-mono">{{ row.original.apiKey }}</span>
                </template>
                <template #empty>
                    Aucune clé fournisseur. Ajoute une clé pour pouvoir déployer un modèle.
                </template>
            </UiDataTable>
        </section>

        <section class="space-y-3">
            <div class="flex items-center justify-between">
                <h2 class="font-display text-sm font-medium">Outils MCP utilisateur</h2>
                <UButton label="Ajouter un MCP" icon="i-lucide-plus" size="sm" color="primary" @click="openAddMcp" />
            </div>
            <UiDataTable :data="mcps" :columns="mcpColumns" :loading="pendingMcps">
                <template #app-cell="{ row }">
                    <div class="flex items-center justify-between">
                        <span>{{ row.original.app }}</span>
                        <div class="flex items-center gap-2">
                            <UButton size="xs" variant="ghost" icon="i-lucide-pencil" @click.stop="openEditMcp(row.original)" />
                            <UButton
                                size="xs"
                                variant="ghost"
                                color="error"
                                icon="i-lucide-trash-2"
                                :loading="busyId === row.original.id"
                                @click.stop="onDeleteMcp(row.original)"
                            />
                        </div>
                    </div>
                </template>
                <template #cred.apiKey-cell="{ row }">
                    <span class="truncate max-w-[200px] block">{{ row.original.cred.apiKey }}</span>
                </template>
                <template #empty>
                    Aucun serveur MCP configuré.
                </template>
            </UiDataTable>
        </section>
    </div>
</template>
