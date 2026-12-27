import { toListTasks, toTask, toTaskRequest } from '~/mappers/task'
import { API_ROUTES } from '~/shared/routes'
import type { ListResponse } from '~/types/api'
import type { TaskResponse } from '~/types/api/task'
import type { Task, TaskDraft } from '~/types/ui/task'
import { getErrorMessage } from '~/utils/error'

export function useTasks() {
    const tasks = ref<Task[]>([])
    const pending = ref(false)
    const error = ref<string | null>(null)

    async function refresh() {
        pending.value = true
        error.value = null
        try {
            const result = await ApiLinkBuilder
                .route<ListResponse<TaskResponse>>(API_ROUTES.TASK.LIST)
                .mapper(toListTasks)
                .execute()
            tasks.value = result.items
        } catch (e) {
            error.value = getErrorMessage(e, 'Impossible de charger les tâches.')
        } finally {
            pending.value = false
        }
    }

    async function get(id: string): Promise<Task> {
        return ApiLinkBuilder
            .route<TaskResponse>(API_ROUTES.TASK.GET)
            .params({ id })
            .mapper(toTask)
            .execute()
    }

    async function create(draft: TaskDraft): Promise<string> {
        const result = await ApiLinkBuilder
            .route<{ id: string }>(API_ROUTES.TASK.CREATE)
            .body(toTaskRequest(draft))
            .execute()
        return result.id
    }

    async function update(id: string, draft: TaskDraft) {
        await ApiLinkBuilder
            .route(API_ROUTES.TASK.UPDATE)
            .params({ id })
            .body(toTaskRequest(draft))
            .execute()
    }

    return { tasks, pending, error, refresh, get, create, update }
}
