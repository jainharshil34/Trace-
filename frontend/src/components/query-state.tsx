import { AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'

export function Skeleton({ className = '' }: { className?: string }) { return <span aria-hidden="true" className={`skeleton ${className}`} /> }
export function LoadingState() {
  return <div className="query-state" role="status"><span className="sr-only">Loading workspace records</span><Skeleton className="skeleton-heading" /><Skeleton /><Skeleton /><Skeleton className="skeleton-short" /></div>
}
export function ErrorState({ error, retry }: { error: Error; retry: () => void }) {
  return <div className="error-state" role="alert"><AlertCircle size={18} /><div><strong>Workspace unavailable</strong><p>{error.message}</p></div><Button variant="outline" size="sm" onClick={retry}>Retry</Button></div>
}
