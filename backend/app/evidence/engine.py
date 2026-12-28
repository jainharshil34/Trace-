"""Four-valued facts, declarative derivations and original-provenance dependency graph."""
import json

import networkx as nx

from app.evidence.rules import PARCEL_FACTS, RULE_BY_ID, RULES, Fact
from app.evidence.rules import FactKind as F
from app.sources.tools import TOOLS


def fact_key(kind, subject):
    return f'{kind}|{subject}'


def logical_state(support, opposition):
    return 'CONFLICTING' if support and opposition else 'SUPPORTED' if support else 'CONTRADICTED' if opposition else 'UNKNOWN'


def objective_facts(objective):
    """Interpret an objective into facts only; retrieval is selected by backward rules."""
    text = objective.lower()
    goals = set()
    if any(w in text for w in ('split','separate parcel')): goals.update((F.PARCEL_MAPPED,F.SPLIT_SHIPMENT))
    if any(w in text for w in ('packed','packing')): goals.update((F.PACKED,F.PARCEL_MAPPED))
    if any(w in text for w in ('ordered','order lines','order quantities')): goals.add(F.ORDERED)
    if any(w in text for w in ('possession','acceptance')): goals.update((F.CARRIER_POSSESSION_CONFIRMED,F.PARCEL_MAPPED))
    if 'transit' in text: goals.update((F.IN_TRANSIT,F.CARRIER_POSSESSION_CONFIRMED,F.PARCEL_MAPPED))
    if any(w in text for w in ('return','refund','reverse')): goals.update((F.ORDERED,F.RETURN_INITIATED,F.RETURN_RECEIVED))
    if any(w in text for w in ('wrong','sku','mapping','catalog','product identification')): goals.update((F.ORDERED,F.PRODUCT_IDENTIFIED,F.PACKED,F.PARCEL_MAPPED))
    if any(w in text for w in ('tracking','late','delay','delivery','delivered')) or ('carrier' in text and not any(w in text for w in ('possession','acceptance','transit'))): goals.update((F.PARCEL_MAPPED,F.CARRIER_POSSESSION_CONFIRMED,F.IN_TRANSIT,F.DELIVERY_RECORDED))
    if any(w in text for w in ('missing','received only','received keyboard','item','discrepancy')) or not goals:
        goals.update((F.ORDERED,F.PACKED,F.PARCEL_MAPPED,F.SPLIT_SHIPMENT,F.CARRIER_POSSESSION_CONFIRMED,F.DELIVERY_RECORDED,F.CONTENTS_DISPUTED))
    if any(w in text for w in ('dispatch','handoff','hand-over','handover')): goals.add(F.DISPATCH_RECORDED)
    return sorted(goals)


