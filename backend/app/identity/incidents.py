"""Attribute identity incidents only to an independently authenticated origin."""
from sqlalchemy import select

from app.core.errors import PolicyError
from app.database.models import AuditEvent, ReputationEvent
from app.identity.keys import verify_envelope


def record_incident(session,origin,rejected,error,case_id):
    session.info['trace_case_id']=case_id
    actor,identity=verify_envelope(session,origin.envelope,origin.signature)
    if error.code!='identity_binding' or str(rejected.envelope.sender_identity_id)!=identity.id or str(rejected.envelope.sender_id)==actor.id:
        raise PolicyError('incident_attribution','No independently attributable identity-binding incident was established.')
    key=str(rejected.envelope.message_id)
    old=session.scalar(select(AuditEvent).where(AuditEvent.event_type=='identity.incident',AuditEvent.criterion==key))
    if old: return old.details
    details={'actor_id':actor.id,'authenticated_origin_identity':identity.id,'claimed_agent_id':str(rejected.envelope.sender_id),
             'decision':error.code,'criterion':error.criterion,'case_id':case_id,'message_id':key,
             'consequence':'One authenticated identity-integrity incident. Competence Beta evidence is unchanged; the claimed identity is not penalised.'}
    session.add(AuditEvent(agent_id=actor.id,event_type='identity.incident',criterion=key,details=details))
    session.add(ReputationEvent(agent_id=actor.id,criterion=f'Identity integrity incident {key}; independently authenticated fixture origin. Separate from professional competence.',delta=-1))
    session.commit()
    return details
