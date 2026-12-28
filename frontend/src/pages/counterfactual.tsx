import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Background, Controls, ReactFlow, type Edge, type Node, type ReactFlowInstance } from '@xyflow/react'
import { ArrowLeft, ArrowUpRight, GitBranch, LockKeyhole, RotateCcw, ShieldCheck } from 'lucide-react'
import { PageHeading } from '@/components/page-heading'
import { Button } from '@/components/ui/button'
import { useUiStore } from '@/stores/ui'
import '@xyflow/react/dist/style.css'

type Fact = { id: string; kind: string; label: string; subject: string; state: string; minimal_sufficient_sets: string[][]; sufficient_sets_exact: boolean; sufficient_sets_limitation: string | null; limitations: string[]; premises?: string[] }
type Evidence = { id: string; label: string; kind: string; source: string; scope: string; record_ids: string[]; evidence_ids: string[]; data: Record<string, unknown>; withdrawn: boolean; provenance: Record<string, unknown> }
type GraphNode = { id: string; type: string; label: string; layer: number; state?: string; operator?: string; evidence?: string[]; active?: boolean; affected?: boolean; withdrawn?: boolean }
type GraphEdge = { id: string; source: string; target: string; active?: boolean; affected?: boolean }
type Graph = { nodes: GraphNode[]; edges: GraphEdge[] }
type Projection = { status: string; facts: Record<string, Fact>; conclusion_ids: string[]; supported: string[]; graph: Graph }
type Sandbox = {
  case_id: string; order_id: string; objective: string; snapshot_hash: string; read_only: boolean; withdrawn_evidence: string[]
  original: Projection; sandbox: Projection; evidence: Evidence[]
  impact: { conclusions_preserved: string[]; conclusions_withdrawn: string[]; conclusions_gained: string[]; new_unknowns: string[]; affected_nodes: string[]; affected_edges: string[] }
  evidence_required: Fact[]
  proposed_next_question: { agent_name: string; tool: string; scope: string; question: string } | null
  partner_selection_explanation: string
  blocked_candidates: { agent_public_id: string; tool: string; reasons: string[] }[]
  evaluation: { components_recomputed: number[]; components_reused: number[]; total_components: number; matches_full_reevaluation: boolean; full_fact_count: number; method: string; scope: string }
}
type Completed = { items: { case_id: string; order_id: string; objective: string }[]; next_offset: number | null }

