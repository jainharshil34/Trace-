import { Link } from 'react-router-dom'
import { Users } from 'lucide-react'
import { PageHeading } from '@/components/page-heading'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { NetworkCanvas } from '@/features/network/network-canvas'

export function NetworkPage() {
  return <><PageHeading eyebrow="MAIN / NETWORK" title="Agent Network" description="Explore independently owned agents, verified history and authenticated requests." actions={<Button variant="outline" asChild><Link to="/agents"><Users size={16} />Agent directory</Link></Button>} /><Card><CardHeader><div><CardTitle>Network topology</CardTitle><p className="muted">Organisations group their agents. Select a node to inspect its profile.</p></div><Badge>Persistent registry</Badge></CardHeader><NetworkCanvas /><div className="panel-footer"><span><span className="legend-line" />Verified collaboration</span><span><span className="legend-line request-legend" />Authenticated request</span><span>No inferred relationships</span></div></Card></>
}
