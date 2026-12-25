<script setup lang="ts">
import { ModelReasoningType } from '~/shared/constants/model'
import type { DeployModelDraft } from '~/types/ui/model'
import { getErrorMessage } from '~/utils/error'

const emit = defineEmits<{
    (e: 'close', doRefresh: boolean): void
}>()

const { keys, listProviderModels, refresh: refreshKeys } = useAiProviderKeys()
const { deploy } = useModels()

const form = ref<DeployModelDraft>({
    name: '',
    providerKeyId: '',
    providerModelId: '',
    defaultInstruction: '',
    params: {
        temperature: 0.7,
        maxTokens: 1000,
        timeout: 30,
        reasoning: ModelReasoningType.NONE
    }
})

const providerModels = ref<{ id: string, label: string }[]>([])
const loading = ref(false)
const loadingModels = ref(false)
const error = ref<string | null>(null)

const keyItems = computed(() => keys.value.map((key) => ({
    label: `${key.name} (${key.provider})`,
    value: key.id
})))

const modelItems = computed(() => providerModels.value.map((item) => ({
    label: item.label,
    value: item.id
})))

const reasoningItems = Object.values(ModelReasoningType).map((value) => ({ label: value, value }))

onMounted(async () => {
    await refreshKeys()
    if (keys.value.length) {
        form.value.providerKeyId = keys.value[0]!.id
        await loadProviderModels()
    }
})

watch(() => form.value.providerKeyId, async () => {
    form.value.providerModelId = ''
    providerModels.value = []
    await loadProviderModels()
})

async function loadProviderModels() {
    if (!form.value.providerKeyId) return
    loadingModels.value = true
    error.value = null
    try {
        providerModels.value = await listProviderModels(form.value.providerKeyId)
        if (providerModels.value.length) {
            form.value.providerModelId = providerModels.value[0]!.id
        }
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de lister les modèles du fournisseur.')
    } finally {
        loadingModels.value = false
    }
}

async function onSubmit() {
    if (!form.value.name.trim() || !form.value.providerKeyId || !form.value.providerModelId) return
    loading.value = true
    error.value = null
    try {
        await deploy({ ...form.value, name: form.value.name.trim() })
        emit("close", true)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de déployer le modèle.')
    } finally {
        loading.value = false
    }
}

function onCancel() {
    emit("close", false)
}
</script>

<template>
    <UModal title="Déployer un modèle" :ui="{ content: 'max-w-xl' }">
        <template #body>
            <UForm :state="form" class="space-y-4" @submit="onSubmit">
                <UFormField label="Nom" name="name" required>
                    <UInput v-model="form.name" class="w-full" placeholder="Mon assistant" />
                </UFormField>

                <UFormField label="Clé fournisseur" name="providerKeyId" required>
                    <USelect
                        v-model="form.providerKeyId"
                        :items="keyItems"
                        value-key="value"
                        label-key="label"
                        class="w-full"
                        placeholder="Sélectionner une clé"
                    />
                </UFormField>

                <UFormField label="Modèle du fournisseur" name="providerModelId" required>
                    <USelect
                        v-model="form.providerModelId"
                        :items="modelItems"
                        value-key="value"
                        label-key="label"
                        :loading="loadingModels"
                        class="w-full"
                        placeholder="Sélectionner un modèle"
                    />
                </UFormField>

                <UFormField label="Instructions par défaut" name="defaultInstruction">
                    <UTextarea
                        v-model="form.defaultInstruction"
                        :rows="4"
                        autoresize
                        class="w-full"
                        placeholder="Décris le comportement attendu…"
                    />
                </UFormField>

                <div class="grid grid-cols-2 gap-3 border border-neutral-900 p-3">
                    <UFormField label="Température (0.1 – 0.9)" name="temperature">
                        <USlider v-model="form.params.temperature" :min="0.1" :max="0.9" :step="0.1" />
                    </UFormField>
                    <UFormField label="Raisonnement" name="reasoning">
                        <USelect v-model="form.params.reasoning" :items="reasoningItems" value-key="value" label-key="label" class="w-full" />
                    </UFormField>
                    <UFormField label="Tokens max" name="maxTokens">
                        <UInput v-model.number="form.params.maxTokens" type="number" :min="1" class="w-full" />
                    </UFormField>
                    <UFormField label="Timeout (s)" name="timeout">
                        <UInput v-model.number="form.params.timeout" type="number" :min="1" class="w-full" />
                    </UFormField>
                </div>

                <UAlert
                    v-if="error"
                    color="error"
                    variant="soft"
                    :title="error"
                />

                <div class="flex items-center justify-end gap-2">
                    <UButton label="Annuler" color="neutral" variant="ghost" @click="onCancel" />
                    <UButton
                        label="Déployer"
                        type="submit"
                        color="secondary"
                        :loading="loading"
                        :disabled="!form.name.trim() || !form.providerKeyId || !form.providerModelId"
                    />
                </div>
            </UForm>
        </template>
    </UModal>
</template>
