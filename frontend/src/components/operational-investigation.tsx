import { InvestigationBoard, type Planning } from './investigation-board'
import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Button } from './ui/button'
import { Card, CardContent, CardHeader, CardTitle } from './ui/card'

import { localApi as request, useExecutionStream } from './execution-stream'
type Execution = {status:string;phase:string;worker_active:boolean}
type State = { planning?: Planning; case_id: string; status: string; remaining_steps: number; active_agents: string[]; decisions: { agent_id: string; action: string; tool: string; explanation: string; source: string; result: unknown }[]; conclusion?: { findings: { summary: string; references: string[] }[]; limitations: string[]; questions: string[] } }

export function OperationalInvestigation() {
  const location = useLocation()
  const navigate = useNavigate()
  const cache = useQueryClient()
  const [order, setOrder] = useState('ORD-1042')
  const [complaint, setComplaint] = useState('I ordered keyboard, mouse and headphones but received only keyboard and mouse. Where are my headphones?')
  useEffect(() => {
    if (typeof location.state?.draft === 'string') {
      setComplaint(location.state.draft)
      navigate('/investigations', {replace:true, state:null})
    }
  }, [location.state,navigate])
  const [mode, setMode] = useState('LIGHT')
  const [demo, setDemo] = useState(false)
  const [identifier, setIdentifier] = useState<string | null>(()=>sessionStorage.getItem('trace.activeCase'))
  const [executionError, setExecutionError] = useState('')
  const orders = useQuery({ queryKey: ['synthetic-orders'], queryFn: () => request<{ items: { order_id: string }[] }>('autonomy/orders') })
  const records = useQuery({ queryKey: ['synthetic-records', order], queryFn: () => request<{ items: { source: string; scope: string; kind: string; count: number }[] }>(`autonomy/orders/${order}/records`) })
  const agents = useQuery({ queryKey: ['execution-agent-names'], queryFn: () => request<{ items: { id: string; name: string }[] }>('agents') })
  const state = useQuery({ queryKey: ['execution-state', identifier], queryFn: () => request<State>(`autonomy/cases/${identifier}`), enabled: !!identifier, refetchInterval: query => query.state.data?.status === 'active' || !query.state.data ? 1000 : false })
  const start = useMutation({ mutationFn: () => request<State>('autonomy/cases', { order_id: order, objective: complaint.trim(), mode, demonstration: demo, max_steps: 32 }), onSuccess: created => {
    sessionStorage.setItem('trace.activeCase',created.case_id); setIdentifier(created.case_id); setExecutionError(''); cache.setQueryData(['execution-state', created.case_id], created)
    void request<Execution>('autonomy/cases/'+created.case_id+'/start',{}).then(result=>cache.setQueryData(['execution',created.case_id],result)).catch(error=>setExecutionError(String(error)))
  } })
  const path = 'autonomy/cases/' + identifier
  const execution = useQuery({ queryKey:['execution',identifier], enabled:!!identifier && state.data?.status==='active',
    queryFn:()=>request<Execution>(path+'/execution'),
    refetchInterval:q=>q.state.data?.worker_active ? 1200 : false })
  const refresh = () => {
    void state.refetch({cancelRefetch:false})
    void execution.refetch({cancelRefetch:false})
    void cache.invalidateQueries({queryKey:['collection','investigations']})
  }
  const offline = useExecutionStream(identifier && state.data?.status==='active' ? path : '',refresh)
  const supervise = useMutation({
    mutationFn:(command:string)=>request<Execution | State>(path+'/'+command,{}),
    onSuccess: result => {
      if ('worker_active' in result) cache.setQueryData(['execution',identifier], result)
      else cache.setQueryData(['execution-state',identifier], result)
    },
    onSettled:refresh
  })
  const running = execution.data?.worker_active
  const paused = execution.data?.status==='paused'
  const cancel = useMutation({
    mutationFn: () => request<State>(path+'/cancel', {}),
    onSuccess: async result => {
      await cache.cancelQueries({queryKey:['execution-state',result.case_id]})
      cache.setQueryData(['execution-state',result.case_id],result)
      void cache.invalidateQueries({queryKey:['collection','investigations']})
    }
  })
  const name = (id: string) => agents.data?.items.find(a => a.id === id)?.name ?? id
  const busy = start.isPending || state.data?.status === 'active' || (!!identifier && state.isPending)
  return <Card className="operational-investigation"><CardHeader><CardTitle>Investigate a synthetic order</CardTitle></CardHeader><CardContent>
    <form onSubmit={event => { event.preventDefault(); start.mutate() }}>
      <label htmlFor="synthetic-order">Synthetic order</label><select id="synthetic-order" value={order} disabled={busy} onChange={event => setOrder(event.target.value)}>{orders.data?.items.map(row => <option key={row.order_id}>{row.order_id}</option>)}</select>
      <label htmlFor="customer-complaint">Customer complaint</label><textarea id="customer-complaint" required minLength={3} maxLength={2000} value={complaint} disabled={busy} onChange={event => setComplaint(event.target.value)} rows={3} />
      <label htmlFor="execution-tier">Execution mode</label><select id="execution-tier" value={mode} disabled={busy} onChange={e => setMode(e.target.value)}><option value="LIGHT">LIGHT · Qwen3.5 2B</option><option value="BALANCED">BALANCED · Qwen3.5 4B</option><option value="ADVANCED">ADVANCED · Qwen3.5 9B</option></select>
      <label><input type="checkbox" checked={demo} disabled={busy} onChange={e => setDemo(e.target.checked)} />Deterministic demonstration fallback</label>
      <details><summary>Available operational records ({records.data?.items.reduce((n,r) => n+r.count,0) ?? '…'})</summary><p>Record counts describe stored snapshots. Availability and freshness are checked by each authorized tool.</p><ul>{records.data?.items.map(r => <li key={`${r.scope}:${r.kind}`}>{r.source} · {r.scope} · {r.kind}: {r.count}</li>)}</ul></details>
      {(orders.isError || records.isError) && <p role="alert">Synthetic source metadata could not be loaded.</p>}
      <Button type="submit" disabled={busy || !orders.data || complaint.trim().length < 3}>Start investigation</Button>
    </form>
    {state.data && <section aria-label="Live investigation"><p role="status">Execution status: {state.data.status} · {state.data.remaining_steps} steps remaining</p><p>Participating agents: {state.data.active_agents.map(name).join(', ')}</p>{state.data.status==='active' && <>
        <p>{execution.data?.status} · {execution.data?.phase} {offline && '· Reconnecting'} · Pause takes effect at the next boundary.</p>
        {['pause','resume','step'].map((cmd,i)=><Button key={cmd} variant="outline" disabled={supervise.isPending || (cmd==='pause' ? !running || paused : running)} onClick={()=>supervise.mutate(cmd)}>{['Pause','Resume','Step'][i]}</Button>)}
        {supervise.error && <p role="alert">{supervise.error.message}</p>}
      </>}<Button variant="outline" disabled={cancel.isPending || state.data.status !== 'active'} onClick={() => cancel.mutate()}>Cancel investigation</Button>{state.data.planning && <InvestigationBoard planning={state.data.planning} />}<details><summary>Execution decisions and tool results</summary><ol>{state.data.decisions.map((d,i) => <li key={i}><strong>{name(d.agent_id)} · {d.action}{d.tool ? ` · ${d.tool}` : ''}</strong><p>{d.explanation} <small>({d.source})</small></p><details><summary>Tool or action result</summary><pre>{JSON.stringify(d.result, null, 2)}</pre></details></li>)}</ol></details>{state.data.conclusion && <><h3>Evidence-based findings</h3><ul>{state.data.conclusion.questions.map(q => <li key={q}>{q}</li>)}</ul><ul aria-label="Verified source findings">{state.data.conclusion.findings.map((f,i) => <li key={i}>{f.summary}<small> Evidence: {f.references.join(', ')}</small></li>)}</ul>{state.data.conclusion.limitations.length > 0 && <p>Unresolved: {state.data.conclusion.limitations.join('; ')}</p>}</>}</section>}
    {state.data?.status === 'completed' && <Link className="sandbox-completed-link" to={`/investigations/${state.data.case_id}/sandbox`}>What would change this answer? → Explore a read-only sandbox</Link>}
    {(start.isError || cancel.isError || state.isError || executionError) && <p role="alert">{start.error?.message || cancel.error?.message || state.error?.message || executionError}</p>}
  </CardContent></Card>
}
