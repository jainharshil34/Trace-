import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { PageHeading } from '@/components/page-heading'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { localApi, useExecutionStream, type TraceEvent } from '@/components/execution-stream'
import './lab.css'

type Scenario = { id: string; title: string; explanation: string; phases: string[]; limitations: string[] }
type Entry = { id: string; scenario: string; status: string; created_at: string }
type Snapshot = { agent: string; reviews: number; verified_contributions: number; integrity_points: number; integrity_incidents: number
  professional_reputation: { status: string; failures: number; posterior_mean: number; prior_only: boolean } }
type Run = {
  records: {
    delegation?: { attempted_action?: { action: string; summary: string }; accepted?: { status: string }; endorsements?: {comment:string}[] }
    observation?: { claim: { subject:string; state:string; kind:string }; evidence: { records: {record_id:string;data:{parcel_id:string;event:string}}[] } }
    verification?: { authentication?:string; criterion?:string; validation?:{status:string;criterion:string}; affected_conclusions?:{canonical:string} }
    recovery?: { action?:string; legitimate_action?:{status:string} }
  }
  run_id: string; status: string; index: number; execution: { status: string; worker_active: boolean }
  profiles: { id: string; display_name: string; public_id: string; description: string; allowed_actions: string[] }[]
  events: TraceEvent[]; before: Record<string, Snapshot>; current_reputation: Record<string, Snapshot>
  observed_result?: { interpretation: string; actual: Record<string, unknown> }
}
const base = 'simulation-lab/runs'
function reputation(s: Snapshot) {
  const p = s.professional_reputation
  return p.prior_only ? p.status : p.status + ' · ' + p.posterior_mean.toFixed(3)
}
function Report({ run }: { run: Run }) {
  const {delegation,observation,verification,recovery}=run.records
  return <>
    <h3>Actions and evidence</h3>
    {!delegation && <p>Waiting for delegation.</p>}
    {delegation?.attempted_action && <p>Attempted {delegation.attempted_action.action}. {verification?.authentication && <>Authentication {verification.authentication}. {verification.criterion}</>} {recovery?.legitimate_action && <>Legitimate request {recovery.legitimate_action.status}.</>}</p>}
    {delegation?.endorsements?.map(e=><p key={e.comment}>{e.comment}</p>)}
    {delegation?.accepted && <p>Tracking responsibility · acceptance message {delegation.accepted.status}</p>}
    {observation && <>
      <p>Submitted claim · {observation.claim.subject} · {observation.claim.kind} · {observation.claim.state}</p>
      <ul>{observation.evidence.records.filter(r=>r.data.parcel_id===observation.claim.subject).map(r=><li key={r.record_id}>{r.record_id} · {r.data.event}</li>)}</ul>
    </>}
    {verification?.validation && <p>Validation · {verification.validation.status} · {verification.validation.criterion} Canonical conclusion · {verification.affected_conclusions?.canonical}</p>}
    {recovery?.action && <p>{recovery.action}</p>}
    <h3>Observed result</h3>
    {run.observed_result ? <>
      <strong>{run.observed_result.interpretation}</strong>
      {Object.entries(run.observed_result.actual).map(([key,value]) =>
        <div className="lab-result" key={key}><b>{key.replaceAll('_',' ')}</b>
          {typeof value === 'object' ? <pre>{JSON.stringify(value,null,2)}</pre> : String(value)}</div>)}
    </> : <p>No published result.</p>}
    <h3>Professional reputation · before → {run.observed_result ? 'after' : 'current'}</h3>
    <p>Tracking interpretation · posterior mean appears only with assessed work. Integrity is tracked separately.</p>
    <div className="lab-table"><table><thead><tr>{['Participant','Reviews','Verified contributions','Failures','Professional reputation','Incidents','Integrity points'].map(t=><th key={t}>{t}</th>)}</tr></thead>
      <tbody>{Object.entries(run.before).map(([id,a])=>{
        const b=run.current_reputation[id]
        return <tr key={id}><th>{a.agent}</th><td>{a.reviews} → {b.reviews}</td><td>{a.verified_contributions} → {b.verified_contributions}</td>
          <td>{a.professional_reputation.failures} → {b.professional_reputation.failures}</td><td>{reputation(a)} → {reputation(b)}</td>
          <td>{a.integrity_incidents} → {b.integrity_incidents}</td><td>{a.integrity_points} → {b.integrity_points}</td></tr>
      })}</tbody></table></div>
    <div className="lab-grid"><section><h3>Live timeline · inspect decisions</h3>
      {run.events.map(e=><details key={e.id}><summary><time>{new Date(e.at).toLocaleTimeString()}</time> {e.message}</summary><pre>{JSON.stringify(e.data,null,2)}</pre></details>)}
    </section><section><h3>Participant profiles</h3>
      {run.profiles.map(p=><details key={p.id}><summary>{p.display_name}</summary><code>{p.public_id} · {p.id}</code><p>{p.description}</p><p>Allowed actions · {p.allowed_actions.join(', ')}</p></details>)}
    </section></div>
  </>
}

