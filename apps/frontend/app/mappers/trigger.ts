import type { ListResponse } from '~/types/api'
import type {
    CreateTriggerRequest,
    TriggerResponse,
    UpdateTriggerRequest,
} from '~/types/api/trigger'
import type { List } from '~/types/ui'
import type { Trigger, TriggerDraft } from '~/types/ui/trigger'

export function toTrigger(data: TriggerResponse): Trigger {
    return {
        id: data.id,
        name: data.name,
        triggerType: data.trigger_type,
        targetId: data.target_id,
        status: data.status,
        timezone: data.timezone,
        cronExpr: data.cron_expr ?? null,
        intervalSec: data.interval_sec ?? null,
        dueAt: data.due_at ?? null,
        nextRunAt: data.next_run_at ?? null,
    }
}

export function toListTriggers(data: ListResponse<TriggerResponse>): List<Trigger> {
    return { items: data.items.map(toTrigger), total: data.total }
}

export function toCreateTriggerRequest(taskId: string, draft: TriggerDraft): CreateTriggerRequest {
    return {
        name: draft.name,
        trigger_type: draft.triggerType,
        target_type: 'task',
        target_id: taskId,
        timezone: draft.timezone,
        cron_expr: draft.triggerType === 'cron' ? draft.cronExpr : null,
        interval_sec: draft.triggerType === 'interval' ? draft.intervalSec : null,
        due_at: draft.triggerType === 'once' ? new Date(draft.dueAt).toISOString() : null,
    }
}

export function toUpdateTriggerRequest(draft: TriggerDraft): UpdateTriggerRequest {
    return {
        name: draft.name,
        timezone: draft.timezone,
        cron_expr: draft.triggerType === 'cron' ? draft.cronExpr : null,
        interval_sec: draft.triggerType === 'interval' ? draft.intervalSec : null,
        due_at: draft.triggerType === 'once' ? new Date(draft.dueAt).toISOString() : null,
    }
}