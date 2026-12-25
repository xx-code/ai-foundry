export function getErrorMessage(error: unknown, fallback = 'Une erreur est survenue.'): string {
    const err = error as {
        data?: { detail?: unknown, message?: unknown }
        statusMessage?: string
        message?: string
    } | null

    const detail = err?.data?.detail ?? err?.data?.message
    if (typeof detail === 'string' && detail.trim()) return detail
    if (detail && typeof detail === 'object') return JSON.stringify(detail)
    if (err?.statusMessage) return err.statusMessage
    if (err?.message && !/fetch failed/i.test(err.message)) return err.message
    return fallback
}
