import { observationLabel } from '@/lib/records'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQueries } from '@tanstack/react-query'
import { Dialog } from 'radix-ui'
import { FileSearch, Moon, Plus, Search, Sun, X } from 'lucide-react'
import { api } from '@/services/api'
import { navigation } from '@/lib/navigation'
import { resourceLabels, shortId } from '@/lib/records'
import { useUiStore } from '@/stores/ui'

const resources = ['agents', 'investigations', 'evidence', 'trust', 'simulations'] as const
export function CommandPalette() {
  const { commandOpen: open, setCommandOpen: setOpen, setDraftOpen, theme, setTheme } = useUiStore()
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [active, setActive] = useState(0)
  const queries = useQueries({ queries: resources.map(resource => ({ queryKey: ['collection', resource], queryFn: () => api.collection(resource), enabled: open })) })
  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); setOpen(!useUiStore.getState().commandOpen) }
    }
    window.addEventListener('keydown', shortcut)
    return () => window.removeEventListener('keydown', shortcut)
  }, [setOpen])
  useEffect(() => { if (open) { setSearch(''); setActive(0) } }, [open])
  const needle = search.trim().toLowerCase()
  const pageItems = navigation.filter(item => `${item.label} ${item.group}`.toLowerCase().includes(needle)).map(item => ({ id: item.path, label: item.label, detail: item.group, icon: item.icon, run: () => navigate(item.path) }))
  const recordItems = needle ? queries.flatMap((query, index) => (query.data?.items || []).filter(record => Object.values(record).some(value => value?.toLowerCase().includes(needle))).slice(0, 5).map(record => ({
    id: `${resources[index]}-${record.id}`, label: record.name || record.objective || observationLabel(record.summary) || record.criterion || record.scenario || shortId(record.id),
    detail: `${resourceLabels[resources[index]]} · ${shortId(record.id)}`, icon: FileSearch,
    run: () => navigate(`/${resources[index]}?record=${encodeURIComponent(record.id || '')}`),
  }))) : []
  const actions = [
    { id: 'new-investigation', label: 'New investigation', detail: 'LOCAL DRAFT', icon: Plus, run: () => setDraftOpen(true) },
    { id: 'toggle-theme', label: `Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`, detail: 'APPEARANCE', icon: theme === 'dark' ? Sun : Moon, run: () => setTheme(theme === 'dark' ? 'light' : 'dark') },
  ].filter(item => item.label.toLowerCase().includes(needle))
  const items = [...pageItems, ...recordItems, ...actions]
  const selected = Math.min(active, Math.max(0, items.length - 1))
  useEffect(() => { if (open) document.getElementById(`command-option-${selected}`)?.scrollIntoView({ block: 'nearest' }) }, [selected, open])
  function choose(index: number) { setOpen(false); items[index]?.run() }
  return <Dialog.Root open={open} onOpenChange={setOpen}><Dialog.Portal><Dialog.Overlay className="dialog-overlay command-overlay" /><Dialog.Content className="command-panel" onCloseAutoFocus={event => { if (useUiStore.getState().draftOpen) event.preventDefault() }}><Dialog.Title className="sr-only">Search workspace</Dialog.Title><Dialog.Description className="sr-only">Navigate pages, search API records, or run an interface action.</Dialog.Description><div className="command-input"><Search size={20} /><input autoFocus role="combobox" aria-label="Search pages and records" aria-expanded="true" aria-controls="command-results" aria-activedescendant={items.length ? `command-option-${selected}` : undefined} value={search} placeholder="Search pages, agents, investigations…" onChange={event => { setSearch(event.target.value); setActive(0) }} onKeyDown={event => {
    if (event.key === 'ArrowDown') { event.preventDefault(); setActive((selected + 1) % Math.max(items.length, 1)) }
    if (event.key === 'ArrowUp') { event.preventDefault(); setActive((selected - 1 + items.length) % Math.max(items.length, 1)) }
    if (event.key === 'Enter' && items.length) { event.preventDefault(); choose(selected) }
  }} /><Dialog.Close aria-label="Close search"><X size={17} /></Dialog.Close></div><div className="command-list" id="command-results" role="listbox" aria-label="Search results">{items.length ? items.map((item, index) => <button id={`command-option-${index}`} role="option" aria-selected={index === selected} key={item.id} tabIndex={-1} onMouseMove={() => setActive(index)} onClick={() => choose(index)}><item.icon size={16} /><span>{item.label}</span><small>{item.detail}</small></button>) : <div className="command-empty">No matching pages or loaded records.</div>}</div>{needle && <p className="command-source-note">{queries.some(query => query.isError) ? 'Some record sources are unavailable. Page navigation remains available.' : queries.some(query => query.isPending) ? 'Searching the local API…' : 'Search covers the 100 most recent records per source.'}</p>}<div className="command-footer"><span><kbd>↑</kbd><kbd>↓</kbd> Navigate <kbd>↵</kbd> Open</span><span><kbd>esc</kbd> Close</span></div></Dialog.Content></Dialog.Portal></Dialog.Root>
}
