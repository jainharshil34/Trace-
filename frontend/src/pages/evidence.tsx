import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Fingerprint, GitBranch, List } from 'lucide-react'
import { PageHeading } from '@/components/page-heading'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { NetworkCanvas } from '@/features/network/network-canvas'
import { CollectionPage } from '@/pages/collection'
import { evidence } from '@/features/evidence/evidence'

export function EvidencePage() {
  const [params] = useSearchParams()
  const [view, setView] = useState(params.has('record') ? 'records' : 'graph')
  useEffect(() => { if (params.has('record')) setView('records') }, [params])
  return <><PageHeading eyebrow="INTELLIGENCE / EVIDENCE" title="Evidence Graph" description="Trace recorded relationships without confusing observations, claims and conclusions." actions={<div className="segmented-control" aria-label="Evidence view"><button aria-pressed={view === 'graph'} className={view === 'graph' ? 'selected' : ''} onClick={() => setView('graph')}><GitBranch size={14} />Graph</button><button aria-pressed={view === 'records'} className={view === 'records' ? 'selected' : ''} onClick={() => setView('records')}><List size={14} />Records</button></div>} />{view === 'graph' ? <Card><CardHeader><div className="panel-heading"><GitBranch size={16} /><CardTitle>Recorded evidence relationships</CardTitle></div><Badge>Explicit references</Badge></CardHeader><NetworkCanvas variant="evidence" /><div className="panel-footer"><span>Edges represent investigation references, not factual validation.</span></div></Card> : <CollectionPage config={evidence} icon={Fingerprint} embedded />}</>
}
