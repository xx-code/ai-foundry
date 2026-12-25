<script setup lang="ts">
import type { Playbook } from '~/types/ui/playbook'
import type { PlaybookDraft } from '~/types/ui/playbook'
import { getErrorMessage } from '~/utils/error'

const props = defineProps<{
    playbook: Playbook
}>()

const emit = defineEmits<{
    (e: 'close', doRefresh: boolean): void
}>()

const { update } = usePlaybooks()

const form = ref<PlaybookDraft>({
    name: props.playbook.name,
    description: props.playbook.description,
    instructionMd: props.playbook.instructionMd
})

const loading = ref(false)
const error = ref<string | null>(null)

const isDirty = computed(() =>
    form.value.name !== props.playbook.name ||
    form.value.description !== props.playbook.description ||
    form.value.instructionMd !== props.playbook.instructionMd
)

async function onSubmit() {
    if (!form.value.name.trim()) return
    loading.value = true
    error.value = null
    try {
        await update(props.playbook.id, {
            ...form.value,
            name: form.value.name.trim(),
            instructionMd: form.value.instructionMd || ''
        })
        emit("close", true)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible de mettre à jour le playbook.')
    } finally {
        loading.value = false
    }
}

function onCancel() {
    emit("close", false)
}
</script>

<template>
    <UModal title="Modifier le playbook" :ui="{ content: 'max-w-3xl' }">
        <template #body>
            <UForm :state="form" class="space-y-4" @submit="onSubmit">
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <UFormField label="Nom" name="name" required>
                        <UInput v-model="form.name" class="w-full" />
                    </UFormField>
                    <UFormField label="Description" name="description">
                        <UInput v-model="form.description" class="w-full" />
                    </UFormField>
                </div>

                <UFormField label="Instructions (Markdown)" name="instructionMd">
                    <UiMarkdownEditor v-model="form.instructionMd" />
                </UFormField>

                <UAlert v-if="error" color="error" variant="soft" :title="error" />

                <div class="flex items-center justify-end gap-2">
                    <UButton label="Annuler" color="neutral" variant="ghost" @click="onCancel" />
                    <UButton
                        label="Enregistrer"
                        type="submit"
                        color="secondary"
                        :loading="loading"
                        :disabled="!isDirty || !form.name.trim()"
                    />
                </div>
            </UForm>
        </template>
    </UModal>
</template>
