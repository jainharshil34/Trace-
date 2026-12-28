import { observationLabel } from '@/lib/records'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Background, Controls, MiniMap, ReactFlow, type Edge, type Node } from '@xyflow/react'
import { Network } from 'lucide-react'
import { useCollection } from '@/hooks/use-workspace'
import { useUiStore } from '@/stores/ui'
import { shortId, type WorkspaceRecord } from '@/lib/records'
import { EmptyState } from '@/components/empty-state'
import { ErrorState, LoadingState } from '@/components/query-state'
import { RecordDialog } from '@/components/record-dialog'
import { AgentNetworkGraph } from '@/features/network/agent-network'
import '@xyflow/react/dist/style.css'

export function NetworkCanvas({ compact = false, variant = 'agents' }: { compact?: boolean; variant?: 'agents' | 'evidence' }) {
  return variant === 'agents' ? <AgentNetworkGraph compact={compact} /> : <EvidenceCanvas compact={compact} variant={variant} />
}

function EvidenceCanvas({ compact = false, variant = 'evidence' }: { compact?: boolean; variant?: 'agents' | 'evidence' }) {
  const primary = useCollection(variant === 'agents' ? 'agents' : 'evidence')
  const investigations = useCollection('investigations')
  const theme = useUiStore(state => state.theme)
  const [filter, setFilter] = useState('all')
  const [selected, setSelected] = useState<WorkspaceRecord | null>(null)
  const statuses = [...new Set((primary.data?.items || []).map(record => record.status).filter((value): value is string => !!value))]
  const { nodes, edges } = useMemo(() => {
    const records = primary.isError ? [] : (primary.data?.items || []).filter(record => filter === 'all' || record.status === filter)
    const nodes: Node[] = records.map((record, index) => ({
      id: record.id!, position: { x: (index % 3) * 272, y: Math.floor(index / 3) * 144 },
      className: variant === 'agents' ? 'agent-graph-node' : 'evidence-graph-node',
      data: { label: <button className="graph-node-label" onClick={() => setSelected(record)}><span className="graph-node-top"><span className="graph-node-mark">{variant === 'agents' ? 'A' : 'E'}</span><code>{shortId(record.id)}</code></span><strong>{record.name || observationLabel(record.summary) || record.kind || 'Record'}</strong><span>{record.owner || record.kind || 'Source record'}</span></button> },
    }))
    const edges: Edge[] = []
    if (variant === 'evidence' && investigations.isSuccess) {
      const parents = investigations.data.items.filter(parent => records.some(record => record.investigation_id === parent.id))
      parents.forEach((parent, index) => nodes.push({ id: `case-${parent.id}`, position: { x: -320, y: index * 144 }, className: 'case-graph-node', data: { label: <button className="graph-node-label" onClick={() => setSelected(parent)}><span className="graph-node-top"><span className="graph-node-mark">C</span><code>{shortId(parent.id)}</code></span><strong>{parent.objective}</strong><span>Investigation record</span></button> } }))
      records.forEach(record => { if (parents.some(parent => parent.id === record.investigation_id)) edges.push({ id: `${record.investigation_id}-${record.id}`, source: `case-${record.investigation_id}`, target: record.id!, type: 'smoothstep', label: 'recorded in' }) })
    }
    return { nodes, edges }
  }, [primary.data, primary.isError, investigations.data, investigations.isSuccess, filter, variant])
  const failure = primary.isError ? primary : variant === 'evidence' && investigations.isError ? investigations : null
  return <><div className={`network-canvas ${compact ? 'compact' : ''}`} aria-label={variant === 'agents' ? 'Agent network graph' : 'Evidence relationship graph'}>
    <ReactFlow nodes={nodes} edges={edges} forceColorMode={theme} nodesDraggable={false} nodesConnectable={false} minZoom={0.25} maxZoom={2} fitView fitViewOptions={{ padding: 0.3 }} attributionPosition="bottom-right"><Background color={theme === 'dark' ? '#303741' : '#cbd2dd'} gap={24} size={1} /><Controls showInteractive={false} />{!compact && nodes.length > 0 && <MiniMap pannable zoomable />}</ReactFlow>
    <div className="graph-toolbar"><div className="graph-view-label"><span className="graph-layer-mark" />{variant === 'agents' ? 'Identity layer' : 'Evidence layer'}<span className="graph-counter mono">{primary.isPending ? 'Loading' : primary.isError ? 'Unavailable' : `${nodes.length} nodes / ${edges.length} relations`}</span></div>{variant === 'agents' && !compact && <label className="graph-filter"><select aria-label="Filter agents by status" value={filter} onChange={event => setFilter(event.target.value)}><option value="all">All statuses</option>{statuses.map(status => <option key={status} value={status}>{status}</option>)}</select></label>}</div>
    {primary.isPending ? <div className="graph-state"><LoadingState /></div> : failure ? <div className="graph-state"><ErrorState error={failure.error!} retry={() => void failure.refetch()} /></div> : nodes.length === 0 && <div className="graph-state"><EmptyState icon={Network} title={filter === 'all' ? variant === 'agents' ? 'Your network starts here' : 'No evidence relationships yet' : 'No agents match this status'} description={variant === 'agents' ? 'Registered agents will appear here. Connections are shown only when supported by recorded relations.' : 'Evidence records and their explicit investigation references will appear here.'}>{filter !== 'all' ? <button className="text-button" onClick={() => setFilter('all')}>Reset filter</button> : <Link className="text-button" to={variant === 'agents' ? '/agents' : '/investigations'}>{variant === 'agents' ? 'Explore agent directory' : 'View investigations'}</Link>}</EmptyState></div>}
    <div className="graph-corner-label mono">{variant === 'agents' ? 'REGISTRY / NO INFERRED LINKS' : 'EXPLICIT REFERENCES ONLY'}</div>
  </div><RecordDialog record={selected} onClose={() => setSelected(null)} /></>
}
