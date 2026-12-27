<script setup lang="ts">
import { TriggerType } from '~/shared/constants/trigger'
import type { TriggerDraft, Trigger } from '~/types/ui/trigger'
import { getErrorMessage } from '~/utils/error'

const props = defineProps<{
    taskId: string
    trigger?: Trigger
}>()

const emit = defineEmits<{
    close: [doRefresh: boolean]
}>()

const { create, update } = useTrigger()
const timezone = ref(props.trigger?.timezone ?? Intl.DateTimeFormat().resolvedOptions().timeZone ?? 'UTC')

function dateTimeLocalForZone(isoDate: string | null | undefined, zone: string): string {
    if (!isoDate) return ''
    const parts = new Intl.DateTimeFormat('en-CA', {
        timeZone: zone,
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        hourCycle: 'h23',
    }).formatToParts(new Date(isoDate))
    const values = Object.fromEntries(parts.map((part) => [part.type, part.value]))
    return `${values.year}-${values.month}-${values.day}T${values.hour}:${values.minute}`
}

function isoDateForZone(localDate: string, zone: string): string {
    const [date, time] = localDate.split('T')
    if (!date || !time)
        throw new Error(`date not support ${localDate}.`)

    const [year, month, day] = date.split('-').map(Number)
    if (!year || !month || !day)
        throw new Error(`date not support ${localDate}.`)

    const [hour, minute] = time.split(':').map(Number)
    const targetAsUtc = Date.UTC(year, month - 1, day, hour, minute)
    const formatter = new Intl.DateTimeFormat('en-GB', {
        timeZone: zone,
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        hourCycle: 'h23',
    })

    let utcTimestamp = targetAsUtc
    for (let attempt = 0; attempt < 2; attempt++) {
        const parts = Object.fromEntries(
            formatter.formatToParts(new Date(utcTimestamp)).map((part) => [part.type, part.value])
        )
        const representedAsUtc = Date.UTC(
            Number(parts.year),
            Number(parts.month) - 1,
            Number(parts.day),
            Number(parts.hour),
            Number(parts.minute)
        )
        utcTimestamp += targetAsUtc - representedAsUtc
    }

    if (dateTimeLocalForZone(new Date(utcTimestamp).toISOString(), zone) !== localDate) {
        throw new Error('Cette heure locale n’existe pas dans le fuseau horaire sélectionné.')
    }
    return new Date(utcTimestamp).toISOString()
}

function toDraft(trigger?: Trigger): TriggerDraft {
    return {
        name: trigger?.name ?? '',
        triggerType: trigger?.triggerType ?? TriggerType.ONCE,
        timezone: trigger?.timezone ?? timezone.value,
        cronExpr: trigger?.cronExpr ?? '',
        intervalSec: trigger?.intervalSec ?? 3600,
        dueAt: dateTimeLocalForZone(trigger?.dueAt, trigger?.timezone ?? timezone.value),
    }
}

const draft = ref<TriggerDraft>(toDraft(props.trigger))
const saving = ref(false)
const error = ref<string | null>(null)
const typeItems = [
    { label: 'Une fois', value: TriggerType.ONCE },
    { label: 'Intervalle', value: TriggerType.INTERVAL },
    { label: 'Cron', value: TriggerType.CRON },
]

async function onSubmit() {
    if (!draft.value.name.trim()) return
    if (draft.value.triggerType === TriggerType.CRON && !draft.value.cronExpr.trim()) return
    if (draft.value.triggerType === TriggerType.INTERVAL && draft.value.intervalSec <= 0) return
    if (draft.value.triggerType === TriggerType.ONCE && !draft.value.dueAt) return

    saving.value = true
    error.value = null
    try {
        const submission = {
            ...draft.value,
            name: draft.value.name.trim(),
            dueAt: draft.value.triggerType === TriggerType.ONCE
                ? isoDateForZone(draft.value.dueAt, draft.value.timezone)
                : '',
        }
        if (props.trigger) await update(props.trigger.id, submission)
        else await create(props.taskId, submission)
        emit('close', true)
    } catch (e) {
        error.value = getErrorMessage(e, 'Impossible d’enregistrer le déclencheur.')
    } finally {
        saving.value = false
    }
}
</script>

<template>
    <UModal :title="trigger ? 'Modifier le déclencheur' : 'Ajouter un déclencheur'" :ui="{ content: 'max-w-xl' }">
        <template #body>
            <UForm :state="draft" class="space-y-4" @submit="onSubmit">
                <UFormField label="Nom" name="name" required>
                    <UInput v-model="draft.name" class="w-full" placeholder="Rappel quotidien" />
                </UFormField>

                <UFormField label="Fréquence" name="triggerType">
                    <USelect
                        v-model="draft.triggerType"
                        :items="typeItems"
                        value-key="value"
                        label-key="label"
                        class="w-full"
                        :disabled="!!trigger"
                    />
                </UFormField>

                <UFormField v-if="draft.triggerType === TriggerType.ONCE" label="Exécuter le" name="dueAt" required>
                    <UInput v-model="draft.dueAt" type="datetime-local" class="w-full" />
                </UFormField>
                <UFormField v-else-if="draft.triggerType === TriggerType.INTERVAL" label="Intervalle (secondes)" name="intervalSec" required>
                    <UInput v-model.number="draft.intervalSec" type="number" min="1" class="w-full" />
                </UFormField>
                <UFormField v-else label="Expression cron" name="cronExpr" required>
                    <UInput v-model="draft.cronExpr" class="w-full" placeholder="0 9 * * *" />
                </UFormField>

                <UFormField label="Fuseau horaire" name="timezone" required>
                    <UInput v-model="draft.timezone" class="w-full" placeholder="Europe/Paris" />
                </UFormField>

                <p class="font-mono text-[10px] text-neutral-500">
                    Les tâches et déclencheurs sont enregistrés pour cette tâche. Les expressions cron utilisent le fuseau sélectionné.
                </p>
                <UAlert v-if="error" color="error" variant="soft" :title="error" />

                <div class="flex justify-end gap-2">
                    <UButton label="Annuler" color="neutral" variant="ghost" @click="emit('close', false)" />
                    <UButton
                        :label="trigger ? 'Enregistrer' : 'Ajouter'"
                        type="submit"
                        color="secondary"
                        :loading="saving"
                        :disabled="!draft.name.trim()"
                    />
                </div>
            </UForm>
        </template>
    </UModal>
</template>
