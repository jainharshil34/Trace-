import { useState, type FormEvent } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { FlaskConical, Settings, SlidersHorizontal } from 'lucide-react'
import { api } from '@/services/api'
import { PageHeading } from '@/components/page-heading'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ErrorState, LoadingState } from '@/components/query-state'
import { AutonomyConsole } from '@/components/autonomy-console'

export function SettingsPage() {
  const settings = useQuery({ queryKey: ['settings'], queryFn: api.settings })
  const [objective, setObjective] = useState('Investigate a missing item in a synthetic order')
  const plan = useMutation({ mutationFn: api.plan })
  function submit(event: FormEvent) { event.preventDefault(); plan.mutate(objective.trim()) }
  return <><PageHeading eyebrow="LOCAL ENVIRONMENT" title="Workspace settings" description="Inspect the configuration powering this workspace. No credentials required." actions={<Badge><Settings size={13} />Read from backend</Badge>} />
    {settings.isPending ? <LoadingState /> : settings.isError ? <ErrorState error={settings.error} retry={() => void settings.refetch()} /> : <div className="settings-grid"><Card><CardHeader><div><CardTitle>Runtime configuration</CardTitle><p className="muted">Edit backend/.env and restart to change these values.</p></div><SlidersHorizontal size={19} /></CardHeader><CardContent><dl className="settings-list"><div><dt>Application</dt><dd>{settings.data.app_name} v{settings.data.version}</dd></div><div><dt>Data environment</dt><dd><Badge className="ready-badge">Synthetic only</Badge></dd></div><div><dt>Storage</dt><dd>SQLite · local file</dd></div><div><dt>Autonomous execution</dt><dd>Scoped synthetic investigations</dd></div><div><dt>Ollama integration</dt><dd>{settings.data.ollama_enabled ? 'Enabled · availability checked on request' : 'Disabled · deterministic fallback'}</dd></div><div><dt>Configured model</dt><dd><code>{settings.data.ollama_model}</code></dd></div><div><dt>Ollama origin</dt><dd><code>{settings.data.ollama_base_url}</code></dd></div></dl></CardContent></Card><Card className="settings-note"><CardContent><span className="empty-icon"><FlaskConical size={24} /></span><h2>A controlled starting point.</h2><p>Agents register through the trusted local authority. Signed scoped messages persist in agent inboxes; scoped investigations run from the Investigations page.</p><p>Health and database readiness are checked separately. Model configuration does not imply a running or downloaded model.</p></CardContent></Card></div>}
    <Card className="planner-card"><CardHeader><div><CardTitle>Capability planner · diagnostic</CardTitle><p className="muted">Test structured local output or the explicit deterministic fallback. This executes no investigation.</p></div></CardHeader><CardContent><form onSubmit={submit}><label htmlFor="objective">Synthetic objective</label><textarea id="objective" minLength={3} maxLength={2000} required value={objective} onChange={event => { setObjective(event.target.value); plan.reset() }} rows={3} /><Button type="submit" disabled={plan.isPending || objective.trim().length < 3}>{plan.isPending ? 'Checking local planner…' : 'Suggest capabilities'}</Button></form>{plan.isError && <ErrorState error={plan.error} retry={() => plan.mutate(objective.trim())} />}{plan.isSuccess && <div className="planner-result" role="status"><div><strong>Suggested capabilities</strong><Badge>{plan.data.mode === 'deterministic' ? 'Deterministic fallback' : 'Local model output · unverified'}</Badge></div><div className="capability-tags">{plan.data.capabilities.map(capability => <Badge key={capability}>{capability.replaceAll('_', ' ')}</Badge>)}</div><p>{plan.data.reason}</p>{plan.data.fallback_reason && <p className="muted">{plan.data.fallback_reason === 'disabled' ? 'Ollama is disabled in the runtime configuration.' : 'The local model was unavailable or returned invalid output.'} No actions were executed.</p>}</div>}</CardContent></Card>
    <AutonomyConsole />
  </>
}
