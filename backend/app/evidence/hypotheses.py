"""Exact finite compound hypotheses and deterministic minimax partitions. No priors."""
from collections import Counter
from itertools import product


class HypothesisSpace:
    def __init__(self, facts, requirements, max_variables=18):
        self.keys = sorted(set(requirements))
        self.fixed = {}
        self.variables = []
        for key in self.keys:
            state = facts[key]['state']
            if state in {'SUPPORTED','CONTRADICTED'}: self.fixed[key] = state == 'SUPPORTED'
            else: self.variables.append(key)
        self.exact = len(self.variables) <= max_variables
        self.assignments = []
        self.constraints = []
        for key in self.keys:
            kind, subject = key.split('|',1)
            implied = {'IN_TRANSIT':'CARRIER_POSSESSION_CONFIRMED','RETURN_RECEIVED':'RETURN_INITIATED','SPLIT_SHIPMENT':'PARCEL_MAPPED'}.get(kind)
            if implied and (target := f'{implied}|{subject}') in self.keys:
                self.constraints.append((key,target))
        if self.exact:
            for values in product((False,True), repeat=len(self.variables)):
                assignment = self.fixed | dict(zip(self.variables,values,strict=True))
                if all(not assignment[a] or assignment[b] for a,b in self.constraints): self.assignments.append(assignment)

    def score(self, fact_keys):
        if not self.exact: return None, []
        measured = sorted(set(fact_keys) & set(self.variables))
        partitions = Counter(tuple(h[key] for key in measured) for h in self.assignments)
        outcomes = [{'answer':dict(zip(measured,answer,strict=True)), 'compatible_hypotheses':count,'coverage':'complete'} for answer,count in sorted(partitions.items())]
        if not measured: return len(self.assignments),[]
        # Every nonempty partial informative answer constrains at least one
        # measured atom. Adding further constraints cannot enlarge its compatible
        # set, so the exact worst case over ALL partial answers is attained by
        # one of these singleton support/opposition signatures. No 3**n scan is
        # needed, and missing fields are never interpreted as false.
        partial=[]
        for key in measured:
            for value in (False,True):
                count=sum(h[key]==value for h in self.assignments)
                if count: partial.append({'answer':{key:value},'compatible_hypotheses':count,'coverage':'partial; omitted facts remain UNKNOWN'})
        return max((outcome['compatible_hypotheses'] for outcome in partial),default=0),outcomes+partial

    def public(self):
        return {'representation':'compatible compound Boolean assignments with explicit implications', 'exact':self.exact, 'count':len(self.assignments) if self.exact else None, 'variables':self.variables, 'fixed':self.fixed, 'constraints':[{'if':a,'then':b} for a,b in self.constraints], 'examples':self.assignments[:12], 'examples_truncated':len(self.assignments)>12, 'conflicting_facts_keep_both_interpretations':True, 'probabilities':None, 'limitation':None if self.exact else 'Exact minimax disabled above 18 unresolved variables; use field cost and recorded reliability.'}
