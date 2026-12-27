import type { TriggerStatus, TriggerType } from '~/shared/constants/trigger'

export interface Trigger {
    id: string
    name: string
    triggerType: TriggerType
    targetId: string
    status: TriggerStatus
    timezone: string
    cronExpr: string | null
    intervalSec: number | null
    dueAt: string | null
    nextRunAt: string | null
}

export interface TriggerDraft {
    name: string
    triggerType: TriggerType
    timezone: string
    cronExpr: string
    intervalSec: number
    dueAt: string
}