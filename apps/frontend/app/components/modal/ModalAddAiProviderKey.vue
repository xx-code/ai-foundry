<script setup lang="ts">
import { API_ROUTES } from '~/shared/routes'
import { AiProviderType } from '~/shared/constants/aiProviderKey'
import { toAddAiProviderKeyRequest } from '~/mappers/aiProviderKey'
import type { AiProviderKeyDraft } from '~/types/ui/aiProviderKey'
import { getErrorMessage } from '~/utils/error'

const emit = defineEmits<{
    (e: 'close', doRefresh: boolean, createdId?: string): void
}>()

const form = ref<AiProviderKeyDraft>({
    name: '',
    apiKey: '',
    provider: AiProviderType.OPEN_AI
})

const loading = ref(false)
const error = ref<string | null>(null)

const providers = [
    { label: 'OpenAI', value: AiProviderType.OPEN_AI },
    { label: 'Google', value: AiProviderType.GOOGLE }
]

async function onSubmit() {
    if (!form.value.name.trim() || !form.value.apiKey.trim()) return
    loading.value = true
    error.value = null
    try {
        await ApiLinkBuilder.route(API_ROUTES.AI_PROVIDER_KEYS.ADD)
            .body(toAddAiProviderKeyRequest(form.value))
            .execute()
        emit("close", true)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible d’ajouter la clé.')
    } finally {
        loading.value = false
    }
}

function onCancel() {
    emit("close", false)
}
</script>

<template>
    <UModal title="Ajouter une clé API fournisseur">
        <template #body>
            <UForm :state="form" @submit="onSubmit" class="space-y-4">
                <UFormField label="Nom" name="name" required>
                    <UInput v-model="form.name" />
                </UFormField>

                <UFormField label="Fournisseur" name="provider">
                    <USelect v-model="form.provider" :items="providers" value-key="value" label-key="label" />
                </UFormField>

                <UFormField label="Clé API" name="api_key" required>
                    <UInput v-model="form.apiKey" type="password" />
                </UFormField>

                <UAlert v-if="error" color="error" variant="soft" :title="error" />

                <div class="flex items-center justify-end gap-2">
                    <UButton label="Annuler" color="neutral" variant="ghost" @click="onCancel" />
                    <UButton
                        label="Enregistrer"
                        type="submit"
                        color="primary"
                        :loading="loading"
                        :disabled="!form.name.trim() || !form.apiKey.trim()"
                    />
                </div>
            </UForm>
        </template>
    </UModal>
</template>
