import { useMemo, useState } from 'react'
import { Background, Controls, ReactFlow, type Edge, type Node } from '@xyflow/react'
import { useUiStore } from '@/stores/ui'
import '@xyflow/react/dist/style.css'

type Fact = { id: string; kind: string; subject: string; state: string; support: string[]; opposition: string[]; limitations: string[]; values: unknown[] }
type GraphNode = { id: string; type: string; label: string; state?: string; [key: string]: unknown }
type GraphEdge = { id: string; source: string; target: string; type: string }
type Question = { id: string; tool: string; agent_name: string; agent_public_id: string; scope: string; question: string; fact_keys: string[]; requested_fields: string[]; worst_case_remaining: number | null; informative_answers: { answer: Record<string, boolean>; compatible_hypotheses: number }[]; reliability: { status: string; verified: number; rejected: number }; outcome_model: string }
export type Planning = {
  objective: string
  facts: Fact[]
  missing_evidence: Fact[]
  hypotheses: { exact: boolean; count: number | null; variables: string[]; fixed: Record<string, boolean>; examples: Record<string, boolean>[]; examples_truncated: boolean; limitation: string | null }
  active_collaborators: { agent_id: string; name: string; owner: string; availability: string }[]
  proposed_next_question: Question | null
  partner_selection_explanation: string
  eligible_questions: Question[]
  blocked_candidates: { agent_public_id: string; tool: string; reasons: string[] }[]
  verified_records: { id: string; record_id: string; source: string; scope: string; data: unknown; observed_at: string }[]
  contradictory_observations: { fact_id: string; support: string[]; opposition: string[] }[]
  supported_conclusions: Fact[]
  rules: { rule_id: string; required_premises: string[]; accepted_evidence_types: string[]; source_authority: string[]; limitations: string[]; alternative_valid_support: string[] }[]
  graph: { nodes: GraphNode[]; edges: GraphEdge[] }
}

const layers = ['AGENT', 'SOURCE_RECORD', 'OBSERVATION', 'FACT', 'CLAIM', 'CONCLUSION']
const colours: Record<string, string> = { SUPPORTED: '#64e4c4', CONTRADICTED: '#f97066', CONFLICTING: '#f5b942', UNKNOWN: '#98a2b3' }

function EvidenceGraph({ graph }: { graph: Planning['graph'] }) {
  const theme = useUiStore(s => s.theme)
  const [filter, setFilter] = useState('all')
  const [selected, setSelected] = useState<string | null>(null)
  const selectedNode = graph.nodes.find(n => n.id === selected)
  const { nodes, edges } = useMemo(() => {
    const offsets: Record<string, number> = {}
    const visible = graph.nodes.filter(n => filter === 'all' || n.type === filter)
    const ids = new Set(visible.map(n => n.id))
    const nodes: Node[] = visible.map(n => {
      const row = offsets[n.type] ?? 0; offsets[n.type] = row + 1
      return { id: n.id, position: { x: layers.indexOf(n.type) * 330, y: row * 120 }, style: { width: 290, borderColor: colours[n.state ?? 'UNKNOWN'], background: theme === 'dark' ? '#15191f' : '#ffffff', color: theme === 'dark' ? '#f3f5f7' : '#17202e' }, data: { label: <div><small>{n.type}</small><strong>{n.label}</strong>{n.state && <small>{n.state}</small>}</div> } }
    })
    const edges: Edge[] = graph.edges.filter(e => ids.has(e.source) && ids.has(e.target)).map(e => ({ id: e.id, source: e.source, target: e.target, type: 'smoothstep', label: e.type, style: { stroke: e.type === 'CONTRADICTS' ? '#f97066' : e.type === 'SUPERSEDES' ? '#f5b942' : '#719bff' } }))
    return { nodes, edges }
  }, [graph, filter, theme])
  return <section aria-label="Live evidence dependency graph"><div className="board-graph-heading"><h3>Evidence dependency graph</h3><label>Node types <select value={filter} onChange={e => setFilter(e.target.value)}><option value="all">All types</option>{layers.map(t => <option key={t}>{t}</option>)}</select></label><span>{nodes.length} nodes · {edges.length} edges</span></div><div className="board-graph"><ReactFlow key={filter} nodes={nodes} edges={edges} forceColorMode={theme} fitView fitViewOptions={{ padding: 40 }} minZoom={0.08} maxZoom={2} nodesDraggable={false} nodesConnectable={false} onNodeClick={(_, node) => setSelected(node.id)}><Background gap={24} /><Controls showInteractive={false} /></ReactFlow></div><p>Pan and zoom; select a node to inspect its original provenance. Red edges contradict; amber edges explicitly supersede.</p>{selectedNode && <div className="board-inspector" aria-label="Selected graph record"><button type="button" onClick={() => setSelected(null)}>Close record</button><h4>{selectedNode.label}</h4><pre>{JSON.stringify(selectedNode, null, 2)}</pre></div>}</section>
}

