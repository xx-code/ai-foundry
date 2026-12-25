<script setup lang="ts">
const { agent } = useAgentContext()
</script>

<template>
    <div class="p-6 h-full min-h-0">
        <UiAgentPlayground
            v-if="agent"
            :agent-id="agent.id"
            :agent-name="agent.name"
        />
    </div>
</template>
