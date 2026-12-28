import { ActivityStream } from '@/components/activity-stream'
import { PageHeading } from '@/components/page-heading'
import { Badge } from '@/components/ui/badge'

export function HistoryPage() {
  return <><PageHeading eyebrow="INTELLIGENCE / HISTORY" title="Collaboration History" description="Inspect source record activity. Open an investigation for its participants and latest activity." actions={<Badge>Recorded creations only</Badge>} /><ActivityStream full /></>
}
