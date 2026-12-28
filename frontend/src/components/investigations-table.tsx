import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Filter, FolderSearch, Search } from 'lucide-react'
import { useCollection } from '@/hooks/use-workspace'
import { formatDate, isUnresolved, shortId } from '@/lib/records'
import { useUiStore } from '@/stores/ui'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { EmptyState } from '@/components/empty-state'
import { ErrorState, LoadingState } from '@/components/query-state'
import { RecordDialog } from '@/components/record-dialog'

export function InvestigationsTable({ full = false }: { full?: boolean }) {
  const query = useCollection('investigations')
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')
  const [filtersOpen, setFiltersOpen] = useState(false)
  const [params, setParams] = useSearchParams()
  const setDraftOpen = useUiStore(state => state.setDraftOpen)
  const records = query.isError ? [] : query.data?.items || []
  const filtered = records.filter(record => (filter === 'all' || (filter === 'unresolved' ? isUnresolved(record) : !isUnresolved(record))) && `${record.id} ${record.objective} ${record.status}`.toLowerCase().includes(search.toLowerCase()))
  const rows = filtered.slice(0, full ? 100 : 5)
  const selected = records.find(record => record.id === params.get('record')) || null
  function select(id: string | null) {
    const next = new URLSearchParams(params)
    if (id) next.set('record', id); else next.delete('record')
    setParams(next, { replace: true })
  }
  return <><Card className="investigations-panel"><CardHeader><div className="panel-heading"><FolderSearch size={16} /><CardTitle>{full ? 'Investigation records' : 'Recent investigations'}</CardTitle><Badge>{query.isSuccess ? query.data.total : '—'}</Badge></div><div className="button-row">{full ? <Button variant="ghost" size="sm" onClick={() => setFiltersOpen(!filtersOpen)} aria-expanded={filtersOpen}><Filter size={14} />Filters</Button> : <Link to="/investigations" className="panel-link">View all</Link>}</div></CardHeader>{full && <div className="table-toolbar"><div className="segmented-control" aria-label="Investigation status filter">{[['all', 'All cases'], ['unresolved', 'Unresolved'], ['closed', 'Closed']].map(([value, label]) => <button key={value} aria-pressed={filter === value} className={filter === value ? 'selected' : ''} onClick={() => setFilter(value)}>{label}</button>)}</div><label className="search-input"><Search size={14} /><input type="search" aria-label="Search investigations" placeholder="Search cases…" value={search} onChange={event => setSearch(event.target.value)} /></label></div>}{full && filtersOpen && <div className="filter-explanation">Unresolved excludes statuses resolved, closed, completed and cancelled. Filters apply to the latest 100 API records.</div>}
    <div className="table-wrap" role="region" aria-label="Investigations table" tabIndex={0}><table className="investigations-table"><thead><tr><th>Case ID</th><th>Complaint</th><th>Participating agents</th><th>Status</th><th>Evidence</th><th>Last activity</th></tr></thead>{!query.isPending && !query.isError && rows.length > 0 && <tbody>{rows.map(record => <tr key={record.id}><td><button className="record-id mono" onClick={() => select(record.id)}>{shortId(record.id)}</button></td><td className="complaint-cell">{record.objective || 'Not recorded'}</td><td>{record.participants || 'Not recorded'}</td><td><Badge>{record.status || 'Not recorded'}</Badge>{record.order_id && record.status === 'completed' && <Link className="sandbox-table-link" to={`/investigations/${record.id}/sandbox`}>Explore evidence</Link>}</td><td className="mono">{record.evidence_count ?? '—'}</td><td>{formatDate(record.last_activity || record.created_at)}</td></tr>)}</tbody>}</table></div>
    {query.isPending ? <LoadingState /> : query.isError ? <ErrorState error={query.error} retry={() => void query.refetch()} /> : !rows.length ? <EmptyState icon={FolderSearch} title={records.length ? 'No matching investigations' : 'No investigations recorded'} description={records.length ? 'Try another search or status filter.' : 'Start a synthetic order investigation to see its record here.'}>{!records.length && <button className="text-button" onClick={() => setDraftOpen(true)}>Prepare a local draft</button>}</EmptyState> : null}
    {query.isSuccess && <div className="panel-footer"><span>{filtered.length ? `Showing ${rows.length} of ${query.data.total} records` : 'No recorded cases'}</span><span className="table-source">Read-only API</span></div>}
  </Card><RecordDialog record={selected} onClose={() => select(null)} title="Investigation record" /></>
}
