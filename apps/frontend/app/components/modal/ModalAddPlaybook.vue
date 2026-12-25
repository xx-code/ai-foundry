<script setup lang="ts">
import type { PlaybookDraft } from '~/types/ui/playbook'
import { getErrorMessage } from '~/utils/error'

const props = defineProps<{
    agentId?: string
}>()

const emit = defineEmits<{
    (e: 'close', doRefresh: boolean, createdId?: string): void
}>()

const { create, attach } = usePlaybooks()

const form = ref<PlaybookDraft>({
    name: '',
    description: '',
    instructionMd: ''
})
const attachToAgent = ref(true)

const loading = ref(false)
const error = ref<string | null>(null)

async function onSubmit() {
    if (!form.value.name.trim()) return
    loading.value = true
    error.value = null
    try {
        const id = await create({
            ...form.value,
            name: form.value.name.trim(),
            instructionMd: form.value.instructionMd || ''
        })
        if (props.agentId && attachToAgent.value) {
            await attach(props.agentId, id)
        }
        emit("close", true, id)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de créer le playbook.')
    } finally {
        loading.value = false
    }
}

function onCancel() {
    emit("close", false)
}
</script>

<template>
    <UModal title="Créer un playbook" :ui="{ content: 'max-w-3xl' }">
        <template #body>
            <UForm :state="form" class="space-y-4" @submit="onSubmit">
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <UFormField label="Nom" name="name" required>
                        <UInput v-model="form.name" class="w-full" placeholder="Revue de code" />
                    </UFormField>
                    <UFormField label="Description" name="description">
                        <UInput v-model="form.description" class="w-full" placeholder="À quel moment l’utiliser…" />
                    </UFormField>
                </div>

                <UFormField label="Instructions (Markdown)" name="instructionMd">
                    <UiMarkdownEditor v-model="form.instructionMd" />
                </UFormField>

                <UFormField v-if="props.agentId" name="attachToAgent">
                    <USwitch v-model="attachToAgent" label="Attacher immédiatement à cet agent" />
                </UFormField>

                <UAlert v-if="error" color="error" variant="soft" :title="error" />

                <div class="flex items-center justify-end gap-2">
                    <UButton label="Annuler" color="neutral" variant="ghost" @click="onCancel" />
                    <UButton
                        label="Créer"
                        type="submit"
                        color="secondary"
                        :loading="loading"
                        :disabled="!form.name.trim()"
                    />
                </div>
            </UForm>
        </template>
    </UModal>
</template>