function Experiment({ scenario, history, refresh, initial }: { scenario: Scenario; history: Entry[]; refresh: () => void; initial?: string }) {
  const [id, select] = useState(initial || history[0]?.id || '')
  const path = base + '/' + id
  const query = useQuery({ queryKey: ['lab', id], enabled: !!id, queryFn: () => localApi<Run>(path),
    refetchInterval: q => q.state.data?.execution.worker_active ? 1500 : false })
  const run = query.data
  const terminal = run && ['completed','cancelled'].includes(run.status)
  const offline = useExecutionStream(id && !terminal ? path : '', () => { void query.refetch(); refresh() })
  const action = useMutation({
    mutationFn: async (command: string) => {
      const current = id || (await localApi<Run>(base,{scenario:scenario.id})).run_id
      if (!id) select(current)
      if (!id && command === 'reset') return current
      return (await localApi<Run>(base + '/' + current + '/' + command,{})).run_id
    },
    onSuccess: next => { select(next); if (next===id) void query.refetch() },
    onSettled: refresh
  })
  const active = run?.execution.worker_active
  const paused = run?.execution.status==='paused'
  const pending = action.isPending || (!!id && !run)
  const controls = [
    {command:'start',label:'Run',enabled:!active && !paused && !terminal},
    {command:'pause',label:'Pause',enabled:active && !paused && !terminal},
    {command:'resume',label:'Resume',enabled:run && !active && !terminal && (paused || run.status==='active')},
    {command:'step',label:'Step',enabled:!active && !terminal},
    {command:'cancel',label:'Cancel',enabled:run && !terminal},
    {command:'reset',label:'Reset',enabled:true},
  ]
  return <Card><CardHeader><CardTitle>{scenario.title}</CardTitle></CardHeader><CardContent>
    <p>{scenario.explanation}</p>
    <div className="lab-actions">
      {controls.map(({command,label,enabled})=><Button key={command} variant={command==='start'?'default':'outline'}
        disabled={pending || !enabled} onClick={()=>action.mutate(command)}>{label}</Button>)}
    </div>
    <p role="status">{terminal ? run.status : run?.execution.status || 'Ready'} · {run?.index || 0}/{scenario.phases.length} phases {offline && '· Stream interrupted'}</p>
    <progress value={run?.index || 0} max={scenario.phases.length} aria-label="Completed phases"/>
    <p>{scenario.phases.join(' → ')}</p>
    {history.length>0 && <select aria-label="Run history" value={id} disabled={action.isPending} onChange={e=>select(e.target.value)}>{history.map(h=><option key={h.id} value={h.id}>{new Date(h.created_at).toLocaleString()} · {h.id.slice(0,8)} · {h.status}</option>)}</select>}
    {(action.error || query.error) && <p role="alert">{action.error?.message || query.error?.message}</p>}
    {run && <Report run={run}/>}
    <h3>Remaining limitations</h3><ul>{scenario.limitations.map(l=><li key={l}>{l}</li>)}</ul>
  </CardContent></Card>
}
export function SimulationLab() {
  const catalogue=useQuery({queryKey:['simulation-lab'],queryFn:()=>localApi<{scenarios:Scenario[];runs:Entry[]}>('simulation-lab')})
  const record=new URLSearchParams(location.search).get('record')
  const [chosen,choose]=useState('')
  const data=catalogue.data
  const selected=data?.runs.find(r=>r.id===record)
  const scenario=data?.scenarios.find(s=>s.id===(chosen || selected?.scenario)) || data?.scenarios[0]
  return <div className="lab"><PageHeading title="Simulations" eyebrow="Simulation Lab · Dumroo PS2" description="Each run uses a separate local database and fictional accounts. Step advances one phase. Reset preserves the previous record."/>
    {catalogue.error && <p role="alert">{catalogue.error.message}</p>}
    {data && scenario && <><div className="lab-actions">{data.scenarios.map((s,i)=><Button key={s.id} aria-pressed={s===scenario} variant={s===scenario?'default':'outline'} onClick={()=>choose(s.id)}>0{i+1} · {s.title}</Button>)}</div>
      <Experiment key={scenario.id} scenario={scenario} initial={selected?.scenario===scenario.id?selected.id:undefined} history={data.runs.filter(r=>r.scenario===scenario.id)} refresh={()=>void catalogue.refetch()}/></>}
  </div>
}