export function InvestigationBoard({ planning }: { planning: Planning }) {
  const [showAllFacts, setShowAllFacts] = useState(false)
  const question = planning.proposed_next_question
  return <section className="investigation-board" aria-label="Reverse evidence investigation board"><h2>Reverse evidence investigation board</h2><p><strong>Current objective:</strong> {planning.objective}</p>
    <div className="board-grid"><section><h3>Remaining compound hypotheses</h3><p className="board-count">{planning.hypotheses.count ?? 'Exact count unavailable'}</p><p>Compatible combinations of the currently grounded facts. Explanations can overlap; discovering more parcels expands the fact space. No probabilities are assigned.</p><details><summary>Inspect hypothesis assignments</summary><p>Fixed evidence constraints</p><pre>{JSON.stringify(planning.hypotheses.fixed, null, 2)}</pre><ol>{planning.hypotheses.examples.map((h, i) => <li key={i}><pre>{JSON.stringify(h, null, 2)}</pre></li>)}</ol>{planning.hypotheses.examples_truncated && <p>Showing a sample of the exact compatible set.</p>}{planning.hypotheses.limitation && <p>{planning.hypotheses.limitation}</p>}</details></section>
      <section><h3>Missing or conflicting evidence</h3>{planning.missing_evidence.length ? <ul>{planning.missing_evidence.map(f => <li key={f.id}><strong>{f.kind}</strong> · {f.subject}<span className={`fact-state ${f.state.toLowerCase()}`}>{f.state}</span></li>)}</ul> : <p>No unresolved fact requirements.</p>}</section>
      <section><h3>Active collaborators</h3><ul>{planning.active_collaborators.map(a => <li key={a.agent_id}><strong>{a.name}</strong> · {a.owner} · {a.availability}</li>)}</ul></section>
      <section><h3>Proposed next question</h3>{question ? <><p>{question.question}</p><p>Partner: {question.agent_name} · {question.scope}</p><p>Worst informative answer: {question.worst_case_remaining ?? 'not computed'} compatible hypotheses.</p><p>{question.requested_fields.length} requested fields · reliability {question.reliability.status} ({question.reliability.verified} verified, {question.reliability.rejected} rejected).</p><details><summary>Inspect minimax answer sets</summary><p>{question.outcome_model}</p><pre>{JSON.stringify(question.informative_answers, null, 2)}</pre><p>Missing or unavailable answers do not eliminate hypotheses.</p></details></> : <p>No unqueried eligible question remains.</p>}<h4>Partner selection explanation</h4><p>{planning.partner_selection_explanation}</p><details><summary>Eligible and excluded alternatives</summary><ul>{planning.eligible_questions.map(q => <li key={q.id}>{q.agent_public_id} · {q.tool} · worst {q.worst_case_remaining ?? 'not computed'} · {q.requested_fields.length} fields</li>)}</ul><ul>{planning.blocked_candidates.map((b, i) => <li key={i}>{b.agent_public_id} · {b.tool}: {b.reasons.join('; ')}</li>)}</ul></details></section></div>
    <EvidenceGraph graph={planning.graph} />
    <div className="board-grid"><section><h3>Verified source records ({planning.verified_records.length})</h3><details><summary>Inspect records and observation times</summary><ul>{planning.verified_records.map(r => <li key={r.id}><strong>{r.record_id}</strong> · {r.source} · {r.scope} · {r.observed_at}<pre>{JSON.stringify(r.data, null, 2)}</pre></li>)}</ul></details></section><section><h3>Contradictory observations</h3>{planning.contradictory_observations.length ? <ul>{planning.contradictory_observations.map(c => <li key={c.fact_id}><strong>{c.fact_id}</strong><details><summary>Support and opposition provenance</summary><pre>{JSON.stringify(c, null, 2)}</pre></details></li>)}</ul> : <p>No contradictory accepted observations are recorded.</p>}</section><section><h3>Supported conclusions</h3><ul>{planning.supported_conclusions.map(f => <li key={f.id}><strong>{f.kind}</strong> · {f.subject}<span className="fact-state supported">SUPPORTED</span><details><summary>Limitations and evidence</summary><p>{f.limitations.join(' ')}</p><pre>{JSON.stringify({ support: f.support, values: f.values }, null, 2)}</pre></details></li>)}</ul></section><section><h3>Four-state facts</h3><button type="button" onClick={() => setShowAllFacts(v => !v)}>{showAllFacts ? 'Hide facts' : 'Show all facts'}</button>{showAllFacts && <ul>{planning.facts.map(f => <li key={f.id}>{f.kind} · {f.subject}<span className={`fact-state ${f.state.toLowerCase()}`}>{f.state}</span></li>)}</ul>}<details><summary>Declarative rule catalogue</summary>{planning.rules.map(rule => <details key={rule.rule_id}><summary>{rule.rule_id}</summary><pre>{JSON.stringify(rule, null, 2)}</pre></details>)}</details></section></div>
  </section>
}