async function request<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api/${path}`, body === undefined ? undefined : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(typeof error.detail === 'string' ? error.detail : `Request failed (${response.status})`)
  }
  return response.json()
}

function ComparisonGraph({ graph, layout, focus, sandbox, onSelect }: { graph: Graph; layout: Graph; focus: string; sandbox: boolean; onSelect: (id: string) => void }) {
  const theme = useUiStore(s => s.theme)
  const container = useRef<HTMLDivElement>(null)
  const flow = useRef<ReactFlowInstance | null>(null)
  useEffect(() => {
    const observer = new ResizeObserver(() => { void flow.current?.fitView({ padding: .18, duration: 0 }) })
    if (container.current) observer.observe(container.current)
    return () => observer.disconnect()
  }, [])
  const { nodes, edges } = useMemo(() => {
    let visible = new Set(layout.nodes.map(n => n.id))
    if (focus !== 'all') {
      visible = new Set([focus, `conclusion:${focus}`])
      let changed = true
      while (changed) {
        changed = false
        for (const edge of layout.edges) if (visible.has(edge.target) && !visible.has(edge.source)) { visible.add(edge.source); changed = true }
      }
    }
    const positions = new Map<string, { x: number; y: number }>()
    const offsets: Record<number, number> = {}
    for (const n of [...layout.nodes].sort((a, b) => a.id.localeCompare(b.id))) {
      if (!visible.has(n.id)) continue
      positions.set(n.id, { x: (offsets[n.layer] ?? 0) * 260, y: n.layer * 130 }); offsets[n.layer] = (offsets[n.layer] ?? 0) + 1
    }
    const nodes: Node[] = graph.nodes.filter(n => visible.has(n.id)).map(n => ({
      id: n.id, position: positions.get(n.id) ?? { x: 0, y: 0 },
      className: `sandbox-proof-node ${sandbox && n.affected ? 'proof-affected' : ''} ${sandbox && n.active === false ? 'proof-inactive' : ''}`,
      style: { width: 235, background: theme === 'dark' ? '#15191f' : '#ffffff', color: theme === 'dark' ? '#f3f5f7' : '#17202e', borderColor: sandbox && n.affected ? '#f5b942' : n.state === 'SUPPORTED' ? '#64e4c4' : n.state === 'CONFLICTING' || n.state === 'CONTRADICTED' ? '#f97066' : '#719bff' },
      data: { label: <div><small>{n.operator ?? n.type}{sandbox && n.withdrawn ? ' · WITHDRAWN' : ''}</small><strong>{n.label}</strong>{n.state && <span>{n.state}</span>}</div> },
    }))
    const edges: Edge[] = graph.edges.filter(e => visible.has(e.source) && visible.has(e.target)).map(e => ({
      ...e, type: 'smoothstep', animated: sandbox && e.affected && e.active !== false,
      className: sandbox && e.affected ? 'proof-edge-affected' : '',
      style: { stroke: sandbox && e.affected ? '#f5b942' : '#719bff', strokeDasharray: sandbox && e.active === false ? '5 5' : undefined, opacity: sandbox && e.active === false ? .28 : .85 },
    }))
    return { nodes, edges }
  }, [graph, layout, focus, sandbox, theme])
  return <div ref={container} className="counterfactual-graph" aria-label={sandbox ? 'Sandbox proof graph' : 'Original proof graph'}>
    <ReactFlow key={focus} nodes={nodes} edges={edges} onInit={instance => { flow.current = instance }} fitView fitViewOptions={{ padding: .18 }} minZoom={.06} maxZoom={2} nodesDraggable={false} nodesConnectable={false} forceColorMode={theme} onNodeClick={(_, node) => onSelect(node.id)}><Background gap={22} /><Controls showInteractive={false} /></ReactFlow>
  </div>
}

function ProofInspector({ fact, evidence }: { fact?: Fact; evidence: Evidence[] }) {
  if (!fact) return <p className="sandbox-muted">Choose a conclusion to inspect its supporting evidence paths.</p>
  const name = (id: string) => evidence.find(e => e.id === id)?.label ?? 'Original customer complaint'
  return <section className="sandbox-proof-inspector" aria-label="Selected conclusion evidence paths"><h4>{fact.label}</h4><span className={`fact-state ${fact.state.toLowerCase()}`}>{fact.state}</span>
    {fact.premises && <p><strong>Required together (AND):</strong> {fact.premises.join(' AND ')}</p>}
    <p>{fact.sufficient_sets_exact ? 'Minimal sufficient evidence sets' : 'Positive evidence paths'} · alternatives use OR; all records inside each path use AND.</p>
    {fact.minimal_sufficient_sets.length ? <ol>{fact.minimal_sufficient_sets.map((path, i) => <li key={path.join('|')}><small>PATH {i + 1}{i > 0 ? ' · OR' : ''}</small><ul>{path.map(id => <li key={id}>{name(id)}<code>{id}</code></li>)}</ul></li>)}</ol> : <p>No sufficient supporting set remains for this claim.</p>}
    {fact.sufficient_sets_limitation && <p>{fact.sufficient_sets_limitation}</p>}
    <p className="sandbox-muted">{fact.limitations.join(' ')}</p>
  </section>
}

function Workspace({ initial }: { initial: Sandbox }) {
  const [data, setData] = useState(initial)
  const [selected, setSelected] = useState<string[]>([])
  const [search, setSearch] = useState('')
  const [kind, setKind] = useState('all')
  const [focus, setFocus] = useState(() => initial.original.conclusion_ids.find(id => id.startsWith('ITEM_PARCEL_MAPPED|')) ?? 'all')
  const [inspect, setInspect] = useState<string | null>(null)
  const update = useMutation({ mutationFn: (withdrawn: string[]) => request<Sandbox>(`autonomy/cases/${data.case_id}/sandbox`, { snapshot_hash: data.snapshot_hash, withdrawn_evidence: withdrawn, previous_withdrawn_evidence: data.withdrawn_evidence }), onSuccess: result => { setData(result); setSelected([]) } })
  const toggle = (id: string) => setSelected(s => s.includes(id) ? s.filter(x => x !== id) : [...s, id])
  const withdraw = (ids: string[]) => {
    const related = data.original.conclusion_ids.find(key => key.startsWith('ITEM_PARCEL_MAPPED|') && data.original.facts[key].minimal_sufficient_sets.some(path => path.some(id => ids.includes(id))))
    if (related) setFocus(related)
    update.mutate([...new Set([...data.withdrawn_evidence, ...ids])])
  }
  const restore = (ids: string[]) => update.mutate(data.withdrawn_evidence.filter(id => !ids.includes(id)))
  const sources = data.evidence.filter(e => (kind === 'all' || e.kind === kind) && `${e.label} ${e.source} ${e.scope} ${e.record_ids.join(' ')}`.toLowerCase().includes(search.toLowerCase()))
  const factName = (id: string) => data.sandbox.facts[id]?.label ?? data.original.facts[id]?.label ?? id
  const currentEvidence = data.evidence.find(e => e.id === inspect)
  const inspectedFact = inspect && data.sandbox.facts[inspect]
  function selectNode(id: string) {
    if (id.startsWith('conclusion:')) { setFocus(id.slice(11)); setInspect(null) }
    else if (data.original.facts[id]) { setFocus(id); setInspect(id) }
    else if (data.evidence.some(e => e.id === id)) setInspect(id)
  }
  return <div className="counterfactual-workspace">
    <section className="sandbox-context"><div><span className="eyebrow">FROZEN INVESTIGATION / {data.order_id}</span><h2>{data.objective}</h2><code>{data.case_id}</code></div><span className="sandbox-lock"><LockKeyhole size={14} />Read-only branch</span></section>
    <div className="sandbox-controls"><label>Conclusion to explore<select aria-label="Conclusion to explore" value={focus} onChange={e => setFocus(e.target.value)}><option value="all">Entire evidence graph</option>{data.original.conclusion_ids.map(id => <option key={id} value={id}>{data.original.facts[id].label}</option>)}</select></label><Button variant="outline" onClick={() => { update.mutate([]); setSelected([]); setInspect(null) }} disabled={update.isPending || !data.withdrawn_evidence.length}><RotateCcw size={15} />Restore original investigation</Button></div>
    <p className="sandbox-muted">Withdraw observations temporarily to discover which answers still hold. Source records, reputation and historical interactions stay committed to the original investigation.</p>
    {update.isError && <p role="alert">{update.error.message}</p>}
    <div role="status" className="sandbox-live-status" aria-live="polite">{update.isPending ? 'Reassessing dependencies…' : `${data.withdrawn_evidence.length} original observations withdrawn · ${data.sandbox.status.replaceAll('_', ' ')}`}</div>
    <div className="sandbox-split">
      {[{ side: 'original', title: 'Original investigation', value: data.original, icon: <ShieldCheck size={18} /> }, { side: 'branch', title: 'Sandbox investigation', value: data.sandbox, icon: <GitBranch size={18} /> }].map(panel => <section key={panel.side} className={`sandbox-pane ${panel.side}`} aria-label={panel.title}>
        <header><div>{panel.icon}<h3>{panel.title}</h3></div><span>{panel.side === 'original' ? 'COMMITTED' : 'TEMPORARY'}</span></header>
        <div className="sandbox-pane-status"><span>{panel.value.status.replaceAll('_', ' ')}</span><strong>{panel.value.supported.length} supported conclusions</strong></div>
        <ComparisonGraph graph={panel.value.graph} layout={data.sandbox.graph} focus={focus} sandbox={panel.side === 'branch'} onSelect={selectNode} />
        <p className="sandbox-graph-key">OR = alternative paths · AND = all observations required{panel.side === 'branch' ? ' · Amber = affected · Faded/dashed = withdrawn support' : ' · Original provenance is retained'}</p>
        <ProofInspector fact={panel.value.facts[focus]} evidence={data.evidence} />
        <details className="sandbox-conclusions"><summary>All conclusions ({panel.value.conclusion_ids.length})</summary><ul>{panel.value.conclusion_ids.map(id => <li key={id}><button onClick={() => setFocus(id)}>{panel.value.facts[id].label}</button><span className={`fact-state ${panel.value.facts[id].state.toLowerCase()}`}>{panel.value.facts[id].state}</span></li>)}</ul></details>
      </section>)}
    </div>
    {currentEvidence && <section className="sandbox-inspector" aria-label="Original evidence provenance"><Button size="sm" variant="ghost" onClick={() => setInspect(null)}>Close provenance</Button><h3>{currentEvidence.label}</h3><p>{currentEvidence.source} · {currentEvidence.scope} · {currentEvidence.withdrawn ? 'Withdrawn in this branch' : 'Retained'}</p><pre>{JSON.stringify(currentEvidence, null, 2)}</pre></section>}
    {inspectedFact && <p className="sandbox-muted">Selected claim: {inspectedFact.label}. Its original and current evidence paths appear above.</p>}
    <section className="sandbox-impact" aria-label="Live counterfactual impact">
      {([['Conclusions preserved', data.impact.conclusions_preserved, 'preserved'], ['Conclusions withdrawn', data.impact.conclusions_withdrawn, 'withdrawn'], ['New unknowns', data.impact.new_unknowns, 'unknowns']] as const).map(([label, values, style]) => <article key={label} className={style}><span>{label}</span><strong>{values.length}</strong><details><summary>Inspect {label.toLowerCase()}</summary>{values.length ? <ul>{values.map(id => <li key={id}><button onClick={() => setFocus(id)}>{factName(id)}</button></li>)}</ul> : <p>None in this branch.</p>}</details></article>)}
      <article><span>Graph dependencies affected</span><strong>{data.impact.affected_nodes.length}<small> nodes / {data.impact.affected_edges.length} edges</small></strong><p>Computed from the original and branch graphs.</p></article>
    </section>
    {data.impact.conclusions_gained.length > 0 && <section className="sandbox-inspector"><h3>Conclusions newly supported</h3><p>Withdrawing contradictory or superseding records can change a four-state result.</p><ul>{data.impact.conclusions_gained.map(id => <li key={id}>{factName(id)}</li>)}</ul></section>}
    <div className="sandbox-action-grid"><section className="sandbox-inspector"><h3>Evidence required</h3>{data.evidence_required.length ? <ul>{data.evidence_required.map(f => <li key={f.id}><strong>{f.label ?? `${f.kind} · ${f.subject}`}</strong><span className={`fact-state ${f.state.toLowerCase()}`}>{f.state}</span></li>)}</ul> : <p>No missing requirements.</p>}<p className="sandbox-muted">Missing information remains unknown; it is never negative evidence.</p></section><section className="sandbox-inspector sandbox-next-action"><span className="eyebrow">SUGGESTED NEXT ACTION</span><h3>{data.proposed_next_question ? `Ask ${data.proposed_next_question.agent_name}` : 'No authorised source question available'}</h3>{data.proposed_next_question && <><p>{data.proposed_next_question.question}</p><code>{data.proposed_next_question.tool} · {data.proposed_next_question.scope}</code></>}<p>{data.partner_selection_explanation}</p><small>Proposal only. The sandbox never sends requests or executes tools.</small></section></div>
    <section className="sandbox-evidence" aria-label="Evidence selection"><div className="sandbox-section-heading"><div><span className="eyebrow">TEMPORARY EVIDENCE WITHDRAWAL</span><h3>What would change this answer?</h3></div><span>{data.evidence.length} original observations</span></div>
      <div className="sandbox-evidence-controls"><label>Search evidence<input aria-label="Search sandbox evidence" type="search" value={search} onChange={e => setSearch(e.target.value)} placeholder="Product, parcel or record…" /></label><label>Source record type<select aria-label="Source record type" value={kind} onChange={e => setKind(e.target.value)}><option value="all">All records</option>{[...new Set(data.evidence.map(e => e.kind))].sort().map(k => <option key={k}>{k}</option>)}</select></label><Button disabled={update.isPending || !selected.length} onClick={() => withdraw(selected)}>Withdraw selected ({selected.length})</Button><Button variant="outline" disabled={update.isPending || !selected.some(id => data.withdrawn_evidence.includes(id))} onClick={() => restore(selected)}>Restore selected</Button></div>
      <div className="sandbox-evidence-list">{sources.map(row => <article key={row.id} data-evidence-id={row.id} className={row.withdrawn ? 'evidence-withdrawn' : ''}><label><input type="checkbox" aria-label={`Select ${row.label}`} checked={selected.includes(row.id)} disabled={update.isPending} onChange={() => toggle(row.id)} /><span><strong>{row.label}</strong><small>{row.source} · {row.scope}</small><code>{row.record_ids.join(', ')}</code></span></label><span className="sandbox-record-state">{row.withdrawn ? 'WITHDRAWN' : 'RETAINED'}</span><Button variant="ghost" size="sm" onClick={() => setInspect(row.id)}>Provenance</Button><Button variant="outline" size="sm" disabled={update.isPending} aria-label={`${row.withdrawn ? 'Restore' : 'Withdraw'} ${row.label}`} onClick={() => row.withdrawn ? restore([row.id]) : withdraw([row.id])}>{row.withdrawn ? 'Restore' : 'Withdraw'}</Button></article>)}{!sources.length && <p>No observations match these filters.</p>}</div>
    </section>
    <details className="sandbox-validation"><summary>Recalculation verification · {data.evaluation.matches_full_reevaluation ? 'incremental matches full reevaluation' : 'mismatch'}</summary><p>{data.evaluation.components_recomputed.length} extraction components recomputed; {data.evaluation.components_reused.length} reused; {data.evaluation.total_components} total. Full oracle compared {data.evaluation.full_fact_count} facts.</p><p>{data.evaluation.method}</p><p>{data.evaluation.scope}</p><code>Frozen snapshot {data.snapshot_hash}</code></details>
  </div>
}

export function CounterfactualPage() {
  const { caseId } = useParams()
  const navigate = useNavigate()
  const [offset, setOffset] = useState(0)
  const cases = useQuery({ queryKey: ['completed-sandbox-cases', offset], queryFn: () => request<Completed>(`autonomy/completed?offset=${offset}`) })
  const current = useQuery({ queryKey: ['counterfactual', caseId], queryFn: () => request<Sandbox>(`autonomy/cases/${caseId}/sandbox`), enabled: !!caseId, retry: false })
  return <><PageHeading eyebrow="TRACE / COUNTERFACTUAL EVIDENCE LAB" title="What would change this answer?" description="Explore the evidence. Challenge the dependencies. Preserve the original." actions={<Link to="/investigations" className="panel-link"><ArrowLeft size={14} />Investigations</Link>} />
    <section className="sandbox-picker"><label htmlFor="completed-sandbox-case">Completed investigation</label><select id="completed-sandbox-case" value={caseId ?? ''} onChange={e => navigate(e.target.value ? `/investigations/${e.target.value}/sandbox` : '/sandbox')}><option value="">Select a completed investigation</option>{caseId && !cases.data?.items.some(c => c.case_id === caseId) && <option value={caseId}>{current.data?.order_id ?? caseId}</option>}{cases.data?.items.map(c => <option key={c.case_id} value={c.case_id}>{c.order_id} · {c.objective} · {c.case_id.slice(0, 8)}</option>)}</select><div className="button-row"><Button size="sm" variant="ghost" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 50))}>Newer cases</Button><Button size="sm" variant="ghost" disabled={cases.data?.next_offset == null} onClick={() => setOffset(cases.data?.next_offset ?? offset)}>Older cases</Button></div></section>
    {(cases.isError || current.isError) && <p role="alert">{cases.error?.message ?? current.error?.message}</p>}
    {caseId && current.isPending && <p role="status">Compiling original evidence and alternative paths…</p>}
    {current.data && <Workspace key={current.data.case_id} initial={current.data} />}
    {!caseId && <section className="sandbox-empty"><GitBranch size={32} /><h2>Every answer has dependencies.</h2><p>Open a completed investigation to inspect its evidence, withdraw an observation and compare the resulting claims side by side.</p><Link to="/investigations">Run an investigation <ArrowUpRight size={14} /></Link></section>}
  </>
}
