import { Cpu, Database, Info, Server, ShieldCheck } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { localApi } from './execution-stream'
import { Link } from 'react-router-dom'
import { useSummary, useHealth, useReadiness, useSettings } from '@/hooks/use-workspace'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Tooltip } from '@/components/ui/tooltip'

export function TrustInsights() {
  const {data, isError} = useSummary()
  const total = data?.assessed_work
  const successes = data?.verified_contributions
  return <Card className="trust-insights"><CardHeader><div className="panel-heading"><ShieldCheck size={16} /><CardTitle>Trust insights</CardTitle></div><Link to="/trust" className="panel-link">Open ledger</Link></CardHeader>
    <div className="trust-content">
      <div><span className="trust-value mono">{total ?? '—'}</span><span className="muted">Assessed work</span></div>
      <div><span className="trust-value mono">{total && successes != null ? Math.round(100*successes/total)+'%' : '—'}</span>
        <Tooltip label="Credited successes divided by credited successes and failures. Neutral work is excluded."><span className="muted" tabIndex={0}>Success share <Info size={12} /></span></Tooltip></div>
      <div className="trust-note"><ShieldCheck size={16} /><p>{isError ? 'Assessments unavailable.' : total===0 ? 'No credited assessments yet.' : 'Individual reliability is measured separately for each capability.'}</p></div>
    </div></Card>
}

export function SystemHealth() {
  const health = useHealth()
  const ready = useReadiness()
  const settings = useSettings()
  const models = useQuery({queryKey:['overview-models'],queryFn:()=>localApi<{available:boolean; installed:string[]}>('autonomy/models'),enabled:!!settings.data?.ollama_enabled,refetchInterval:15000})
  const available = models.data?.available && models.data.installed.includes(settings.data?.ollama_model || '')
  const services = [
    { label: 'Backend API', icon: Server, text: health.isSuccess ? 'Connected' : health.isError ? 'Unavailable' : 'Checking', state: health.isSuccess ? 'ok' : health.isError ? 'error' : 'pending' },
    { label: 'SQLite database', icon: Database, text: ready.isSuccess && ready.data.database === 'connected' ? 'Connected' : ready.isError ? 'Unavailable' : 'Checking', state: ready.isSuccess && ready.data.database === 'connected' ? 'ok' : ready.isError ? 'error' : 'pending' },
    { label: 'Local AI', icon: Cpu, text: !settings.data ? 'Unknown' : !settings.data.ollama_enabled ? 'Disabled' : models.isPending ? 'Checking' : available ? 'Model installed' : 'Unavailable', state: available ? 'ok' : models.isError ? 'error' : 'pending' },
  ]
  return <Card className="system-health"><CardHeader><div className="panel-heading"><Server size={16} /><CardTitle>System health</CardTitle></div><Badge>LOCAL</Badge></CardHeader><div className="health-services">{services.map(({ label, icon: Icon, text, state }) => <div key={label}><span><Icon size={14} />{label}</span><span className={`service-state ${state}`}><span className={`status-dot ${state === 'ok' ? 'online' : state === 'error' ? 'offline' : ''}`} />{text}</span></div>)}</div></Card>
}
