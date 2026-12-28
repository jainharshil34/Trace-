import { useEffect, useState, type FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Dialog } from 'radix-ui'
import { FilePenLine, Save, Sparkles, X } from 'lucide-react'
import { useUiStore } from '@/stores/ui'
import { api } from '@/services/api'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useNavigate } from 'react-router-dom'
import { notify } from '@/components/toasts'

const draftKey = 'trace.investigation-draft'
export function InvestigationDraft() {
  const navigate = useNavigate()
  const open = useUiStore(state => state.draftOpen)
  const setOpen = useUiStore(state => state.setDraftOpen)
  const [objective, setObjective] = useState('')
  const [savedAt, setSavedAt] = useState<string | null>(null)
  const plan = useMutation({ mutationFn: api.plan })
  const resetPlan = plan.reset
  useEffect(() => {
    if (!open) return
    resetPlan()
    try {
      const saved = JSON.parse(localStorage.getItem(draftKey) || 'null') as { objective?: unknown; savedAt?: unknown } | null
      setObjective(typeof saved?.objective === 'string' ? saved.objective : '')
      setSavedAt(typeof saved?.savedAt === 'string' ? saved.savedAt : null)
    } catch { setObjective(''); setSavedAt(null) }
  }, [open, resetPlan])
  function save(event: FormEvent) {
    event.preventDefault()
    try {
      localStorage.setItem(draftKey, JSON.stringify({ objective: objective.trim(), savedAt: new Date().toISOString() }))
      notify('Draft saved on this device. No investigation was submitted.', 'success')
      setOpen(false)
    } catch { notify('Browser storage is unavailable. Your draft was not saved.', 'error') }
  }
  function discard() {
    try { localStorage.removeItem(draftKey); setObjective(''); setSavedAt(null); plan.reset(); notify('Local draft removed') }
    catch { notify('Could not remove the local draft.', 'error') }
  }
  return <Dialog.Root open={open} onOpenChange={setOpen}><Dialog.Portal><Dialog.Overlay className="dialog-overlay" /><Dialog.Content className="dialog-panel draft-panel"><form onSubmit={save}>
    <div className="dialog-heading"><div><span className="dialog-kicker"><FilePenLine size={16} />INVESTIGATIONS</span><Dialog.Title>New investigation</Dialog.Title><Dialog.Description>Define an objective. This draft stays on your device. Start execution with a synthetic order on the Investigations page.</Dialog.Description></div><Dialog.Close asChild><Button variant="ghost" size="icon" aria-label="Close new investigation"><X size={18} /></Button></Dialog.Close></div>
    <div className="dialog-body"><div className="field-label"><label htmlFor="draft-objective">Investigation objective</label><Badge>Local draft</Badge></div><textarea autoFocus id="draft-objective" placeholder="Describe a discrepancy in fictional order, packing or carrier records…" value={objective} maxLength={2000} minLength={3} required rows={5} onChange={event => { setObjective(event.target.value); plan.reset() }} /><div className="field-hint"><span>Synthetic data only. Partners are never selected by the human.</span><span className="mono">{objective.length}/2000</span></div>
      <div className="inline-notice"><span className="notice-dot" /><p>Saving a local draft does not create a case. Open Investigations to select a synthetic order and start execution.</p></div>
      <Button type="button" variant="outline" size="sm" disabled={objective.trim().length < 3 || plan.isPending} onClick={() => plan.mutate(objective.trim())}><Sparkles size={14} />{plan.isPending ? 'Requesting capabilities…' : 'Preview capabilities'}</Button>
      {plan.isError && <p role="alert" className="text-error">{plan.error.message}</p>}
      {plan.isSuccess && <div className="draft-plan" role="status"><Badge>{plan.data.mode === 'deterministic' ? 'Deterministic fallback' : 'Local model · unverified'}</Badge><div className="capability-tags">{plan.data.capabilities.map(capability => <span className="mono" key={capability}>{capability}</span>)}</div><p>{plan.data.reason}</p><p className="muted">No actions were executed.</p></div>}
      {savedAt && <button className="text-button text-secondary" type="button" onClick={discard}>Discard saved local draft</button>}
    </div><div className="dialog-footer"><span>{savedAt ? 'Existing local draft' : 'Not submitted to backend'}</span><div className="button-row"><Button type="button" variant="outline" disabled={objective.trim().length < 3} onClick={() => {
      setOpen(false)
      navigate('/investigations', {state:{draft:objective.trim()}})
    }}>Choose order</Button><Button type="submit" disabled={objective.trim().length < 3}><Save size={15} />Save local draft</Button></div></div>
  </form></Dialog.Content></Dialog.Portal></Dialog.Root>
}
