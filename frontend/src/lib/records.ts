import type { Collection } from '@/types/api'

export type WorkspaceRecord = Collection['items'][number]
export const resourceLabels = { agents: 'Agent', investigations: 'Investigation', evidence: 'Evidence', trust: 'Contribution', simulations: 'Simulation' } as const
export function shortId(id: string | null | undefined) { return id ? id.slice(0, 8) : 'Not recorded' }
export function recordDate(value: string | null | undefined) {
  if (!value) return null
  const iso = value.replace(' ', 'T')
  const date = new Date(/(?:Z|[+-]\d{2}:\d{2})$/.test(iso) ? iso : `${iso}Z`)
  return Number.isNaN(date.getTime()) ? null : date
}
export function formatDate(value: string | null | undefined) {
  return recordDate(value)?.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) ?? 'Not recorded'
}
export function isUnresolved(record: WorkspaceRecord) {
  return !['resolved', 'closed', 'completed', 'cancelled', 'canceled'].includes(record.status?.toLowerCase() ?? '')
}
export function allRecordsLoaded(collection?: Collection) {
  return !!collection && collection.total === collection.items.length
}

export function observationLabel(summary: string | null) {
  if (!summary?.startsWith('{')) return summary
  try {
    const data = JSON.parse(summary)
    if (typeof data.order_id === 'string' && typeof data.tool === 'string') {
      return [data.order_id, data.tool.replace(/^get_/, '').replaceAll('_', ' '), data.status].join(' / ')
    }
  } catch { /* Free-text evidence remains readable. */ }
  return summary
}
