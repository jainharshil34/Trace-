"""Held-out evidence-engine replay benchmark; not an end-to-end LLM benchmark."""
import json
import random
import time
from pathlib import Path

from app.evidence.engine import EvidenceEngine

rng=random.Random(731921)
rows=[]
labels=[]
for index in range(20):
    order=f'EVAL-{index:03}'
    parcel=f'{order}-P'
    variant=rng.choice(['accepted','acceptance_denied','label_created','conflict'])
    truth={'accepted':'SUPPORTED','acceptance_denied':'CONTRADICTED','label_created':'UNKNOWN','conflict':'CONFLICTING'}[variant]
    labels.append({'case':order,'expected':truth})
    def receipt(tool,kind,source,agent,data):
        return {'tool':tool,'evidence_id':f'{order}-{agent}-{kind}','agent_id':agent,'order_id':order,'status':'ok','provenance':{'source':source,'scope':f'{source}:fixture'},'records':[{'record_id':f'{order}-{kind}-{i}','kind':kind,'scope':f'{source}:fixture','observed_at':'2026-12-20T00:00:00+00:00','data':d} for i,d in enumerate(data)]}
    events=[{'parcel_id':parcel,'event_id':f'{parcel}-1','event':'accepted' if variant=='conflict' else variant}]
    if variant=='conflict': events.append({'parcel_id':parcel,'event_id':f'{parcel}-2','event':'acceptance_denied'})
    tracking=receipt('get_tracking_events','event','logistics','transit',events)
    orderline=receipt('get_order_lines','line','retailer','orderly',[{'sku':'X','quantity':1}])
    packing=receipt('get_packing_manifest','manifest','warehouse','packcheck',[{'parcel_id':parcel,'items':[{'sku':'X','quantity':1}],'warehouse_status':'packed'}])
    for policy,evidence in [('fixed-workflow',[orderline,packing,tracking]),('contact-all-eligible',[orderline,packing,tracking,dict(packing,agent_id='stockwise',evidence_id=f'{order}-stockwise')]),('adaptive-evidence-scope',[tracking])]:
        start=time.perf_counter()
        state={'case_id':order,'order_id':order,'objective':'Confirm carrier possession','goal_facts':['CARRIER_POSSESSION_CONFIRMED'],'available_evidence':evidence}
        engine=EvidenceEngine(state)
        actual=engine.facts[f'CARRIER_POSSESSION_CONFIRMED|{parcel}']['state']
        definite=actual in {'SUPPORTED','CONTRADICTED'}
        rows.append({'case':order,'policy':policy,'correct_supported_resolution':int(definite and actual==truth),'incorrect_definite':int(definite and actual!=truth),'appropriate_unresolved':int(not definite and truth in {'UNKNOWN','CONFLICTING'}),'missed_resolvable':int(not definite and truth in {'SUPPORTED','CONTRADICTED'}),'agents_contacted':len({e['agent_id'] for e in evidence}),'fields_exchanged':sum(len(r['data']) for e in evidence for r in e['records']),'latency_seconds':time.perf_counter()-start,'actual':actual})
out=Path('../output/review');out.mkdir(parents=True,exist_ok=True)
(out/'heldout-labels.json').write_text(json.dumps(labels,indent=2))
(out/'benchmark-raw.json').write_text(json.dumps(rows,indent=2))
summary={p:{k:sum(r[k] for r in rows if r['policy']==p) for k in ['correct_supported_resolution','incorrect_definite','appropriate_unresolved','missed_resolvable','agents_contacted','fields_exchanged','latency_seconds']} for p in sorted({r['policy'] for r in rows})}
(out/'benchmark-summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
