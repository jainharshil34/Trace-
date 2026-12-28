import { memo, useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Background, Controls, Handle, MiniMap, Position, ReactFlow, useNodesInitialized, useReactFlow, type Edge, type Node, type NodeProps } from '@xyflow/react'
import { Building2, Network, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '@/services/api'
import { useUiStore } from '@/stores/ui'
import { AgentProfileDrawer } from '@/features/agents/profile-drawer'
import { EmptyState } from '@/components/empty-state'
import { ErrorState, LoadingState } from '@/components/query-state'
import '@xyflow/react/dist/style.css'

type RegistryNode = Node<{ name: string; organization: string; availability: string; publicId: string; selected: boolean; inspect: () => void }, 'registry-agent'>
type OrganizationNode = Node<{ name: string; count: number }, 'registry-organization'>

const RegistryAgentNode = memo(function RegistryAgentNode({ data }: NodeProps<RegistryNode>) {
  return <div className={`registry-graph-agent ${data.selected ? 'selected-agent' : ''}`}><Handle type="target" position={Position.Left} isConnectable={false} /><button onClick={data.inspect} aria-label={`Inspect ${data.name}`}><span className="graph-agent-avatar">{data.name.slice(0, 2)}</span><span className="graph-agent-details"><strong>{data.name}</strong><code>{data.publicId.replace('trace:agent:', '')}</code></span><span className={`graph-availability ${data.availability}`} title={data.availability} /></button><Handle type="source" position={Position.Right} isConnectable={false} /></div>
})
const RegistryOrganizationNode = memo(function RegistryOrganizationNode({ data }: NodeProps<OrganizationNode>) {
  return <div className="registry-graph-organization"><Building2 size={13} /><strong>{data.name}</strong><span className="mono">{data.count}</span></div>
})
const nodeTypes = { 'registry-agent': RegistryAgentNode, 'registry-organization': RegistryOrganizationNode }

function FitRegistryView({ layout, compact }: { layout: string; compact: boolean }) {
  const initialized = useNodesInitialized()
  const { fitView } = useReactFlow()
  useEffect(() => {
    if (!initialized) return
    const frame = requestAnimationFrame(() => { void fitView({ padding: compact ? { top: 32, bottom: 24, x: 16 } : { top: 48, bottom: 96, x: 24 }, maxZoom: 1 }) })
    return () => cancelAnimationFrame(frame)
  }, [initialized, layout, compact, fitView])
  return null
}

export function AgentNetworkGraph({ compact = false }: { compact?: boolean }) {
  const query = useQuery({ queryKey: ['registry-network'], queryFn: api.registry.network, refetchInterval: 15000 })
  const theme = useUiStore(state => state.theme)
  const [organizationFilter, setOrganizationFilter] = useState('all')
  const [selected, setSelected] = useState<string | null>(null)
  const { nodes, edges, agentCount } = useMemo(() => {
    if (!query.data || query.isError) return { nodes: [], edges: [], agentCount: 0 }
    const agents = query.data.agents.filter(agent => organizationFilter === 'all' || agent.organization_id === organizationFilter)
    const organizations = query.data.organizations.filter(organization => agents.some(agent => agent.organization_id === organization.id))
    const nodes: (RegistryNode | OrganizationNode)[] = []
    let rowY = 0
    organizations.forEach((organization, groupIndex) => {
      if (groupIndex > 0 && groupIndex % 3 === 0) rowY += Math.max(...organizations.slice(groupIndex - 3, groupIndex).map(item => 48 + agents.filter(agent => agent.organization_id === item.id).length * 88)) + 40
      const children = agents.filter(agent => agent.organization_id === organization.id)
      const groupId = `org-${organization.id}`
      nodes.push({ id: groupId, type: 'registry-organization', position: { x: (groupIndex % 3) * 288, y: rowY }, data: { name: organization.name, count: children.length }, style: { width: 256, height: 48 + children.length * 88 }, selectable: false, draggable: false, zIndex: -1 })
      children.forEach((agent, index) => nodes.push({ id: agent.id, type: 'registry-agent', parentId: groupId, extent: 'parent', position: { x: 16, y: 40 + index * 88 }, draggable: false, data: { name: agent.name, organization: agent.organization, availability: agent.availability, publicId: agent.public_id, selected: selected === agent.id, inspect: () => setSelected(agent.id) } }))
    })
    const included = new Set(agents.map(agent => agent.id))
    const edges: Edge[] = query.data.relationships.filter(edge => included.has(edge.source) && included.has(edge.target)).map(edge => ({ id: edge.id, source: edge.source, target: edge.target, type: 'smoothstep', label: 'Verified collaboration', style: { stroke: 'var(--accent)', strokeWidth: selected && [edge.source, edge.target].includes(selected) ? 3 : 1.5, opacity: selected && ![edge.source, edge.target].includes(selected) ? 0.2 : 1 } }))
    query.data.requests.filter(edge => included.has(edge.source) && included.has(edge.target)).forEach(edge => edges.push({ id: `request-${edge.id}`, source: edge.source, target: edge.target, type: 'smoothstep', animated: true, label: edge.status === 'active' ? 'Active request' : 'Pending request', style: { stroke: 'var(--blue)', strokeDasharray: '5 4', strokeWidth: selected && [edge.source, edge.target].includes(selected) ? 3 : 1.5, opacity: selected && ![edge.source, edge.target].includes(selected) ? 0.2 : 1 } }))
    return { nodes, edges, agentCount: agents.length }
  }, [query.data, query.isError, organizationFilter, selected])
  return <><div className={`network-canvas registry-network ${compact ? 'compact' : ''}`} aria-label="Agent network graph"><ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} forceColorMode={theme} nodesConnectable={false} nodesDraggable={false} fitView fitViewOptions={{ padding: compact ? { top: 32, bottom: 24, x: 16 } : { top: 48, bottom: 96, x: 24 }, maxZoom: 1 }} minZoom={0.2} maxZoom={2} onNodeClick={(_event, node) => { if (node.type === 'registry-agent') setSelected(node.id) }} attributionPosition="bottom-right"><FitRegistryView layout={`${organizationFilter}-${nodes.length}`} compact={compact} /><Background color={theme === 'dark' ? '#303741' : '#cbd2dd'} gap={24} size={1} /><Controls showInteractive={false} />{!compact && nodes.length > 0 && <MiniMap pannable zoomable nodeColor={node => node.type === 'registry-agent' ? theme === 'dark' ? '#64E4C4' : '#087A62' : theme === 'dark' ? '#272D36' : '#D9DFE8'} />}</ReactFlow><div className="graph-toolbar"><div className="graph-view-label"><ShieldCheck size={12} />Ownership network<span className="graph-counter mono">{query.isPending ? 'Loading' : query.isError ? 'Unavailable' : `${agentCount} agents / ${edges.length} connections`}</span></div>{!compact && <label className="graph-filter"><select aria-label="Filter network by organisation" value={organizationFilter} onChange={event => setOrganizationFilter(event.target.value)}><option value="all">All organisations</option>{query.data?.organizations.map(organization => <option key={organization.id} value={organization.id}>{organization.name}</option>)}</select></label>}</div>{query.isPending ? <div className="graph-state"><LoadingState /></div> : query.isError ? <div className="graph-state"><ErrorState error={query.error} retry={() => void query.refetch()} /></div> : agentCount === 0 && <div className="graph-state"><EmptyState icon={Network} title="No registered identities in this view" description="Only persisted registry data is displayed. Collaborations are never inferred."><Link to="/agents" className="text-button">Open agent directory</Link></EmptyState></div>}<div className="graph-corner-label mono">{edges.length === 0 ? 'NO PREVIOUS COLLABORATIONS RECORDED' : 'VERIFIED HISTORY / AUTHENTICATED REQUESTS'}</div></div><AgentProfileDrawer identifier={selected} onClose={() => setSelected(null)} /></>
}
