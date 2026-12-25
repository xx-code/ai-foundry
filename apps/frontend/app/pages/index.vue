<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import ModalDeployModel from '~/components/modal/ModalDeployModel.vue'
import type { ModelTableItem } from '~/types/ui/model'
import { getErrorMessage } from '~/utils/error'

const { cards, pending, error, refresh, remove } = useModels()
const overlay = useOverlay()
const deployModal = overlay.create(ModalDeployModel)

const columns: TableColumn<ModelTableItem>[] = [
    { accessorKey: 'name', header: 'Nom' },
    { accessorKey: 'model', header: 'Modèles' },
    { accessorKey: 'provider', header: 'Fournisseur' }
]

const actionError = ref<string>()
const busyId = ref<string | null>(null)

onMounted(refresh)

function openDeployModal() {
    deployModal.open({ onClose: (doRefresh: boolean) => { if (doRefresh) refresh() } })
}

function openModel(model: ModelTableItem) {
    navigateTo(`/models/${model.id}`)
}

async function deleteModel(model: ModelTableItem) {
    busyId.value = model.id
    actionError.value = undefined
    try {
        await remove(model.id)
    } catch (e) {
        actionError.value = getErrorMessage(e, 'Impossible de supprimer ce modèle.')
    } finally {
        busyId.value = null
    }
}
</script>

<template>
    <div class="space-y-4">
        <div class="flex items-center justify-between">
            <div>
                <h1 class="font-display text-lg font-medium">Modèles déployés</h1>
                <p class="font-mono text-[11px] text-neutral-600">Configure et teste tes modèles, puis utilise-les dans tes agents.</p>
            </div>
            <UButton
                class="rounded-xs"
                color="secondary"
                icon="i-lucide-plus"
                label="Déployer un modèle"
                @click="openDeployModal"
            />
        </div>

        <UAlert v-if="error || actionError" color="error" variant="soft" :title="error || actionError" />

        <UiDataTable
            :data="cards"
            :columns="columns"
            :loading="pending"
            @select="openModel"
        >
            <template #name-cell="{ row }">
                <div class="flex items-center justify-between gap-3">
                    <NuxtLink :to="`/models/${row.original.id}`" class="font-medium hover:underline" @click.stop>
                        {{ row.original.name }}
                    </NuxtLink>
                    <div class="flex items-center gap-1">
                        <UButton
                            size="xs"
                            variant="ghost"
                            icon="i-lucide-pencil"
                            aria-label="Modifier"
                            @click.stop="openModel(row.original)"
                        />
                        <UButton
                            size="xs"
                            variant="ghost"
                            color="error"
                            icon="i-lucide-trash-2"
                            aria-label="Supprimer"
                            :loading="busyId === row.original.id"
                            @click.stop="deleteModel(row.original)"
                        />
                    </div>
                </div>
            </template>
            <template #empty>
                <div class="space-y-2">
                    <p>Aucun modèle déployé.</p>
                    <NuxtLink to="/settings" class="underline">Ajoute d’abord une clé fournisseur dans les réglages.</NuxtLink>
                </div>
            </template>
        </UiDataTable>
    </div>
</template>
