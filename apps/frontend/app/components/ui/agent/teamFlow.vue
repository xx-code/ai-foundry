<script setup lang="ts">
import { Background, Controls, VueFlow } from '@xyflow/vue'
import type { Edge, Node } from '@xyflow/vue'
import { shallowRef, watch } from 'vue'
import type { AgentTeamMember } from '~/types/ui/agent'

const props = defineProps<{
    agentId: string
    agentName: string
    members: AgentTeamMember[]
}>()

const nodes = shallowRef<Node[]>([])
const edges = shallowRef<Edge[]>([])

watch(
    () => [props.agentId, props.agentName, props.members] as const,
    () => {
        const children = new Map<string, AgentTeamMember[]>()
        for (const member of props.members) {
            const siblings = children.get(member.parentAgentId) ?? []
            siblings.push(member)
            children.set(member.parentAgentId, siblings)
        }

        const names = new Map([[props.agentId, `${props.agentName} (this agent)`]])
        const depths = new Map([[props.agentId, 0]])
        const visited = new Set([props.agentId])
        const pending = [props.agentId]
        const flowEdges: Edge[] = []

        while (pending.length) {
            const parentId = pending.shift()!
            for (const member of children.get(parentId) ?? []) {
                flowEdges.push({
                    id: `${parentId}->${member.agentId}`,
                    source: parentId,
                    target: member.agentId,
                    type: 'smoothstep'
                })
                if (visited.has(member.agentId)) continue
                visited.add(member.agentId)
                depths.set(member.agentId, depths.get(parentId)! + 1)
                names.set(member.agentId, member.name)
                pending.push(member.agentId)
            }
        }

        const idsByDepth = new Map<number, string[]>()
        for (const id of visited) {
            const depth = depths.get(id)!
            const ids = idsByDepth.get(depth) ?? []
            ids.push(id)
            idsByDepth.set(depth, ids)
        }

        const flowNodes: Node[] = []
        for (const [depth, ids] of idsByDepth) {
            ids.forEach((id, row) => {
                flowNodes.push({
                    id,
                    position: {
                        x: depth * 260,
                        y: (row - (ids.length - 1) / 2) * 150
                    },
                    data: { label: names.get(id) ?? id }
                })
            })
        }
        nodes.value = flowNodes
        edges.value = flowEdges
    },
    { immediate: true, deep: true }
)
</script>

<template>
    <div class="h-[480px] w-full border border-neutral-900 bg-white">
        <VueFlow
            :nodes="nodes"
            :edges="edges"
            :nodes-draggable="false"
            :nodes-connectable="false"
            :elements-selectable="false"
            fit-view-on-init
        >
            <Background variant="dots" :gap="16" :size="1" />
            <Controls />
        </VueFlow>
    </div>
</template>

<style>
@import '@xyflow/vue/style.css';
</style>
