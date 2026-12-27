import type { ListResponse } from '~/types/api'
import type { CreateTaskRequest, TaskResponse, UpdateTaskRequest } from '~/types/api/task'
import type { List } from '~/types/ui'
import type { Task, TaskDraft, TaskTableItem } from '~/types/ui/task'

export function toTask(data: TaskResponse): Task {
    return {
        id: data.id,
        name: data.name,
        agentId: data.agent_id,
        input: data.input ?? {},
        outputSchema: data.output_schema,
    }
}

export function toListTasks(data: ListResponse<TaskResponse>): List<Task> {
    return { items: data.items.map(toTask), total: data.total }
}

export function toTaskTableItems(tasks: Task[], agentNames: Map<string, string>): TaskTableItem[] {
    return tasks.map((task) => ({
        id: task.id,
        name: task.name,
        agentName: agentNames.get(task.agentId) ?? 'Agent indisponible',
    }))
}

export function toTaskRequest(draft: TaskDraft): CreateTaskRequest & UpdateTaskRequest {
    return {
        name: draft.name,
        agent_id: draft.agentId,
        input: draft.input,
        output_schema: draft.outputSchema,
    }
}