import type { TriggerStatus, TriggerType } from '~/shared/constants/trigger'

export type TriggerResponse = {
    id: string
    user_id: string
    name: string
    trigger_type: TriggerType
    target_type: 'task' | 'workflow'
    target_id: string
    status: TriggerStatus
    timezone: string
    cron_expr?: string | null
    interval_sec?: number | null
    due_at?: string | null
    next_run_at?: string | null
    payload?: Record<string, unknown> | null
}

export type CreateTriggerRequest = {
    name: string
    trigger_type: TriggerType
    target_type: 'task'
    target_id: string
    timezone: string
    cron_expr?: string | null
    interval_sec?: number | null
    due_at?: string | null
    payload?: Record<string, unknown> | null
}

export type UpdateTriggerRequest = {
    name?: string
    status?: TriggerStatus
    cron_expr?: string | null
    interval_sec?: number | null
    due_at?: string | null
    timezone?: string
    payload?: Record<string, unknown> | null
}