import { useEffect } from 'react'
import { create } from 'zustand'
import { Check, Info, X } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'

interface Toast { id: number; message: string; tone: 'success' | 'info' | 'error' }
let nextId = 0
const useToasts = create<{ items: Toast[]; add: (toast: Toast) => void; dismiss: (id: number) => void }>(set => ({
  items: [], add: (toast) => set(state => ({ items: [...state.items.slice(-3), toast] })),
  dismiss: (id) => set(state => ({ items: state.items.filter(item => item.id !== id) })),
}))
export function notify(message: string, tone: Toast['tone'] = 'info') {
  useToasts.getState().add({ id: ++nextId, message, tone })
}
function ToastItem({ item }: { item: Toast }) {
  const dismiss = useToasts(state => state.dismiss)
  useEffect(() => { const timer = setTimeout(() => dismiss(item.id), 5000); return () => clearTimeout(timer) }, [dismiss, item.id])
  return <motion.div className={`toast toast-${item.tone}`} role={item.tone === 'error' ? 'alert' : 'status'} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 8 }}>
    {item.tone === 'success' ? <Check size={16} /> : <Info size={16} />}<span>{item.message}</span><button aria-label="Dismiss notification" onClick={() => dismiss(item.id)}><X size={16} /></button>
  </motion.div>
}
export function Toasts() {
  const items = useToasts(state => state.items)
  return <div className="toast-viewport" aria-label="Notifications"><AnimatePresence>{items.map(item => <ToastItem key={item.id} item={item} />)}</AnimatePresence></div>
}
