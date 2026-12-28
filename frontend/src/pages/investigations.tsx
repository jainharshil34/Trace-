import { FilePenLine } from 'lucide-react'
import { useUiStore } from '@/stores/ui'
import { PageHeading } from '@/components/page-heading'
import { Button } from '@/components/ui/button'
import { InvestigationsTable } from '@/components/investigations-table'
import { OperationalInvestigation } from '@/components/operational-investigation'
import { Link } from 'react-router-dom'

export function InvestigationsPage() {
  const setDraftOpen = useUiStore(state => state.setDraftOpen)
  return <><PageHeading eyebrow="MAIN / INVESTIGATIONS" title="Investigations" description="Shared objectives, source evidence and independently accountable work." actions={<Button variant="outline" onClick={() => setDraftOpen(true)}><FilePenLine size={15} />Prepare local draft</Button>} /><div className="sandbox-entry"><Link to="/sandbox">What would change this answer? <span>Open the counterfactual evidence lab →</span></Link></div><OperationalInvestigation /><InvestigationsTable full /></>
}
