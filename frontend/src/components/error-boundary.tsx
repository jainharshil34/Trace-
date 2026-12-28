import { Component, type ErrorInfo, type ReactNode } from 'react'
import { AlertTriangle } from 'lucide-react'
import { Button } from '@/components/ui/button'

export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch(error: Error, info: ErrorInfo) { console.error('TRACE interface error', error, info.componentStack) }
  render() {
    if (!this.state.failed) return this.props.children
    return <div className="fatal-error" role="alert"><AlertTriangle size={24} /><h1>The interface encountered an error</h1><p>Your backend data has not been changed. Reload the interface to recover.</p><Button onClick={() => window.location.reload()}>Reload interface</Button></div>
  }
}
