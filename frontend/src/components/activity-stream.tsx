import { observationLabel } from '@/lib/records'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQueries } from '@tanstack/react-query'
import { Activity, FileText, FlaskConical, Fingerprint, ShieldCheck, Users } from 'lucide-react'
import { api } from '@/services/api'
import { formatDate, recordDate, shortId } from '@/lib/records'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'
import { EmptyState } from '@/components/empty-state'
import { ErrorState, LoadingState } from '@/components/query-state'
import { Tooltip } from '@/components/ui/tooltip'

const sources = [
  { resource: 'agents', label: 'Agent record created', icon: Users },
  { resource: 'investigations', label: 'Investigation record created', icon: FileText },
  { resource: 'evidence', label: 'Evidence record added', icon: Fingerprint },
  { resource: 'trust', label: 'Contribution criterion recorded', icon: ShieldCheck },
  { resource: 'simulations', label: 'Simulation record created', icon: FlaskConical },
] as const

export function ActivityStream({ full = false }: { full?: boolean }) {
  const [filter, setFilter] = useState('all')
  const queries = useQueries({ queries: sources.map(source => ({ queryKey: ['collection', source.resource], queryFn: () => api.collection(source.resource), refetchInterval: 15000, retry: 1 })) })
  const loading = queries.some(query => query.isPending)
  const failed = queries.find(query => query.isError)
  const events = queries.flatMap((query, index) => (query.data?.items || []).map(record => ({ record, source: sources[index] })))
    .filter(event => filter === 'all' || event.source.resource === filter)
    .sort((left, right) => (recordDate(right.record.created_at)?.getTime() || 0) - (recordDate(left.record.created_at)?.getTime() || 0))
    .slice(0, full ? 100 : 8)
  return <Card className={`activity-panel ${full ? 'full-activity' : ''}`}><CardHeader><div className="panel-heading"><Activity size={16} /><CardTitle>{full ? 'Recorded activity' : 'Live activity'}</CardTitle></div><Tooltip label="Queries local records every 15 seconds. These are creation timestamps, not an execution event log."><span className="polling-label" tabIndex={0}><span className="polling-square" />15s</span></Tooltip></CardHeader><div className="activity-tabs"><button className={filter === 'all' ? 'selected' : ''} onClick={() => setFilter('all')}>All records</button><button className={filter === 'investigations' ? 'selected' : ''} onClick={() => setFilter('investigations')}>Investigations</button></div><div className="activity-body">
    {loading && !events.length ? <LoadingState /> : failed && !events.length ? <ErrorState error={failed.error!} retry={() => { queries.forEach(query => void query.refetch()) }} /> : events.length ? <ol className="activity-list">{events.map(({ record, source }) => <li key={`${source.resource}-${record.id}`}><span className="activity-event-icon"><source.icon size={14} /></span><div><Link to={`/${source.resource}?record=${encodeURIComponent(record.id || '')}`}>{source.label}</Link><p>{record.name || record.objective || observationLabel(record.summary) || record.criterion || record.scenario || shortId(record.id)}</p><span className="activity-meta"><code>{shortId(record.id)}</code><time>{formatDate(record.created_at)}</time></span></div></li>)}</ol> : <EmptyState icon={Activity} title="No activity recorded" description="New source records will appear here. Nothing has been simulated or seeded." />}
  </div>{failed && events.length > 0 && <div className="partial-warning">Some record sources are unavailable.</div>}<div className="panel-footer"><span>Creation records only</span>{!full && <Link to="/history">View history</Link>}</div></Card>
}
