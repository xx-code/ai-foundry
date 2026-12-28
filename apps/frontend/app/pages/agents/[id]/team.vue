<script setup lang="ts">
import { getErrorMessage } from '~/utils/error'

const { agent } = useAgentContext()
const agentId = computed(() => agent.value?.id ?? '')
const { agents, error: agentsError, refresh: refreshAgents } = useAgents()
const { members, pending, error, refresh, add, remove } = useAgentTeam(agentId)

const selectedAgentId = ref('')
const busy = ref(false)
const actionError = ref<string | null>(null)

const teamIds = computed(() => new Set(members.value.map((member) => member.agentId)))
const availableAgents = computed(() => agents.value.filter(
    (item) => item.id !== agentId.value && !teamIds.value.has(item.id)
))
const availableAgentItems = computed(() => availableAgents.value.map((item) => ({
    label: item.name,
    value: item.id
})))
const directMembers = computed(() => members.value.filter(
    (member) => member.parentAgentId === agentId.value
))

async function reload() {
    if (!agentId.value) return
    await Promise.allSettled([refresh(), refreshAgents()])
}

onMounted(() => { void reload() })
watch(agentId, () => { void reload() })

async function runAction(action: () => Promise<void>, fallback: string) {
    busy.value = true
    actionError.value = null
    try {
        await action()
        await reload()
    } catch (e) {
        actionError.value = getErrorMessage(e, fallback)
    } finally {
        busy.value = false
    }
}

async function addAgent() {
    const id = selectedAgentId.value
    if (!id) return
    await runAction(
        () => add(id),
        'Impossible d’ajouter ce sous-agent.'
    )
    if (!actionError.value) selectedAgentId.value = ''
}

function removeAgent(subAgentId: string) {
    return runAction(
        () => remove(subAgentId),
        'Impossible de retirer ce sous-agent.'
    )
}
</script>

<template>
    <div class="space-y-6 p-6">
        <div>
            <h2 class="font-display text-base font-medium">Équipe de l’agent</h2>
            <p class="font-mono text-[11px] text-neutral-600">
                Visualise la hiérarchie et rattache ou retire les sous-agents directs.
            </p>
        </div>

        <UAlert v-if="error || agentsError || actionError" color="error" variant="soft" :title="error || agentsError || actionError || undefined" />

        <section class="grid gap-6 xl:grid-cols-[minmax(0,2fr)_minmax(280px,1fr)]">
            <div class="space-y-2">
                <div class="flex items-center justify-between">
                    <h3 class="font-display text-xs font-medium uppercase tracking-wide">Hiérarchie</h3>
                    <span class="font-mono text-[10px] text-neutral-500">{{ members.length }} sous-agent(s)</span>
                </div>
                <USkeleton v-if="pending && !members.length" class="h-[480px]" />
                <UiAgentTeamFlow
                    v-else-if="agent"
                    :agent-id="agent.id"
                    :agent-name="agent.name"
                    :members="members"
                />
            </div>

            <aside class="space-y-5">
                <section class="space-y-3 border border-neutral-900 bg-white p-4">
                    <h3 class="font-display text-xs font-medium">Ajouter un sous-agent</h3>
                    <USelect
                        v-model="selectedAgentId"
                        :items="availableAgentItems"
                        value-key="value"
                        label-key="label"
                        :disabled="busy || !availableAgentItems.length"
                        placeholder="Choisir un agent"
                        class="w-full"
                    />
                    <UButton
                        class="w-full rounded-xs"
                        color="secondary"
                        icon="i-lucide-user-plus"
                        label="Ajouter à l’équipe"
                        :loading="busy"
                        :disabled="!selectedAgentId"
                        @click="addAgent"
                    />
                    <p v-if="!availableAgentItems.length" class="font-mono text-[10px] text-neutral-500">
                        Aucun agent disponible à ajouter.
                    </p>
                </section>

                <section class="space-y-3">
                    <h3 class="font-display text-xs font-medium uppercase tracking-wide">
                        Sous-agents directs ({{ directMembers.length }})
                    </h3>
                    <ul v-if="directMembers.length" class="divide-y divide-neutral-200 border border-neutral-900 bg-white">
                        <li
                            v-for="member in directMembers"
                            :key="member.agentId"
                            class="flex items-center justify-between gap-3 px-3 py-2"
                        >
                            <NuxtLink :to="`/agents/${member.agentId}`" class="truncate font-mono text-xs hover:underline">
                                {{ member.name }}
                            </NuxtLink>
                            <UButton
                                size="xs"
                                color="error"
                                variant="ghost"
                                icon="i-lucide-user-minus"
                                :aria-label="`Retirer ${member.name}`"
                                :loading="busy"
                                @click="removeAgent(member.agentId)"
                            />
                        </li>
                    </ul>
                    <p v-else class="border border-dashed border-neutral-300 p-4 font-mono text-xs text-neutral-500">
                        Aucun sous-agent direct.
                    </p>
                </section>
            </aside>
        </section>
    </div>
</template>
