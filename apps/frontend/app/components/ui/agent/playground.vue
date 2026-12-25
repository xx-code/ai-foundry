<script setup lang="ts">
const props = defineProps<{
    agentId: string
    agentName?: string
}>()

const { messages, sessionId, loading, error, send, newConversation } = useAgentPlayground(() => props.agentId)
const input = ref('')
const scroller = ref<HTMLElement | null>(null)
const showDetails = ref(false)

async function scrollToBottom() {
    await nextTick()
    scroller.value?.scrollTo({ top: scroller.value.scrollHeight, behavior: 'smooth' })
}

async function onSubmit() {
    const text = input.value.trim()
    if (!text || loading.value) return
    input.value = ''
    await send(text)
    await scrollToBottom()
}

function onKeydown(e: KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault()
        onSubmit()
    }
}

function startNew() {
    newConversation()
    input.value = ''
}
</script>

<template>
    <section class="flex flex-col min-h-[520px] h-full">
        <div class="h-10 flex-none flex items-center justify-between px-4 border-b border-neutral-900">
            <div class="flex items-center gap-2">
                <span class="font-display text-xs font-medium">Playground</span>
                <span v-if="agentName" class="font-mono text-[10px] border border-neutral-900 px-1.5 py-0.5">
                    {{ agentName }}
                </span>
            </div>
            <div class="flex items-center gap-2">
                <UButton
                    class="rounded-xs"
                    color="neutral"
                    variant="ghost"
                    size="xs"
                    icon="i-lucide-list-tree"
                    label="Détails"
                    @click="showDetails = !showDetails"
                />
                <UButton
                    class="rounded-xs"
                    color="neutral"
                    variant="ghost"
                    size="xs"
                    icon="i-lucide-message-square-plus"
                    label="Nouvelle conversation"
                    :disabled="!messages.length"
                    @click="startNew"
                />
            </div>
        </div>

        <div class="flex flex-1 min-h-0">
            <div ref="scroller" class="flex-1 min-w-0 overflow-y-auto p-5">
                <div v-if="!messages.length" class="h-full grid place-items-center">
                    <p class="font-display text-lg font-medium text-center">
                        Discute avec {{ agentName || 'ton agent' }} pour tester ses instructions, outils et playbooks.
                    </p>
                </div>

                <ul v-else class="space-y-4">
                    <li
                        v-for="m in messages"
                        :key="m.id"
                        class="flex"
                        :class="m.role === 'user' ? 'justify-end' : 'justify-start'"
                    >
                        <div
                            class="max-w-[85%] border border-neutral-900 px-3 py-2 font-mono text-xs whitespace-pre-wrap break-words"
                            :class="{
                                'bg-secondary-500 shadow-[2px_2px_0_#171717]': m.role === 'user',
                                'bg-white': m.role === 'assistant',
                                'bg-red-100 border-red-700 text-red-800': m.role === 'error'
                            }"
                        >
                            {{ m.content }}
                        </div>
                    </li>

                    <li v-if="loading" class="flex">
                        <div class="border border-neutral-900 bg-white px-3 py-2 font-mono text-xs" aria-live="polite">
                            L’agent réfléchit…
                        </div>
                    </li>
                </ul>
            </div>

            <aside v-if="showDetails" class="w-72 shrink-0 border-l border-neutral-900 p-4 overflow-y-auto bg-neutral-50 space-y-4">
                <div>
                    <div class="font-display text-xs font-medium mb-1">Session</div>
                    <div class="font-mono text-[10px] break-all text-neutral-600">{{ sessionId }}</div>
                </div>
                <template v-for="m in messages.filter((msg) => msg.usageMetadata || msg.toolUsage)" :key="`details-${m.id}`">
                    <div v-if="m.toolUsage" class="space-y-1">
                        <div class="font-display text-xs font-medium">Outils utilisés</div>
                        <pre class="font-mono text-[10px] whitespace-pre-wrap break-all border border-neutral-900 bg-white p-2">{{ JSON.stringify(m.toolUsage, null, 2) }}</pre>
                    </div>
                    <div v-if="m.usageMetadata" class="space-y-1">
                        <div class="font-display text-xs font-medium">Usage</div>
                        <pre class="font-mono text-[10px] whitespace-pre-wrap break-all border border-neutral-900 bg-white p-2">{{ JSON.stringify(m.usageMetadata, null, 2) }}</pre>
                    </div>
                </template>
                <p v-if="error" class="font-mono text-[10px] text-red-700">{{ error }}</p>
            </aside>
        </div>

        <div class="flex-none p-4 border-t border-neutral-900">
            <div class="flex items-end gap-2">
                <UTextarea
                    v-model="input"
                    class="flex-1"
                    :rows="2"
                    autoresize
                    :maxrows="6"
                    placeholder="Écris à l’agent…"
                    @keydown="onKeydown"
                />
                <UButton
                    class="rounded-xs"
                    color="secondary"
                    icon="i-lucide-send"
                    aria-label="Envoyer"
                    :loading="loading"
                    :disabled="!input.trim()"
                    @click="onSubmit"
                />
            </div>
            <p class="mt-2 font-mono text-[10px] text-neutral-500">
                Entrée pour envoyer, Maj+Entrée pour un retour à la ligne. Réponse en streaming.
            </p>
        </div>
    </section>
</template>
