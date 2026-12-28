"""Authenticated synthetic endorsements, deliberately separate from competence."""
from sqlalchemy import select

from app.agents.registry import find_agent, require_permission
from app.core.errors import PolicyError
from app.database.models import AuditEvent
from app.identity.keys import verify_envelope


class TestReviewService:
    def submit(self, session, packet, *, case_id):
        session.info['trace_case_id']=case_id
        reviewer,identity=verify_envelope(session,packet.envelope,packet.signature)
        require_permission(reviewer,'message.send','network')
        target=find_agent(session,str(packet.envelope.recipient_id))
        if not reviewer.public_id.startswith('trace:agent:fixture-') or not reviewer.organization.synthetic:
            raise PolicyError('test_reviewer_required','This review service accepts registered fictional fixture reviewers only.')
        if reviewer.id==target.id: raise PolicyError('self_review','A reviewer cannot endorse itself.')
        if packet.envelope.scope!='network' or packet.envelope.action!='clarification.respond': raise PolicyError('review_binding','Test endorsements require a signed network comment.')
        reference=packet.envelope.content.references
        if len(reference)!=1 or reference[0] not in {c.slug for c in target.capabilities}: raise PolicyError('review_capability','Endorsement must name a declared target capability.')
        key=str(packet.envelope.message_id)
        old=session.scalar(select(AuditEvent).where(AuditEvent.event_type=='professional.endorsement',AuditEvent.criterion==key))
        if old: return old.details | {'duplicate':True}
        details={'reviewer_id':reviewer.id,'reviewer':reviewer.display_name,'identity_id':identity.id,'target_id':target.id,'capability':reference[0],
                 'comment':packet.envelope.content.summary,'classification':'professional endorsement; not verified competence','case_id':case_id,'message_id':key}
        session.add(AuditEvent(agent_id=reviewer.id,event_type='professional.endorsement',criterion=key,details=details))
        session.commit()
        return details | {'duplicate':False}
