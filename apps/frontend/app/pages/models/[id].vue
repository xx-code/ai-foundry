<script setup lang="ts">
import { ModelToolType } from '~/shared/constants/model'
import { API_ROUTES } from '~/shared/routes'
import type { Model } from '~/types/ui/model'
import { getErrorMessage } from '~/utils/error'

const route = useRoute()
const modelId = computed(() => route.params.id as string)
const { get, update, remove } = useModels()

const model = ref<Model | null>(null)
const pending = ref(true)
const error = ref<string | null>(null)
const actionError = ref<string | null>(null)
const saving = ref(false)

async function refresh() {
    pending.value = true
    error.value = null
    try {
        model.value = await get(modelId.value)
    } catch (e) {
        model.value = null
        error.value = getErrorMessage(e, 'Impossible de charger ce modèle.')
    } finally {
        pending.value = false
    }
}

onMounted(refresh)
watch(modelId, refresh)

type ModelDraft = Pick<Model, 'name' | 'defaultInstruction' | 'params'>

async function onSave(draft: ModelDraft) {
    saving.value = true
    actionError.value = null
    try {
        await update(modelId.value, draft)
        await refresh()
    } catch (e) {
        actionError.value = getErrorMessage(e, 'Impossible de mettre à jour le modèle.')
    } finally {
        saving.value = false
    }
}

async function onDelete() {
    const isOk = confirm()
    if (isOk) {
        actionError.value = null
        try {
            await remove(modelId.value)
            await navigateTo('/')
        } catch (e) {
            actionError.value = getErrorMessage(e, 'Impossible de supprimer ce modèle.')
        }
    } 
}

async function addTool(toolType: ModelToolType) {
    actionError.value = null
    try {
        await ApiLinkBuilder.route(API_ROUTES.MODEL.ADD_MODEL_TOOL)
            .params({ id: modelId.value })
            .body({ tool_id: toolType, tool_type: toolType })
            .execute()
        await refresh()
    } catch (e) {
        actionError.value = getErrorMessage(e, 'Impossible d’ajouter cet outil.')
    }
}

async function removeTool(toolId: string) {
    actionError.value = null
    try {
        await ApiLinkBuilder.route(API_ROUTES.MODEL.REMOVE_MODEL_TOOL)
            .params({ id: modelId.value, model_tool_id: toolId })
            .execute()
        await refresh()
    } catch (e) {
        actionError.value = getErrorMessage(e, 'Impossible de retirer cet outil.')
    }
}

function toggleTool(checked: boolean, type: ModelToolType) {
    if (!model.value) return
    const existing = model.value.tools.find((t) => t.toolType === type)
    if (checked && !existing) addTool(type)
    else if (!checked && existing) removeTool(existing.id)
}
</script>

<template>
    <div v-if="error" class="space-y-3">
        <UAlert color="error" variant="soft" :title="error" />
        <NuxtLink to="/" class="font-mono text-xs underline">← Retour aux modèles</NuxtLink>
    </div>

    <USkeleton v-else-if="pending" class="h-96" />

    <div v-else-if="model" class="flex flex-col h-full min-h-0">
        <!-- En-tête -->
        <div class="h-14 flex-none flex items-center gap-3 px-6 border-b border-neutral-900">
            <NuxtLink
                to="/"
                class="grid place-items-center size-7 border border-neutral-900 bg-white
                       transition-all duration-150 hover:bg-secondary-500 hover:-translate-x-px hover:-translate-y-px
                       hover:shadow-[2px_2px_0_#171717]"
                aria-label="Retour aux modèles"
            >
                <UIcon name="i-lucide-arrow-left" class="size-4" />
            </NuxtLink>
            <h1 class="font-display text-sm font-medium">{{ model.name }}</h1>
            <span class="font-mono text-[10px] border border-neutral-900 px-1.5 py-0.5">
                {{ model.providerModel }}
            </span>
            <UButton
                class="ml-auto rounded-xs"
                size="xs"
                color="error"
                variant="ghost"
                icon="i-lucide-trash-2"
                label="Supprimer"
                @click="onDelete"
            />
        </div>

        <!-- Édition | Chat -->
        <div class="grid flex-1 min-h-0 grid-cols-1 lg:grid-cols-[minmax(340px,2fr)_3fr]">
            <UiModelEditPart
                class="border-b lg:border-b-0 lg:border-r border-neutral-900"
                :model="model"
                :saving="saving"
                :error="actionError"
                @save="onSave"
                @remove-tool="removeTool"
                @toggle-web-search="(val: boolean) => toggleTool(val, ModelToolType.WEB_SEARCH)"
                @toggle-code-interpreter="(val: boolean) => toggleTool(val, ModelToolType.CODE_INTERPRETOR)"
            />
            <UiModelChatPart :model-id="model.id" />
        </div>
    </div>
</template>
