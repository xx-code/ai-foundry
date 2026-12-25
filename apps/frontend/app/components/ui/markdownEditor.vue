<script setup lang="ts">
const props = withDefaults(defineProps<{
    modelValue: string
    placeholder?: string
    editable?: boolean
}>(), {
    placeholder: 'Écris les instructions en Markdown…',
    editable: true
})

const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const mode = ref<'rich' | 'markdown'>('rich')

const toolbarItems = [
    [
        { kind: 'heading', level: 1, icon: 'i-lucide-heading-1', tooltip: { text: 'Titre 1' } },
        { kind: 'heading', level: 2, icon: 'i-lucide-heading-2', tooltip: { text: 'Titre 2' } },
        { kind: 'heading', level: 3, icon: 'i-lucide-heading-3', tooltip: { text: 'Titre 3' } }
    ],
    [
        { kind: 'mark', mark: 'bold', icon: 'i-lucide-bold', tooltip: { text: 'Gras' } },
        { kind: 'mark', mark: 'italic', icon: 'i-lucide-italic', tooltip: { text: 'Italique' } },
        { kind: 'mark', mark: 'code', icon: 'i-lucide-code', tooltip: { text: 'Code' } },
        { kind: 'blockquote', icon: 'i-lucide-quote', tooltip: { text: 'Citation' } }
    ],
    [
        { kind: 'bulletList', icon: 'i-lucide-list', tooltip: { text: 'Liste' } },
        { kind: 'orderedList', icon: 'i-lucide-list-ordered', tooltip: { text: 'Liste numérotée' } },
        { kind: 'codeBlock', icon: 'i-lucide-square-code', tooltip: { text: 'Bloc de code' } },
        { kind: 'horizontalRule', icon: 'i-lucide-minus', tooltip: { text: 'Séparateur' } }
    ],
    [
        { kind: 'undo', icon: 'i-lucide-undo-2', tooltip: { text: 'Annuler' } },
        { kind: 'redo', icon: 'i-lucide-redo-2', tooltip: { text: 'Rétablir' } }
    ]
]

function onMarkdownInput(event: Event) {
    emit('update:modelValue', (event.target as HTMLTextAreaElement).value)
}
</script>

<template>
    <div class="border border-neutral-900 bg-white">
        <UEditor
            v-if="mode === 'rich'"
            v-slot="{ editor }"
            :model-value="props.modelValue"
            content-type="markdown"
            :editable="props.editable"
            :placeholder="props.placeholder"
            :ui="{ root: 'min-h-56', content: 'min-h-56 px-4 py-3 font-mono text-xs prose prose-sm max-w-none' }"
            @update:model-value="emit('update:modelValue', $event)"
        >
            <div class="flex flex-wrap items-center justify-between gap-2 border-b border-neutral-900 bg-neutral-100 px-2 py-1.5">
                <UEditorToolbar
                    v-if="props.editable"
                    :editor="editor"
                    :items="toolbarItems"
                    size="xs"
                    active-color="secondary"
                    active-variant="soft"
                />
                <span v-else class="font-mono text-[10px] uppercase tracking-wide text-neutral-600">
                    Aperçu Markdown
                </span>

                <button
                    type="button"
                    class="font-mono text-[10px] border border-neutral-900 bg-white px-2 py-1 transition-colors hover:bg-secondary-500"
                    @click="mode = 'markdown'"
                >
                    &lt;/&gt; Markdown brut
                </button>
            </div>
        </UEditor>

        <template v-else>
            <div class="flex items-center justify-between border-b border-neutral-900 bg-neutral-100 px-3 py-1.5">
                <span class="font-mono text-[10px] uppercase tracking-wide text-neutral-600">Markdown brut</span>
                <button
                    type="button"
                    class="font-mono text-[10px] border border-neutral-900 bg-white px-2 py-1 transition-colors hover:bg-secondary-500"
                    @click="mode = 'rich'"
                >
                    ✎ Éditeur visuel
                </button>
            </div>
            <textarea
                :value="props.modelValue"
                :readonly="!props.editable"
                :placeholder="props.placeholder"
                class="block min-h-56 w-full resize-y bg-white p-4 font-mono text-xs text-neutral-900 outline-none"
                @input="onMarkdownInput"
            />
        </template>
    </div>
</template>
