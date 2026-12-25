<script setup lang="ts">
import type { AgentDraft } from '~/types/ui/agent'
import { getErrorMessage } from '~/utils/error'

const emit = defineEmits<{
    (e: 'close', doRefresh: boolean, createdId?: string): void
}>()

const { models, pending: loadingModels, refresh: refreshModels } = useModels()
const { create } = useAgents()

const form = ref<AgentDraft>({
    name: '',
    modelId: '',
    instruction: ''
})

const loading = ref(false)
const error = ref<string | null>(null)

const modelItems = computed(() => models.value.map((model) => ({
    label: model.name,
    value: model.id
})))

onMounted(async () => {
    await refreshModels()
    if (models.value.length) form.value.modelId = models.value[0]!.id
})

async function onSubmit() {
    if (!form.value.name.trim() || !form.value.modelId) return
    loading.value = true
    error.value = null
    try {
        const id = await create({ ...form.value, name: form.value.name.trim() })
        emit('close', true, id)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de créer l’agent.')
    } finally {
        loading.value = false
    }
}

function onCancel() {
    emit('close', false)
}
</script>

<template>
    <UModal title="Créer un agent" :ui="{ content: 'max-w-lg' }">
        <template #body>
            <UForm :state="form" class="space-y-4" @submit="onSubmit">
                <UFormField label="Nom" name="name" required>
                    <UInput v-model="form.name" class="w-full" placeholder="Mon agent" />
                </UFormField>

                <UFormField label="Modèle" name="modelId" required>
                    <USelect
                        v-model="form.modelId"
                        :items="modelItems"
                        value-key="value"
                        label-key="label"
                        :loading="loadingModels"
                        class="w-full"
                        placeholder="Choisir un modèle"
                    />
                </UFormField>

                <UFormField label="Instruction système" name="instruction">
                    <UTextarea
                        v-model="form.instruction"
                        :rows="6"
                        autoresize
                        class="w-full"
                        placeholder="Décris le rôle et les consignes de l’agent…"
                    />
                </UFormField>

                <UAlert v-if="error" color="error" variant="soft" :title="error" />
                <UAlert
                    v-else-if="!models.length && !loadingModels"
                    color="warning"
                    variant="soft"
                    title="Aucun modèle disponible : déploie d’abord un modèle depuis l’accueil."
                />

                <div class="flex items-center justify-end gap-2">
                    <UButton label="Annuler" color="neutral" variant="ghost" @click="onCancel" />
                    <UButton
                        label="Créer"
                        type="submit"
                        color="secondary"
                        :loading="loading"
                        :disabled="!form.name.trim() || !form.modelId"
                    />
                </div>
            </UForm>
        </template>
    </UModal>
</template>
