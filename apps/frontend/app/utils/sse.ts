import type { ApiLinkBuilder } from "~/utils/ApiLinkBuilder"

export interface StreamHandlers<T> {
    onChunk: (chunk: T) => void
    onError?: (message: string) => void
}

/**
 * Consomme une réponse SSE (text/event-stream) à partir des options construites
 * par ApiLinkBuilder. Le navigateur envoie automatiquement le cookie de session
 * pour une requête same-origin.
 */
export async function consumeEventStream<T>(
    builder: ApiLinkBuilder<any, any>,
    handlers: StreamHandlers<T>
): Promise<void> {
    const options = builder.buildOptions()
    const response = await fetch(options.url, {
        method: options.method ?? 'POST',
        headers: {
            'content-type': 'application/json',
            'accept': 'text/event-stream'
        },
        body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
        credentials: 'same-origin'
    })

    if (!response.ok) {
        let detail = `Erreur HTTP ${response.status}`
        try {
            const payload = await response.json()
            detail = payload?.detail || payload?.message || detail
        } catch {
            // Le corps n'est pas du JSON
        }
        throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
    }

    if (!response.body) {
        throw new Error('Flux de réponse indisponible')
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    const dispatch = (block: string) => {
        const lines = block.split('\n')
        const event = lines.find((line) => line.startsWith('event:'))?.slice(6).trim()
        const data = lines
            .filter((line) => line.startsWith('data:'))
            .map((line) => line.slice(5).trimStart())
            .join('\n')

        if (!data) return
        if (event === 'error') {
            let message = 'Le flux a été interrompu.'
            try {
                const payload = JSON.parse(data)
                message = payload?.detail ?? message
            } catch {
                message = data
            }
            handlers.onError?.(message)
            throw new Error(message)
        }
        handlers.onChunk(JSON.parse(data) as T)
    }

    try {
        while (true) {
            const { done, value } = await reader.read()
            if (done) break
            buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n')
            const blocks = buffer.split('\n\n')
            buffer = blocks.pop() ?? ''
            for (const block of blocks) {
                if (block.trim()) dispatch(block)
            }
        }
        buffer += decoder.decode()
        if (buffer.trim()) dispatch(buffer)
    } finally {
        reader.releaseLock()
    }
}
