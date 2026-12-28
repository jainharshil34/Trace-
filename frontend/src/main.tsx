import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MotionConfig } from 'motion/react'
import { TooltipProvider } from '@/components/ui/tooltip'
import { ErrorBoundary } from '@/components/error-boundary'
import { Toasts } from '@/components/toasts'
import App from './App'
import '@fontsource-variable/geist'
import '@fontsource-variable/geist-mono'
import './styles/console.css'
import './styles/registry.css'

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 10000 } } })

createRoot(document.getElementById('root')!).render(
  <StrictMode><ErrorBoundary><QueryClientProvider client={queryClient}><BrowserRouter><MotionConfig reducedMotion="user"><TooltipProvider delayDuration={300}><App /><Toasts /></TooltipProvider></MotionConfig></BrowserRouter></QueryClientProvider></ErrorBoundary></StrictMode>,
)
