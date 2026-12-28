import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Building2, FilterX, Fingerprint, Search, ShieldCheck, Users } from 'lucide-react'
import { api } from '@/services/api'
import { AgentProfileDrawer } from '@/features/agents/profile-drawer'
import { PageHeading } from '@/components/page-heading'
import { Card } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { EmptyState } from '@/components/empty-state'
import { ErrorState, Skeleton } from '@/components/query-state'

export function AgentDirectoryPage() {
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [capability, setCapability] = useState('')
  const [organization, setOrganization] = useState('')
  const [availability, setAvailability] = useState('')
  const [demonstrated, setDemonstrated] = useState(false)
  const [offset, setOffset] = useState(0)
  const [params, setParams] = useSearchParams()
  useEffect(() => { const timer = setTimeout(() => { setDebouncedSearch(search); setOffset(0) }, 200); return () => clearTimeout(timer) }, [search])
  const filters = { q: debouncedSearch, capability, organization_id: organization, availability, demonstrated, offset, limit: 12 }
  const query = useQuery({ queryKey: ['registry-directory', filters], queryFn: () => api.registry.directory(filters), refetchInterval: 15000 })
  const organizations = useQuery({ queryKey: ['registry-organizations'], queryFn: api.registry.organizations })
  const capabilities = useQuery({ queryKey: ['registry-capabilities'], queryFn: api.registry.capabilities })
  const filtered = !!(search || capability || organization || availability || demonstrated)
  function select(id: string | null) { const next = new URLSearchParams(params); if (id) next.set('record', id); else next.delete('record'); setParams(next, { replace: true }) }
  function reset() { setSearch(''); setDebouncedSearch(''); setCapability(''); setOrganization(''); setAvailability(''); setDemonstrated(false); setOffset(0) }
  return <><PageHeading eyebrow="MAIN / REGISTRY" title="Agent directory" description="Independent owners. Declared expertise. Verifiable identities." actions={<div className="directory-total"><Users size={15} /><strong>{query.isSuccess ? query.data.total : '—'}</strong><span>{filtered ? 'matching agents' : 'registered agents'}</span></div>} /><div className="registry-notice"><Fingerprint size={15} /><span>Trusted local registration · Ed25519 identities</span><span>Declared capabilities remain unverified until demonstrated.</span></div>
    <div className="directory-toolbar"><label className="search-input directory-search"><Search size={15} /><input aria-label="Search agent directory" type="search" placeholder="Search agents, owners or expertise…" value={search} onChange={event => setSearch(event.target.value)} /></label><div className="directory-filters"><select aria-label="Filter by capability" value={capability} onChange={event => { setCapability(event.target.value); setOffset(0) }}><option value="">All capabilities</option>{capabilities.data?.items.map(item => <option key={item.slug} value={item.slug}>{item.name}</option>)}</select><select aria-label="Filter by organisation" value={organization} onChange={event => { setOrganization(event.target.value); setOffset(0) }}><option value="">All organisations</option>{organizations.data?.items.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select><select aria-label="Filter by availability" value={availability} onChange={event => { setAvailability(event.target.value); setOffset(0) }}><option value="">Any availability</option>{['available', 'busy', 'offline', 'paused'].map(status => <option key={status} value={status}>{status}</option>)}</select><select aria-label="Capability verification" value={demonstrated ? 'demonstrated' : 'all'} onChange={event => { setDemonstrated(event.target.value === 'demonstrated'); setOffset(0) }}><option value="all">All declarations</option><option value="demonstrated">Demonstrated only</option></select>{filtered && <Button variant="ghost" size="icon" aria-label="Clear directory filters" onClick={reset}><FilterX size={16} /></Button>}</div></div>
    {(capabilities.isError || organizations.isError) && <div className="partial-warning">Some filter sources are unavailable. <button className="text-button" onClick={() => { void capabilities.refetch(); void organizations.refetch() }}>Retry filters</button></div>}
    {query.isPending ? <div className="agent-card-grid" role="status" aria-label="Loading agent directory"><span className="sr-only">Loading workspace records</span>{Array.from({ length: 6 }, (_, index) => <Card className="agent-profile-card skeleton-card" key={index}><Skeleton className="skeleton-heading" /><Skeleton /><Skeleton /><Skeleton className="skeleton-short" /></Card>)}</div> : query.isError ? <ErrorState error={query.error} retry={() => void query.refetch()} /> : query.data.items.length === 0 ? <Card><EmptyState icon={Users} title={filtered ? 'No agents match these filters' : 'Your directory is a clean slate'} description={filtered ? 'Try a different capability, organisation or availability.' : 'Register synthetic agents through the trusted local registration authority.'}>{filtered && <Button variant="outline" onClick={reset}>Clear filters</Button>}</EmptyState></Card> : <div className="agent-card-grid">{query.data.items.map(agent => <article className="agent-profile-card" key={agent.id}><div className="agent-card-heading"><span className="agent-avatar">{agent.display_name.slice(0, 2)}</span><div><button className="agent-name" onClick={() => select(agent.id)}>{agent.display_name}</button><span className="agent-version mono">v{agent.agent_version}</span><p><Building2 size={12} />{agent.organization.name}</p></div><Badge className={`availability-badge ${agent.availability.status}`}>{agent.availability.status}</Badge></div><p className="agent-description">{agent.description}</p><div className="agent-capability-list">{agent.declared_capabilities.map(item => <Badge key={item.id} className={item.status === 'demonstrated' ? 'verified-capability' : 'declared-capability'}>{item.name}</Badge>)}</div><div className="agent-scope mono">{agent.operational_scope.join(' · ')}</div><div className="agent-card-stats"><span><ShieldCheck size={13} />{agent.verified_task_count} verified tasks</span><span>{agent.reputation_by_capability.every(item => item.score === null) ? 'UNPROVEN' : 'Recorded reputation'}</span></div><div className="agent-card-footer"><code>{agent.public_id}</code><button className="text-button" onClick={() => select(agent.id)} aria-label={`View ${agent.display_name} profile`}>View profile</button></div></article>)}</div>}
    {query.isSuccess && <div className="directory-pagination"><span>Showing {query.data.total ? offset + 1 : 0}–{Math.min(offset + query.data.items.length, query.data.total)} of {query.data.total} agents</span><div className="button-row"><Button variant="outline" size="sm" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 12))}>Previous</Button><Button variant="outline" size="sm" disabled={offset + 12 >= query.data.total} onClick={() => setOffset(offset + 12)}>Next</Button></div></div>}
    <AgentProfileDrawer identifier={params.get('record')} onClose={() => select(null)} />
  </>
}
