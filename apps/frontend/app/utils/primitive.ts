export function toBoolean(value: unknown, fallback = false): boolean {
    if (value === undefined || value === null) return fallback
    if (typeof value === 'boolean') return value
    if (typeof value === 'number') return value !== 0
    return ['true', '1', 'yes', 'on'].includes(String(value).toLowerCase())
}