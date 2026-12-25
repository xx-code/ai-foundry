<script setup lang="ts">
import { AiProviderType } from '~/shared/constants/aiProviderKey'
import { API_ROUTES } from '~/shared/routes'
import type { UpdateAiProviderKeyRequest } from '~/types/api/aiProviderKey'
import type { AiProviderKey } from '~/types/ui/aiProviderKey'
import { toUpdateAiProviderKeyRequest } from '~/mappers/aiProviderKey'
import { getErrorMessage } from '~/utils/error'

const props = defineProps<{
    aiKey?: AiProviderKey
}>()

const emit = defineEmits<{
    (e: 'close', doRefresh: boolean): void
}>()

const form = ref({
    name: props.aiKey?.name ?? '',
    provider: props.aiKey?.provider ?? AiProviderType.OPEN_AI,
    api_key: ''
})

const providers = [
    { label: 'OpenAI', value: AiProviderType.OPEN_AI },
    { label: 'Google', value: AiProviderType.GOOGLE }
]

const loading = ref(false)
const error = ref<string | null>(null)

async function onSubmit() {
    if (!props.aiKey?.id) return
    loading.value = true
    error.value = null
    try {
        const body: UpdateAiProviderKeyRequest = toUpdateAiProviderKeyRequest({
            name: form.value.name,
            provider: form.value.provider,
            apiKey: form.value.api_key
        })
        await ApiLinkBuilder.route(API_ROUTES.AI_PROVIDER_KEYS.UPDATE)
            .params({ id: props.aiKey.id })
            .body(body)
            .execute()
        emit("close", true)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de mettre à jour la clé.')
    } finally {
        loading.value = false
    }
}

function onCancel() {
    emit("close", false)
}
</script>

<template>
    <UModal title="Modifier la clé API fournisseur">
        <template #body>
            <UForm :state="form" @submit="onSubmit" class="space-y-4">
                <UFormField label="Nom" name="name">
                    <UInput v-model="form.name" />
                </UFormField>

                <UFormField label="Fournisseur" name="provider">
                    <USelect v-model="form.provider" :items="providers" value-key="value" label-key="label" />
                </UFormField>

                <UFormField label="Nouvelle clé API" name="api_key" :description="`Clé actuelle : ${props.aiKey?.apiKey ?? ''}`">
                    <UInput v-model="form.api_key" type="password" placeholder="Laisser vide pour conserver la clé actuelle" />
                </UFormField>

                <UAlert v-if="error" color="error" variant="soft" :title="error" />

                <div class="flex items-center justify-end gap-2">
                    <UButton label="Annuler" color="neutral" variant="ghost" @click="onCancel" />
                    <UButton label="Enregistrer" type="submit" color="primary" :loading="loading" />
                </div>
            </UForm>
        </template>
    </UModal>
</template>
