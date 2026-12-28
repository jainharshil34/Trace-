import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from './ui/card'
import { Button } from './ui/button'

async function call(path: string, body?: unknown) {
  const response = await fetch(`/api/autonomy/${path}`, body === undefined ? undefined : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  if (!response.ok) throw new Error(`Request failed (${response.status})`)
  return response.json()
}

export function AutonomyConsole() {
  const [mode, setMode] = useState('LIGHT')
  const [objective, setObjective] = useState('Investigate a missing item in a synthetic order')
  const [demo, setDemo] = useState(false)
  const [state, setState] = useState<{ case_id: string; status: string; remaining_steps: number; decisions: unknown[] } | null>(null)
  const models = useQuery({ queryKey: ['autonomy-models'], queryFn: () => call('models'), refetchInterval: 15000 })
  const action = useMutation({ mutationFn: async (operation: string) => operation === 'create' ? call('cases', { objective, mode, demonstration: demo }) : call(`cases/${state?.case_id}/${operation}`, {}), onSuccess: setState })
  return <Card><CardHeader><CardTitle>Agent execution / manual steps</CardTitle></CardHeader><CardContent>
    <p>Runtime model: {models.data?.active_model ?? 'Checking…'} · {models.data?.available ? 'Ollama available' : 'Ollama unavailable'}</p>
    <label>Execution model <select value={mode} onChange={e => setMode(e.target.value)}><option>LIGHT</option><option>BALANCED</option><option>ADVANCED</option></select></label>
    <label>Objective<textarea value={objective} onChange={e => setObjective(e.target.value)} maxLength={2000} /></label>
    <label><input type="checkbox" checked={demo} onChange={e => setDemo(e.target.checked)} />Deterministic demonstration fallback</label>
    <p>Each step executes one bounded agent proposal. Missing source records remain unknown. Completion requires verified evidence.</p>
    <Button disabled={action.isPending || state?.status === 'active' || objective.trim().length < 3} onClick={() => action.mutate('create')}>Create investigation</Button>
    {state && <><p>{state.status} · {state.remaining_steps} steps remaining</p><Button disabled={action.isPending || state.status !== 'active'} onClick={() => action.mutate('step')}>Execute next decision</Button><Button disabled={action.isPending || !['active','awaiting_input'].includes(state.status)} onClick={() => action.mutate('cancel')}>Cancel investigation</Button><pre style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{JSON.stringify(state.decisions, null, 2)}</pre></>}
    {action.isError && <p role="alert">{action.error.message}</p>}
  </CardContent></Card>
}
