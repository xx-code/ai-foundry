<script setup lang="ts">
const route = useRoute()
const agentId = computed(() => route.params.id as string)
const context = useAgent(agentId)
provideAgentContext(context)

const { agent, pending, error, refresh } = context

onMounted(refresh)
watch(agentId, refresh)

const tabs = computed(() => [
    { label: 'Configuration', to: `/agents/${agentId.value}` },
    { label: 'Playbooks', to: `/agents/${agentId.value}/playbooks` },
    { label: 'Équipe', to: `/agents/${agentId.value}/team` },
    { label: 'Playground', to: `/agents/${agentId.value}/playground` }
])
</script>

<template>
    <div class="flex flex-col h-full min-h-0">
        <div v-if="error" class="space-y-3">
            <UAlert color="error" variant="soft" :title="error" />
            <NuxtLink to="/agents" class="font-mono text-xs underline">← Retour aux agents</NuxtLink>
        </div>

        <template v-else>
            <div class="h-14 flex-none flex items-center gap-3 px-6 border-b border-neutral-900">
                <NuxtLink
                    to="/agents"
                    class="grid place-items-center size-7 border border-neutral-900 bg-white
                           transition-all duration-150 hover:bg-secondary-500 hover:-translate-x-px hover:-translate-y-px
                           hover:shadow-[2px_2px_0_#171717]"
                    aria-label="Retour aux agents"
                >
                    <UIcon name="i-lucide-arrow-left" class="size-4" />
                </NuxtLink>
                <h1 class="font-display text-sm font-medium">{{ agent?.name ?? 'Agent' }}</h1>
                <span v-if="agent?.modelName" class="font-mono text-[10px] border border-neutral-900 px-1.5 py-0.5">
                    {{ agent.modelName }}
                </span>
            </div>

            <div class="flex-none flex items-center gap-1 px-6 border-b border-neutral-900 bg-neutral-50">
                <NuxtLink
                    v-for="tab in tabs"
                    :key="tab.to"
                    :to="tab.to"
                    class="px-4 py-2.5 font-mono text-xs border-b-2 -mb-px transition-colors"
                    :class="route.path === tab.to
                        ? 'border-primary-500 bg-white text-neutral-900 font-medium'
                        : 'border-transparent text-neutral-600 hover:text-neutral-900 hover:bg-secondary-500/20'"
                >
                    {{ tab.label }}
                </NuxtLink>
            </div>

            <div class="flex-1 min-h-0 overflow-y-auto">
                <USkeleton v-if="pending && !agent" class="m-6 h-64" />
                <NuxtPage v-else />
            </div>
        </template>
    </div>
</template>
