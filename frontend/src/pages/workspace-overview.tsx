import { Activity, FolderSearch, Info, Network, ShieldCheck, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useCollection, useHealth, useReadiness, useSummary } from '@/hooks/use-workspace'
import { allRecordsLoaded, isUnresolved } from '@/lib/records'
import { PageHeading } from '@/components/page-heading'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Tooltip } from '@/components/ui/tooltip'
import { ErrorState, Skeleton } from '@/components/query-state'
import { ActivityStream } from '@/components/activity-stream'
import { InvestigationsTable } from '@/components/investigations-table'
import { TrustInsights, SystemHealth } from '@/components/system-panels'
import { NetworkCanvas } from '@/features/network/network-canvas'

export function OverviewPage() {
  const summary = useSummary()
  const investigations = useCollection('investigations')
  const health = useHealth()
  const ready = useReadiness()
  const unresolved = investigations.isSuccess && allRecordsLoaded(investigations.data) ? investigations.data.items.filter(isUnresolved).length : undefined
  const metrics = [
    { label: 'Registered agents', value: summary.isSuccess ? summary.data.agents : undefined, icon: Users, note: 'Agent registry', loading: summary.isPending, tip: 'Count of agent records from the overview API. Identity verification remains separate.' },
    { label: 'Active collaborations', value: summary.data?.active_collaborations, icon: Network, note: summary.data?.active_collaborations == null ? 'Telemetry unavailable' : 'Accepted active tasks', loading: summary.isPending, tip: summary.data?.active_collaborations != null ? 'Accepted tasks currently active between distinct registered agents.' : 'The current API does not expose collaboration telemetry. No value is inferred from investigations.' },
    { label: 'Verified contributions', value: summary.data?.verified_contributions, icon: ShieldCheck, note: 'Credited successes', loading: summary.isPending, tip: 'Successful assessments credited by the professional evidence ledger.' },
    { label: 'Unresolved investigations', value: unresolved, icon: FolderSearch, note: investigations.isSuccess && !allRecordsLoaded(investigations.data) ? 'Partial data · unavailable' : 'From recorded case statuses', loading: investigations.isPending, tip: 'Count excludes resolved, closed, completed and cancelled cases. Unavailable if the API returns only part of the dataset.' },
  ]
  const connected = health.isSuccess && ready.isSuccess && ready.data.database === 'connected'
  return <>
    <PageHeading eyebrow="WORKSPACE OVERVIEW" title="Local workspace" description="Monitor your agents, their collaborations, and the evidence behind every decision." actions={<div className="overview-status"><Badge className={connected ? 'status-badge ready' : 'status-badge'}><span className={`status-dot ${connected ? 'online' : ''}`} />{connected ? 'Services connected' : health.isError || ready.isError ? 'Service unavailable' : 'Checking services'}</Badge><span className="secondary-metadata">Refreshes every 15 seconds</span></div>} />
    {summary.isError && <ErrorState error={summary.error} retry={() => void summary.refetch()} />}
    <div className="metrics-grid">{metrics.map(({ label, value, icon: Icon, note, loading, tip }) => <section key={label} className="metric"><div className="metric-heading"><Icon size={16} /><span>{label}</span><Tooltip label={tip}><button className="info-trigger" aria-label={`About ${label.toLowerCase()}`}><Info size={13} /></button></Tooltip></div><div className="metric-reading">{loading ? <Skeleton className="skeleton-value" /> : <strong className="mono">{value ?? '—'}</strong>}<span>{note}</span></div></section>)}</div>
    <div className="overview-network-row"><Card className="network-preview"><CardHeader><div className="panel-heading"><Network size={16} /><CardTitle>Agent network</CardTitle><Badge>LIVE VIEW</Badge></div><Link to="/network" className="panel-link">Open network</Link></CardHeader><NetworkCanvas compact /><div className="panel-footer"><span><span className="legend-square" />Agent identities</span><span><span className="legend-line" />Only recorded relations</span><span className="graph-source-note">Local registry</span></div></Card><ActivityStream /></div>
    <InvestigationsTable />
    <div className="overview-bottom-row"><TrustInsights /><SystemHealth /></div>
    <div className="workspace-footnote"><Activity size={13} /><span>Only recorded API data is shown. Missing telemetry remains unknown.</span><span className="mono">SYNTHETIC / LOCAL</span></div>
  </>
}
