<script setup lang="ts">
import type { Playbook } from '~/types/ui/playbook'

withDefaults(defineProps<{
    playbook: Playbook
    linkId?: string
    attached?: boolean
    busy?: boolean
}>(), {
    attached: false,
    busy: false
})

const emit = defineEmits<{
    edit: [playbook: Playbook]
    delete: [playbook: Playbook]
    attach: [playbook: Playbook]
    detach: [linkId: string]
}>()
</script>

<template>
    <article class="border border-neutral-900 bg-white flex flex-col">
        <div class="flex items-start justify-between gap-3 border-b border-neutral-900 px-4 py-3">
            <div class="min-w-0">
                <div class="flex items-center gap-2">
                    <h3 class="font-display text-sm font-medium truncate">{{ playbook.name }}</h3>
                    <span
                        v-if="attached"
                        class="font-mono text-[10px] border border-neutral-900 bg-secondary-500 px-1.5 py-0.5"
                    >
                        attaché
                    </span>
                </div>
                <p v-if="playbook.description" class="mt-1 font-mono text-[11px] text-neutral-600">
                    {{ playbook.description }}
                </p>
            </div>

            <div class="flex items-center gap-1 shrink-0">
                <UButton size="xs" variant="ghost" icon="i-lucide-pencil" aria-label="Modifier" @click="emit('edit', playbook)" />
                <UButton size="xs" variant="ghost" color="error" icon="i-lucide-trash-2" aria-label="Supprimer" :loading="busy" @click="emit('delete', playbook)" />
            </div>
        </div>

        <div v-if="playbook.instructionMd" class="p-3">
            <UiMarkdownEditor :model-value="playbook.instructionMd" :editable="false" />
        </div>
        <p v-else class="p-4 font-mono text-xs text-neutral-500">Aucune instruction Markdown.</p>

        <div class="mt-auto flex items-center justify-end gap-2 border-t border-neutral-900 px-4 py-2 bg-neutral-50">
            <UButton
                v-if="attached && linkId"
                class="rounded-xs"
                size="xs"
                color="neutral"
                variant="outline"
                icon="i-lucide-unlink"
                label="Détacher"
                :loading="busy"
                @click="emit('detach', linkId)"
            />
            <UButton
                v-else-if="!attached"
                class="rounded-xs"
                size="xs"
                color="secondary"
                icon="i-lucide-link-2"
                label="Attacher à l’agent"
                :loading="busy"
                @click="emit('attach', playbook)"
            />
        </div>
    </article>
</template>
