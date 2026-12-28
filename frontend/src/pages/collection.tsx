import { observationLabel } from '@/lib/records'
import { lazy, Suspense, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Search, type LucideIcon } from 'lucide-react'
import { api } from '@/services/api'
import { PageHeading } from '@/components/page-heading'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { EmptyState } from '@/components/empty-state'
import { ErrorState, LoadingState } from '@/components/query-state'
import { RecordDialog } from '@/components/record-dialog'

const ContributionChart = lazy(() => import('@/features/reputation/contribution-chart').then(module => ({ default: module.ContributionChart })))

interface CollectionConfig {
  resource: 'agents' | 'investigations' | 'evidence' | 'trust' | 'simulations';
  title: string; eyebrow: string; description: string; emptyTitle: string; emptyDescription: string;
  columns: readonly string[];
}

export function CollectionPage({ config, icon, embedded = false }: { config: CollectionConfig; icon: LucideIcon; embedded?: boolean }) {
  const [search, setSearch] = useState('')
  const [params, setParams] = useSearchParams()
  const query = useQuery({ queryKey: ['collection', config.resource], queryFn: () => api.collection(config.resource), refetchInterval: 15000 })
  const selected = query.isError ? null : query.data?.items.find(record => record.id === params.get('record')) || null
  function select(id: string | null) { const next = new URLSearchParams(params); if (id) next.set('record', id); else next.delete('record'); setParams(next, { replace: true }) }
  const rows = query.data?.items.filter(row => Object.values(row).some(value => value?.toLowerCase().includes(search.toLowerCase()))) || []
  const counts = config.resource === 'trust' ? Object.entries((query.data?.items || []).reduce<Record<string, number>>((result, row) => { const key = row.criterion || 'Unspecified'; result[key] = (result[key] || 0) + 1; return result }, {})).map(([criterion, count]) => ({ criterion, count })) : []
  return <>
    {!embedded && <PageHeading eyebrow={config.eyebrow} title={config.title} description={config.description} actions={<Badge className="foundation-badge">Read-only API</Badge>} />}
    <Card><CardHeader><div className="collection-label"><CardTitle>Workspace records</CardTitle><Badge>{query.data?.total ?? '—'}</Badge></div><label className="search-input"><Search size={16} /><input type="search" aria-label={`Search ${config.title.toLowerCase()}`} placeholder="Search records…" value={search} onChange={event => setSearch(event.target.value)} /></label></CardHeader>
      {query.isPending ? <LoadingState /> : query.isError ? <ErrorState error={query.error} retry={() => void query.refetch()} /> : !query.data.items.length ? <EmptyState icon={icon} title={config.emptyTitle} description={config.emptyDescription} /> : !rows.length ? <EmptyState icon={Search} title="No matching records" description="Try a different search term." /> : <div className="table-wrap" role="region" aria-label={`${config.title} records`} tabIndex={0}><table><thead><tr><th>Record ID</th>{config.columns.map(column => <th key={column}>{column.replaceAll('_', ' ')}</th>)}</tr></thead><tbody>{rows.map(row => <tr key={row.id}><td><button className="record-id mono" onClick={() => select(row.id)}>{row.id?.slice(0, 8)}</button></td>{config.columns.map(column => <td key={column}>{(column==='summary' ? observationLabel(row[column]) : row[column]) || '—'}</td>)}</tr>)}</tbody></table></div>}
      {counts.length > 0 && <Suspense fallback={<LoadingState />}><ContributionChart counts={counts} /></Suspense>}
      <div className="collection-note">Only recorded workspace data is shown. No demonstration records have been seeded.</div>
    </Card>
    <RecordDialog record={selected} onClose={() => select(null)} />
  </>
}
