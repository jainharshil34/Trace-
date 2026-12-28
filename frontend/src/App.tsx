import { lazy, Suspense } from 'react'
import { Route, Routes, Navigate, Link } from 'react-router-dom'
import { AppShell } from '@/components/console-shell'
import { LoadingState } from '@/components/query-state'
import { SimulationLab } from '@/features/simulations/simulations'

const OverviewPage = lazy(() => import('@/pages/workspace-overview').then(module => ({ default: module.OverviewPage })))
const NetworkPage = lazy(() => import('@/pages/network').then(module => ({ default: module.NetworkPage })))
const SettingsPage = lazy(() => import('@/pages/settings').then(module => ({ default: module.SettingsPage })))
const InvestigationsPage = lazy(() => import('@/pages/investigations').then(module => ({ default: module.InvestigationsPage })))
const EvidencePage = lazy(() => import('@/pages/evidence').then(module => ({ default: module.EvidencePage })))
const HistoryPage = lazy(() => import('@/pages/history').then(module => ({ default: module.HistoryPage })))
const DocumentationPage = lazy(() => import('@/pages/documentation').then(module => ({ default: module.DocumentationPage })))
const AgentDirectoryPage = lazy(() => import('@/pages/agent-directory').then(module => ({ default: module.AgentDirectoryPage })))
const TrustIntelligencePage = lazy(() => import('@/pages/trust-intelligence').then(module => ({ default: module.TrustIntelligencePage })))
const CounterfactualPage = lazy(() => import('@/pages/counterfactual').then(module => ({ default: module.CounterfactualPage })))

export default function App() {
  return <Suspense fallback={<LoadingState />}><Routes><Route element={<AppShell />}>
    <Route index element={<Navigate to="/overview" replace />} />
    <Route path="overview" element={<OverviewPage />} />
    <Route path="network" element={<NetworkPage />} />
    <Route path="agents" element={<AgentDirectoryPage />} />
    <Route path="investigations" element={<InvestigationsPage />} />
    <Route path="investigations/:caseId/sandbox" element={<CounterfactualPage />} />
    <Route path="sandbox" element={<CounterfactualPage />} />
    <Route path="evidence" element={<EvidencePage />} />
    <Route path="trust" element={<TrustIntelligencePage />} />
    <Route path="simulations" element={<SimulationLab />} />
    <Route path="settings" element={<SettingsPage />} />
    <Route path="history" element={<HistoryPage />} />
    <Route path="docs" element={<DocumentationPage />} />
    <Route path="*" element={<div className="not-found"><h1>Page not found</h1><p>This route does not exist in the workspace.</p><Link to="/overview">Return to overview</Link></div>} />
  </Route></Routes></Suspense>
}