class EvidenceEngine:
    def __init__(self, state, agent_labels=None, *, include_complaint=True):
        self.state = state
        self.order = state['order_id']
        self.facts = {}
        self.graph = nx.MultiDiGraph()
        self.observations = []
        self.invalid_observations = []
        self.parcels = set()
        self.parcel_owners = {}
        self.manifests = {}
        self.order_lines = {}
        self.agents = agent_labels or {}
        self.include_complaint = include_complaint
        self.goals = set(state.get('goal_facts') or objective_facts(state['objective']))
        self._read()
        self._derive()
        self.requirements = self._requirements()
        self._conclusions()

    def ensure(self, kind, subject):
        key = fact_key(kind,subject)
        if key not in self.facts:
            self.facts[key] = Fact(id=key,kind=kind,subject=subject).model_dump(mode='json')
            self.graph.add_node(key, type='FACT', label=f'{kind} · {subject}', kind=str(kind), state='UNKNOWN')
        return self.facts[key]

    def assert_fact(self, kind, subject, positive, observation, rule_id, value=None):
        rule = RULE_BY_ID[rule_id]
        origin = self.graph.nodes[observation]
        if kind not in rule.derived_claims: raise ValueError('Rule cannot derive this fact kind')
        if origin['type']=='OBSERVATION' and (origin.get('authority') not in rule.source_authority or origin.get('kind') not in rule.accepted_evidence_types): raise ValueError('Observation does not satisfy declared rule authority/type')
        if origin['type']=='FACT' and origin.get('kind') not in rule.required_premises: raise ValueError('Derived claim lacks a declared premise')
        fact = self.ensure(kind,subject)
        side = 'support' if positive else 'opposition'
        if observation not in fact[side]: fact[side].append(observation)
        if rule_id not in fact['rule_ids']: fact['rule_ids'].append(rule_id)
        if value is not None and value not in fact['values']: fact['values'].append(value)
        fact['limitations'] = sorted(set(fact['limitations']) | set(rule.limitations))
        fact['state'] = logical_state(fact['support'],fact['opposition'])
        self.graph.nodes[fact['id']]['state'] = fact['state']
        claim = f"claim:{rule_id}:{fact['id']}:{observation}"
        self.graph.add_node(claim,type='CLAIM',label=rule_id,rule=rule.model_dump(mode='json'), validated=True)
        self.graph.add_edge(claim,observation,type='DERIVED_FROM')
        self.graph.add_edge(fact['id'],claim,type='DERIVED_FROM')
        self.graph.add_edge(observation,fact['id'],type='SUPPORTS' if positive else 'CONTRADICTS')
        return fact

    def _read(self):
        # The complaint is evidence that a dispute exists, never proof of its contents.
        text = self.state['objective'].lower()
        if self.include_complaint and any(w in text for w in ('missing','wrong','dispute','received only','received keyboard')):
            original = f"customer:{self.state['case_id']}"
            self.graph.add_node(original,type='SOURCE_RECORD',label='Customer complaint',provenance={'source':'customer','text':self.state['objective']})
            obs = f'observation:{original}'
            self.graph.add_node(obs,type='OBSERVATION',label='Customer reports a dispute',data={'complaint':self.state['objective']},authority='customer',kind='complaint')
            self.graph.add_edge(obs,original,type='DERIVED_FROM')
            self.assert_fact(F.CONTENTS_DISPUTED,self.order,True,obs,'CUSTOMER_DISPUTE')
        rows = []
        for evidence in self.state.get('available_evidence',[]):
            provenance = evidence.get('provenance',{})
            definition = TOOLS.get(evidence.get('tool'))
            if evidence.get('tool')=='get_source_freshness' and provenance.get('source') in {'retailer','warehouse','logistics','catalogue','returns'}: definition=(provenance['source'],'evidence.provide','freshness')
            if not definition or provenance.get('source') != definition[0] or evidence.get('order_id') != self.order:
                self.invalid_observations.append({'evidence_id':evidence.get('evidence_id'),'reason':'Tool, source authority or order binding is invalid.'})
                continue
            if evidence.get('status') != 'ok' and evidence.get('tool')!='get_source_freshness': continue
            for row in evidence.get('records',[]):
                if row.get('scope') != provenance.get('scope') or row.get('kind') != definition[2]:
                    self.invalid_observations.append({'record_id':row.get('record_id'),'reason':'Record kind or owner scope does not match the adapter.'})
                    continue
                original = f"source:{provenance['source']}:{row['scope']}:{row['record_id']}"
                obs = f"observation:{evidence['evidence_id']}:{row['record_id']}"
                agent = f"agent:{evidence['agent_id']}"
                self.graph.add_node(agent,type='AGENT',label=self.agents.get(evidence['agent_id'],evidence['agent_id']),agent_id=evidence['agent_id'])
                self.graph.add_node(original,type='SOURCE_RECORD',label=f"{row['kind']} · {row['record_id']}",provenance=provenance | {'record_id':row['record_id'],'observed_at':row['observed_at']},data=row['data'])
                self.graph.add_node(obs,type='OBSERVATION',label=f"{evidence['tool']} · {row['record_id']}",evidence_id=evidence['evidence_id'],record_id=row['record_id'],data=row['data'],authority=provenance['source'],kind=row['kind'],scope=row['scope'],validated=True,stale=provenance.get('stale',False))
                self.graph.add_edge(obs,original,type='DERIVED_FROM')
                self.graph.add_edge(obs,agent,type='SUBMITTED_BY')
                entry = {'id':obs,'evidence_id':evidence['evidence_id'],'source':provenance['source'],**row}
                rows.append(entry)
        # Explicit, same-authority supersession is the only way to retire a record.
        superseded = set()
        for newer in rows:
            target = newer['data'].get('supersedes_record_id')
            if not target or target==newer['record_id']: continue
            for older in rows:
                if older['record_id'] == target and older['scope'] == newer['scope'] and older['kind'] == newer['kind'] and older['source'] == newer['source'] and older['observed_at'] <= newer['observed_at'] and older['id'] != newer['id']:
                    old_subject = older['data'].get('parcel_id',older['data'].get('order_id',self.order))
                    new_subject = newer['data'].get('parcel_id',newer['data'].get('order_id',self.order))
                    if old_subject == new_subject:
                        superseded.add(older['id'])
                        self.graph.add_edge(newer['id'],older['id'],type='SUPERSEDES')
        for row in rows:
            row['superseded'] = row['id'] in superseded
            self.observations.append(row)
            self.graph.nodes[row['id']]['superseded'] = row['superseded']
            if not row['superseded']: self._interpret(row)

    def _interpret(self,row):
        data,obs = row['data'],row['id']
        kind = row['kind']
        parcel = data.get('parcel_id')
        if parcel:
            self.parcels.add(parcel)
            owners = self.parcel_owners.setdefault(parcel,{})
            if kind in {'parcel','manifest','dispatch'}: owners['warehouse'] = row['scope']
            if kind=='event': owners['logistics'] = row['scope']
            if kind=='parcel':
                if data.get('carrier_scope'): owners['logistics'] = data['carrier_scope']
                if data.get('warehouse_scope'): owners['warehouse'] = data['warehouse_scope']
        if kind == 'line' and isinstance(data.get('quantity'),int):
            subject = f"{self.order}:{data['sku']}"
            self.order_lines.setdefault(subject,[]).append(row)
            self.assert_fact(F.ORDERED,subject,data['quantity']>0,obs,'ORDER_LINES',{'sku':data['sku'],'quantity':data['quantity']})
            if data['quantity']>0: self.assert_fact(F.ORDERED,self.order,True,obs,'ORDER_LINES',{'sku':data['sku'],'quantity':data['quantity']})
        elif kind == 'product' and data.get('canonical_sku'):
            self.assert_fact(F.PRODUCT_IDENTIFIED,self.order,True,obs,'CATALOGUE_IDENTITY',data)
        elif kind == 'order' and data.get('delivery_disputed') is True:
            self.assert_fact(F.CONTENTS_DISPUTED,self.order,True,obs,'CUSTOMER_DISPUTE')
        elif kind in {'parcel','manifest'} and parcel:
            rule = 'PARCEL_REGISTER' if kind == 'parcel' else 'MANIFEST_MAPPING'
            self.assert_fact(F.PARCEL_MAPPED,self.order,True,obs,rule,parcel)
            if kind == 'manifest':
                quantities = [item.get('quantity') for item in data.get('items',[])]
                positive = any(isinstance(q,int) and q>0 for q in quantities)
                explicit_empty = data.get('warehouse_status') == 'awaiting_stock' or (bool(quantities) and all(q==0 for q in quantities))
                if positive or explicit_empty:
                    self.assert_fact(F.PACKED,parcel,positive,obs,'PACKING_MANIFEST',data['items'])
                self.manifests.setdefault(parcel,[]).append(row)
        elif kind == 'dispatch' and parcel:
            status = data.get('status')
            if status in {'handoff_claimed','dispatched','not_dispatched','cancelled'}:
                self.assert_fact(F.DISPATCH_RECORDED,parcel,status in {'handoff_claimed','dispatched'},obs,'DISPATCH_LEDGER',status)
        elif kind == 'event' and parcel:
            event = data.get('event')
            if event in {'accepted','acceptance_denied','acceptance_retracted'}:
                self.assert_fact(F.CARRIER_POSSESSION_CONFIRMED,parcel,event=='accepted',obs,'CARRIER_ACCEPTANCE',event)
            if event in {'in_transit','delayed','transit_retracted'}:
                self.assert_fact(F.IN_TRANSIT,parcel,event!='transit_retracted',obs,'CARRIER_TRANSIT',event)
            if event in {'delivered','delivery_retracted'}:
                self.assert_fact(F.DELIVERY_RECORDED,parcel,event=='delivered',obs,'CARRIER_DELIVERY',event)
            if event == 'return_to_sender': self.goals.update((F.RETURN_INITIATED,F.RETURN_RECEIVED))
        elif kind == 'return':
            status = data.get('status')
            if status in {'initiated','requested','received','not_requested'}:
                self.assert_fact(F.RETURN_INITIATED,self.order,status!='not_requested',obs,'RETURN_REQUEST',status)
            if status in {'received','not_requested'}:
                self.assert_fact(F.RETURN_RECEIVED,self.order,status=='received',obs,'RETURN_RECEIPT',status)

    def _derive(self):
        for subject,rows in self.order_lines.items():
            if len({row['data']['quantity'] for row in rows})>1:
                for row in rows: self.assert_fact(F.ORDERED,subject,False,row['id'],'ORDER_LINES')
        for parcel,rows in self.manifests.items():
            signatures = {json.dumps(row['data']['items'],sort_keys=True) for row in rows}
            if len(signatures)>1:
                for row in rows: self.assert_fact(F.PACKED,parcel,False,row['id'],'PACKING_MANIFEST')
        mapped = self.facts.get(fact_key(F.PARCEL_MAPPED,self.order))
        if mapped and len(set(mapped['values'])) >= 2:
            target = self.assert_fact(F.SPLIT_SHIPMENT,self.order,True,mapped['id'],'SPLIT_FROM_MAPPINGS')
            self.graph.add_edge(target['id'],mapped['id'],type='DEPENDS_ON')
        for rule in RULES:
            if rule.condition != 'supported_premises': continue
            for premise in rule.required_premises:
                for fact in list(self.facts.values()):
                    if fact['kind'] != premise or fact['state'] != 'SUPPORTED': continue
                    for derived in rule.derived_claims:
                        target = self.assert_fact(derived,fact['subject'],True,fact['id'],rule.rule_id)
                        self.graph.add_edge(target['id'],fact['id'],type='DEPENDS_ON')

    def _requirements(self):
        requirements = []
        for goal in sorted(self.goals):
            subjects = sorted(self.parcels) if goal in PARCEL_FACTS and self.parcels else [self.order]
            if goal==F.ORDERED and self.order_lines: subjects = sorted(self.order_lines)
            for subject in subjects: requirements.append(self.ensure(goal,subject)['id'])
        return requirements

    def _conclusions(self):
        for key in self.requirements:
            fact = self.facts[key]
            if fact['state'] != 'SUPPORTED': continue
            conclusion = f'conclusion:{key}'
            self.graph.add_node(conclusion,type='CONCLUSION',label=f"{fact['kind']} · {fact['subject']} · SUPPORTED",state='SUPPORTED',limitations=fact['limitations'])
            self.graph.add_edge(conclusion,key,type='DEPENDS_ON')
            self.graph.add_edge(key,conclusion,type='SUPPORTS')

    def public(self):
        return {'facts':list(self.facts.values()),'required_facts':self.requirements,'missing_evidence':[self.facts[k] for k in self.requirements if self.facts[k]['state'] in {'UNKNOWN','CONFLICTING'}], 'verified_records':[r for r in self.observations if not r['superseded']], 'contradictory_observations':[{'fact_id':f['id'],'support':f['support'],'opposition':f['opposition']} for f in self.facts.values() if f['state']=='CONFLICTING'], 'supported_conclusions':[self.facts[k] for k in self.requirements if self.facts[k]['state']=='SUPPORTED'], 'rejected_observations':self.invalid_observations, 'rules':[r.model_dump(mode='json') for r in RULES], 'graph':{'nodes':[{'id':key,**data} for key,data in self.graph.nodes(data=True)],'edges':[{'id':f'edge:{index}','source':a,'target':b,**data} for index,(a,b,_,data) in enumerate(self.graph.edges(keys=True,data=True))]}}
