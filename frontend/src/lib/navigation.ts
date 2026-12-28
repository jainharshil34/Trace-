import { Activity, BookOpen, FlaskConical, FolderSearch, GitBranch, LayoutDashboard, Network, Settings2, ShieldCheck, Users } from 'lucide-react'

export const navigationGroups = [
  { label: 'MAIN', items: [
    { path: '/overview', label: 'Overview', icon: LayoutDashboard },
    { path: '/network', label: 'Agent Network', icon: Network },
    { path: '/agents', label: 'Agent Directory', icon: Users },
    { path: '/investigations', label: 'Investigations', icon: FolderSearch },
  ] },
  { label: 'INTELLIGENCE', items: [
    { path: '/evidence', label: 'Evidence Graph', icon: GitBranch },
    { path: '/trust', label: 'Trust & Reputation', icon: ShieldCheck },
    { path: '/history', label: 'Collaboration History', icon: Activity },
  ] },
  { label: 'TESTING', items: [{ path: '/simulations', label: 'Simulation Lab', icon: FlaskConical }] },
  { label: 'SYSTEM', items: [
    { path: '/settings', label: 'Settings', icon: Settings2 },
    { path: '/docs', label: 'Documentation', icon: BookOpen },
  ] },
]
export const navigation = navigationGroups.flatMap(group => group.items.map(item => ({ ...item, group: group.label })))
