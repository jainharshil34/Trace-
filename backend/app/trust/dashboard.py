"""Live professional dimensions and evidence-linked relationships; no seeded scores."""
from collections import defaultdict

from sqlalchemy import select

from app.agents.registry import permitted
from app.database.models import Agent, AgentCapability, utc_now
from app.trust.models import (
    ProfessionalEvent,
    ProfessionalRelationship,
    ProfessionalWork,
)
from app.trust.professional import capability_posterior


def dashboard(session):
    agents=list(session.scalars(select(Agent).order_by(Agent.public_id)))
    by_id={a.id:a for a in agents}
    caps={c.id:c for c in session.scalars(select(AgentCapability))}
    works=list(session.scalars(select(ProfessionalWork).order_by(ProfessionalWork.created_at.desc(),ProfessionalWork.id)))
    events=list(session.scalars(select(ProfessionalEvent).order_by(ProfessionalEvent.created_at.desc(),ProfessionalEvent.id)))
    work_by_id={w.id:w for w in works}
    capabilities=[]
    for agent in agents:
        active=next((i for i in agent.identities if i.revoked_at is None and i.expires_at>utc_now()),None)
        for cap in sorted(agent.capabilities,key=lambda c:c.slug):
            stats=capability_posterior(session,agent.id,cap.id)
            relevant=[w for w in works if w.agent_id==agent.id and w.capability_id==cap.id]
            capabilities.append({'agent_id':agent.id,'agent_name':agent.display_name,'public_id':agent.public_id,'owner':agent.organization.name,'capability_id':cap.id,'capability':cap.slug,'name':cap.name,'reliability':stats,'identity':{'status':'ACTIVE' if active else 'INACTIVE','identity_id':active.id if active else None,'algorithm':active.algorithm if active else None},'authority':{'scopes':agent.operational_scope,'allowed_actions':sorted({p.action for p in agent.permissions if p.effect=='allow' and permitted(agent,p.action,p.scope)})},'competence':{'status':'DEMONSTRATED' if stats['successes'] else 'NOT_DEMONSTRATED','verified_successes':stats['successes'],'scope':'Only the assessed capability and bounded source/claim task.'},'experience':{'verified_work':stats['evidence_volume'],'pending_work':sum(w.status=='pending' for w in relevant),'neutral_work':sum(w.status=='neutral' for w in relevant),'unsupported_reviews':sum(w.status=='unsupported' for w in relevant)},'information_usefulness':{'record_count':sum(w.usefulness.get('verified_record_count',0) for w in relevant),'fact_references':sorted({ref for w in relevant for ref in w.usefulness.get('fact_references',[])}),'policy':'Information contribution is separate from competence and source truth.'}})
    history=[]
    for event in events:
        work=work_by_id[event.work_id]
        history.append({'id':event.id,'work_id':work.id,'agent_id':work.agent_id,'agent_name':by_id[work.agent_id].display_name,'capability':caps[work.capability_id].slug,'case_id':work.investigation_id,'requester_id':work.requester_id,'outcome':event.status,'credited':event.credited,'criterion':event.criterion,'before':event.before,'after':event.after,'evidence_ids':event.evidence_ids,'created_at':event.created_at.isoformat()})
    relationships=[]
    for relation in session.scalars(select(ProfessionalRelationship).order_by(ProfessionalRelationship.last_interaction.desc())):
        outcomes=[e for e in history if e['requester_id']==relation.requester_id and e['agent_id']==relation.contributor_id and e['capability']==relation.capability_slug and e['credited']]
        relationships.append({'id':relation.id,'requester_id':relation.requester_id,'requester':by_id[relation.requester_id].display_name,'contributor_id':relation.contributor_id,'contributor':by_id[relation.contributor_id].display_name,'capability':relation.capability_slug,'verified_collaboration_count':relation.successes+relation.failures,'successes':relation.successes,'failures':relation.failures,'last_interaction':relation.last_interaction.isoformat(),'evidence_ids':relation.evidence_ids,'previous_outcomes':outcomes})
    source_groups=defaultdict(dict)
    for work in works:
        for observation in work.source_quality: source_groups[observation['scope']][observation['evidence_id']]=observation
    indicators=[]
    for scope,observations in sorted(source_groups.items()):
        values=list(observations.values())
        indicators.append({'scope':scope,'observations':len(values),'available':sum(o['status']=='ok' for o in values),'missing':sum(o['status']=='missing' for o in values),'unavailable':sum(o['status']=='unavailable' for o in values),'stale':sum(bool(o['stale']) for o in values),'contradictory':sum(bool(o['conflicting_facts']) for o in values),'evidence_ids':sorted(observations),'source_truth_quality':'UNPROVEN','explanation':'Observed source availability, freshness and conflicts; these indicators are not an independently verified source-accuracy probability.'})
    return {'dimensions':{'identity':'Who signed; independent of competence.','authority':'What the owner may access; never granted by reputation.','competence':'Capability-specific correct work backed by evidence.','reliability':'Beta posterior over verified successes and failures in that capability.','experience':'Volume and history of assessed accepted work.','information_usefulness':'Recorded information and supported fact references, not correctness credit.','source_quality':'Availability, freshness and contradictory records; independent truth accuracy remains unproven.'},'capabilities':capabilities,'history':history,'verified_timeline':[e for e in history if e['credited']],'relationships':relationships,'source_reliability_indicators':indicators,'pending_work':[{'id':w.id,'agent_name':by_id[w.agent_id].display_name,'capability':caps[w.capability_id].slug,'case_id':w.investigation_id,'criterion':w.criterion,'evidence_ids':w.evidence_ids} for w in works if w.status=='pending'],'evidence_volume':sum(c['reliability']['evidence_volume'] for c in capabilities),'policy':'Beta(1,1) is a labelled prior. UNPROVEN capabilities show no measured score. Memory and relationships never override current verified evidence or permissions.'}
