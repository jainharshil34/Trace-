import { Dialog } from 'radix-ui'
import { Copy, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { notify } from '@/components/toasts'
import type { WorkspaceRecord } from '@/lib/records'

export function RecordDialog({ record, onClose, title = 'Recorded details' }: { record: WorkspaceRecord | null; onClose: () => void; title?: string }) {
  async function copyId() {
    try { await navigator.clipboard.writeText(record?.id ?? ''); notify('Record identifier copied', 'success') }
    catch { notify('Clipboard unavailable. Select the identifier to copy it.', 'error') }
  }
  return <Dialog.Root open={!!record} onOpenChange={open => { if (!open) onClose() }}><Dialog.Portal><Dialog.Overlay className="dialog-overlay" /><Dialog.Content className="dialog-panel record-panel"><div className="dialog-heading"><div><Dialog.Title>{title}</Dialog.Title><Dialog.Description>Source fields returned by the local API.</Dialog.Description></div><Dialog.Close asChild><Button variant="ghost" size="icon" aria-label="Close record"><X size={18} /></Button></Dialog.Close></div><dl className="record-details">{record && Object.entries(record).map(([key, value]) => <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd className={key === 'id' || key.endsWith('_id') ? 'mono' : ''}>{value || 'Not recorded'}</dd></div>)}</dl><div className="dialog-footer"><span>Claims remain distinct from verified facts.</span><Button variant="outline" size="sm" onClick={() => void copyId()}><Copy size={14} />Copy ID</Button></div></Dialog.Content></Dialog.Portal></Dialog.Root>
}
