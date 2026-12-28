"""Read-only counterfactual branches over a frozen, already accepted case snapshot.

Incremental evaluation invalidates source-connected extraction components. A
separate full EvidenceEngine is the comparison oracle, never the incremental
implementation. Neither path invokes tools, a model, a broker or a save method.
"""
import copy
import hashlib
import itertools
import json
from collections import defaultdict

import networkx as nx

from app.core.errors import PolicyError
from app.discovery.planner import plan
from app.evidence.engine import EvidenceEngine, logical_state

PATH_LIMIT = 256


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def original_id(evidence, row):
    # Re-reading a record, or duplicating the same carrier event, is one original
    # observation. Keep all actual source record references in the catalogue.
    data = row['data']
    key = f"event:{data['parcel_id']}:{data['event_id']}" if row['kind'] == 'event' and data.get('event_id') else row['record_id']
    return f"source:{evidence['provenance']['source']}:{row['scope']}:{key}"


def filtered(state, withdrawn):
    branch = copy.deepcopy(state)
    for evidence in branch['available_evidence']:
        evidence['records'] = [r for r in evidence['records'] if original_id(evidence, r) not in withdrawn]
    return branch


def normalised_facts(engine):
    """Order-independent semantic equality, including provenance and limitations."""
    return {key: {k: sorted(json.dumps(x, sort_keys=True) for x in value) if isinstance(value, list) else value
                  for k, value in fact.items()} for key, fact in engine.facts.items()}


class SandboxBranch:
    def __init__(self, state):
        if state.get('status') != 'completed' or not state.get('order_id'):
            raise PolicyError('sandbox_requires_completed', 'Open a completed source-backed operational investigation.', 409)
        self.state = copy.deepcopy(state)
        self.snapshot = digest(state)
        self.original = EvidenceEngine(self.state)
        self.units = {}
        self.observation_units = {}
        self.complaint_id = f"observation:customer:{self.state['case_id']}"
        self.components = {}
        self.cache = {}
        self._compile()
        self.fact_universe = {key: (f['kind'], f['subject']) for key, f in self.original.facts.items()}
        self.requirements = list(self.original.requirements)
        self.item_targets = self._item_targets()

    def _compile(self):
        connected = nx.Graph()
        groups = defaultdict(list)
        for evidence in self.state['available_evidence']:
            for row in evidence['records']:
                obs = f"observation:{evidence['evidence_id']}:{row['record_id']}"
                if obs not in self.original.graph: continue
                unit = original_id(evidence, row)
                self.observation_units[obs] = unit
                data = row['data']
                info = self.units.setdefault(unit, {
                    'id': unit, 'kind': row['kind'], 'source': evidence['provenance']['source'],
                    'scope': row['scope'], 'data': data, 'record_ids': [], 'evidence_ids': [],
                    'observation_ids': [], 'tools': [], 'observed_at': row['observed_at'],
                    'provenance': evidence['provenance'], 'label': self._label(row), 'references': [],
                })
                reference = {'record_id': row['record_id'], 'evidence_id': evidence['evidence_id'], 'tool': evidence['tool'], 'observed_at': row['observed_at'], 'provenance': evidence['provenance'], 'data': data}
                if reference not in info['references']: info['references'].append(reference)
                for field, value in [('record_ids', row['record_id']), ('evidence_ids', evidence['evidence_id']), ('observation_ids', obs), ('tools', evidence['tool'])]:
                    if value not in info[field]: info[field].append(value)
                # All potentially interacting records are in the same component:
                # quantity conflicts per SKU, manifests per parcel, carrier
                # positives/retractions per parcel, and return status per order.
                subject = data.get('parcel_id') or (data.get('sku') if row['kind'] == 'line' else self.state['order_id'])
                group = (row['kind'], subject)
                groups[group].append(unit)
                connected.add_node(unit)
        if self.complaint_id in self.original.graph:
            self.observation_units[self.complaint_id] = self.complaint_id
            self.units[self.complaint_id] = {'id': self.complaint_id, 'kind': 'complaint', 'source': 'customer', 'scope': self.state['case_id'],
                                           'data': {'complaint': self.state['objective']}, 'record_ids': [f"customer:{self.state['case_id']}"],
                                           'evidence_ids': [], 'observation_ids': [self.complaint_id], 'tools': [], 'observed_at': None,
                                           'provenance': {'source': 'customer', 'case_id': self.state['case_id']}, 'label': 'Original customer complaint', 'references': []}
            connected.add_node(self.complaint_id)
        for units in groups.values():
            for unit in units[1:]: connected.add_edge(units[0], unit)
        # A superseding observation can reactivate an older one on withdrawal.
        # Invalidate them together even across otherwise independent groups.
        for a, b, edge in self.original.graph.edges(data=True):
            if edge['type'] == 'SUPERSEDES' and a in self.observation_units and b in self.observation_units:
                connected.add_edge(self.observation_units[a], self.observation_units[b])
        for index, units in enumerate(nx.connected_components(connected)):
            self.components[index] = frozenset(units)

    @staticmethod
    def _label(row):
        data = row['data']
        if row['kind'] == 'manifest':
            items = ', '.join(f"{i['sku']} × {i.get('quantity', '?')}" for i in data.get('items', [])) or 'no listed items'
            return f"Packing / product-to-parcel mapping · {data['parcel_id']} · {items}"
        if row['kind'] == 'event': return f"{data.get('event')} · {data.get('parcel_id')}"
        if row['kind'] == 'line': return f"Order line · {data.get('product', data.get('sku'))} · {data.get('sku')}"
        return f"{row['kind']} · {data.get('parcel_id', row['record_id'])}"

    def _item_targets(self):
        names = {}
        for row in self.original.observations:
            if row['kind'] == 'line': names[row['data']['sku']] = row['data'].get('product', row['data']['sku'])
        targets = {}
        for row in self.original.observations:
            if row['kind'] != 'manifest': continue
            for item in row['data'].get('items', []):
                sku, parcel = item.get('sku'), row['data']['parcel_id']
                if not sku: continue
                key = f"ITEM_PARCEL_MAPPED|{self.state['order_id']}:{sku}@{parcel}"
                targets[key] = {'sku': sku, 'parcel': parcel, 'product': names.get(sku, sku)}
        return targets

    def freeze_universe(self, engine):
        # Removing the last parcel must not invent a new order-as-parcel goal.
        for key in list(engine.facts):
            fact = engine.facts[key]
            if key not in self.fact_universe and not (fact['support'] or fact['opposition']):
                del engine.facts[key]
                if key in engine.graph: engine.graph.remove_node(key)
        for kind, subject in self.fact_universe.values(): engine.ensure(kind, subject)
        engine.requirements = list(self.requirements)
        engine.graph.remove_nodes_from([n for n, d in engine.graph.nodes(data=True) if d['type'] == 'CONCLUSION'])
        engine._conclusions()
        return engine

    def incremental(self, withdrawn):
        result = EvidenceEngine(filtered(self.state, set(self.units)), include_complaint=False)
        result.goals = set(self.original.goals)
        recomputed = []
        reused = []
        for index, units in self.components.items():
            key = (index, frozenset(withdrawn & units))
            if key not in self.cache:
                local = filtered(self.state, set(self.units) - (units - withdrawn))
                local['goal_facts'] = self.state.get('goal_facts', [])
                self.cache[key] = EvidenceEngine(local, include_complaint=self.complaint_id in units and self.complaint_id not in withdrawn)
                recomputed.append(index)
            else:
                reused.append(index)
            component = self.cache[key]
            graph = component.graph.copy()
            graph.remove_nodes_from([n for n, d in graph.nodes(data=True) if d['type'] == 'CONCLUSION' or (d['type'] == 'FACT' and d.get('kind') == 'SPLIT_SHIPMENT')])
            result.graph = nx.compose(result.graph, graph)
            for fact in component.facts.values():
                if fact['kind'] == 'SPLIT_SHIPMENT' or not (fact['support'] or fact['opposition']): continue
                target = result.ensure(fact['kind'], fact['subject'])
                for field in ('support', 'opposition', 'values', 'rule_ids', 'limitations'):
                    for value in fact[field]:
                        if value not in target[field]: target[field].append(value)
                target['state'] = logical_state(target['support'], target['opposition'])
                result.graph.nodes[target['id']]['state'] = target['state']
            result.observations.extend(component.observations)
            result.invalid_observations.extend(component.invalid_observations)
            result.parcels.update(component.parcels)
            for parcel, owners in component.parcel_owners.items(): result.parcel_owners.setdefault(parcel, {}).update(owners)
            for parcel, rows in component.manifests.items(): result.manifests.setdefault(parcel, []).extend(rows)
            for subject, rows in component.order_lines.items(): result.order_lines.setdefault(subject, []).extend(rows)
        # Recalculate the cheap cross-component derived layer after merging.
        result._derive()
        self.freeze_universe(result)
        return result, {'components_recomputed': recomputed, 'components_reused': reused, 'total_components': len(self.components),
                        'method': 'Source-connected component invalidation, followed by cross-component derivation. Baseline compilation and the separate full validation oracle are excluded from these counts; this is not a speed benchmark.'}

    def full(self, withdrawn):
        return self.freeze_universe(EvidenceEngine(filtered(self.state, withdrawn), include_complaint=self.complaint_id not in withdrawn))

    def project(self, engine):
        """Positive proof certificates, with four-state validity computed separately."""
        memo = {}
        bounded = set()

        def minimal(paths, key):
            unique = set(paths)
            ordered = sorted(unique, key=lambda p: (len(p), sorted(p)))
            answer = []
            for path in ordered:
                if not any(other <= path for other in answer): answer.append(path)
                if len(answer) > PATH_LIMIT:
                    bounded.add(key)
                    return []  # No silently truncated 'minimal' answer.
            return answer

        def proof(key, visiting=frozenset()):
            if key in memo: return memo[key]
            if key in visiting: return []
            fact = engine.facts.get(key)
            if not fact or fact['state'] != 'SUPPORTED': return []
            paths = []
            if fact['kind'] == 'SPLIT_SHIPMENT':
                mappings = defaultdict(set)
                for obs in engine.facts.get(f"PARCEL_MAPPED|{self.state['order_id']}", {}).get('support', []):
                    node = engine.graph.nodes[obs]
                    if node.get('data', {}).get('parcel_id') and obs in self.observation_units:
                        mappings[node['data']['parcel_id']].add(self.observation_units[obs])
                for left, right in itertools.combinations(sorted(mappings), 2):
                    paths.extend(frozenset((a, b)) for a in mappings[left] for b in mappings[right])
            else:
                for ref in fact['support']:
                    if ref in self.observation_units: paths.append(frozenset((self.observation_units[ref],)))
                    elif ref.startswith('observation:customer:'): paths.append(frozenset((ref,)))
                    else:
                        paths.extend(proof(ref, visiting | {key}))
                        if ref in bounded: bounded.add(key)
            memo[key] = minimal(paths, key)
            return memo[key]

        facts = copy.deepcopy(engine.facts)
        certificates = {key: proof(key) for key in facts}
        labels = {key: f"{f['kind']} · {f['subject']}" for key, f in facts.items()}
        for key, target in self.item_targets.items():
            positive, negative = [], []
            for row in engine.observations:
                if row['superseded'] or row['kind'] != 'manifest' or row['data']['parcel_id'] != target['parcel']: continue
                for item in row['data'].get('items', []):
                    if item.get('sku') == target['sku']:
                        if item.get('quantity', 0) > 0: positive.append(row['id'])
                        elif item.get('quantity') == 0: negative.append(row['id'])
            facts[key] = {'id': key, 'kind': 'ITEM_PARCEL_MAPPED', 'subject': f"{target['sku']}@{target['parcel']}",
                          'state': logical_state(positive, negative), 'support': positive, 'opposition': negative,
                          'limitations': ['Authoritative manifest product association; does not establish physical contents or carrier acceptance.'], **target}
            labels[key] = f"{target['product']} → {target['parcel']} mapping"
            certificates[key] = minimal([frozenset((self.observation_units[r],)) for r in positive], key) if facts[key]['state'] == 'SUPPORTED' else []
            for predicate, parcel_fact in [('ITEM_PACKING_RECORDED', 'PACKED'), ('ITEM_DELIVERY_RECORDED', 'DELIVERY_RECORDED')]:
                derived = key.replace('ITEM_PARCEL_MAPPED', predicate, 1)
                premises = [f"ORDERED|{self.state['order_id']}:{target['sku']}", key, f"{parcel_fact}|{target['parcel']}"]
                supported = all(facts.get(p, {}).get('state') == 'SUPPORTED' for p in premises)
                facts[derived] = {'id': derived, 'kind': predicate, 'subject': facts[key]['subject'], 'state': 'SUPPORTED' if supported else 'UNKNOWN',
                                  'support': premises if supported else [], 'opposition': [], 'premises': premises,
                                  'limitations': ['Recorded parcel attribution requires ordered item AND product mapping AND the parcel record. Delivery never proves actual contents.'], **target}
                labels[derived] = f"{target['product']} · {'packing' if parcel_fact == 'PACKED' else 'parcel delivery'} attribution"
                paths = [frozenset()]
                for premise in premises:
                    paths = minimal([a | b for a in paths for b in certificates.get(premise, [])], derived)
                    if premise in bounded: bounded.add(derived)
                certificates[derived] = paths if supported else []
        conclusions = list(dict.fromkeys(self.requirements + [key for key in facts if key.startswith(('ITEM_PARCEL_MAPPED|', 'ITEM_PACKING_RECORDED|', 'ITEM_DELIVERY_RECORDED|'))]))
        # Minimal certificates are exact for the bounded monotone positive
        # fragment. Explicit retractions, supersession and conflicts require
        # the full four-state reevaluation, not a monotonic proof promise.
        nonmonotone = any(f['opposition'] for f in facts.values()) or any(d['type'] == 'SUPERSEDES' for _, _, d in engine.graph.edges(data=True))
        for key, fact in facts.items():
            fact['label'] = labels[key]
            fact['minimal_sufficient_sets'] = [sorted(p) for p in certificates.get(key, [])]
            fact['sufficient_sets_exact'] = key not in bounded and not nonmonotone
            fact['sufficient_sets_limitation'] = ('Positive provenance certificates only: contradictory/superseding records make this fragment nonmonotone; four-state validity uses reevaluation.' if nonmonotone else 'Path limit exceeded; no exact set list is presented.' if key in bounded else None)
        return {'facts': facts, 'conclusion_ids': conclusions, 'supported': [key for key in conclusions if facts[key]['state'] == 'SUPPORTED']}

    def proof_graph(self, projection):
        nodes, edges = {}, {}
        def edge(a, b):
            key = f'link:{digest([a, b])[:20]}'
            edges[key] = {'id': key, 'source': a, 'target': b}
        for key in projection['conclusion_ids']:
            fact = projection['facts'][key]
            nodes[key] = {'id': key, 'type': 'FACT', 'operator': 'OR', 'label': fact['label'], 'state': fact['state'], 'layer': 2}
            conclusion = f'conclusion:{key}'
            nodes[conclusion] = {'id': conclusion, 'type': 'CONCLUSION', 'label': fact['label'], 'state': fact['state'], 'layer': 3}
            edge(key, conclusion)
            for path in fact['minimal_sufficient_sets']:
                gate = f'and:{digest([key, path])[:20]}'
                nodes[gate] = {'id': gate, 'type': 'AND', 'operator': 'AND', 'label': f'ALL {len(path)} required observations', 'evidence': path, 'layer': 1}
                edge(gate, key)
                for unit in path:
                    info = self.units.get(unit, {'label': 'Original customer complaint', 'kind': 'complaint'})
                    nodes[unit] = {'id': unit, 'type': 'SOURCE_RECORD', 'label': info['label'], 'kind': info['kind'], 'layer': 0}
                    edge(unit, gate)
        # Independent observations, including uninformative labels and original
        # order records, stay visible even when they produce no conclusion.
        for unit, info in self.units.items():
            nodes.setdefault(unit, {'id': unit, 'type': 'SOURCE_RECORD', 'label': info['label'], 'kind': info['kind'], 'layer': 0})
        return {'nodes': list(nodes.values()), 'edges': list(edges.values())}

    def compare(self, withdrawn, previous, factory, sources):
        if not set(withdrawn + previous) <= self.units.keys():
            raise PolicyError('sandbox_unknown_evidence', 'Select original observations from this investigation only.', 422)
        withdrawn, previous = set(withdrawn), set(previous)
        # Populate component cache at the previous branch, then invalidate only
        # components whose selected withdrawal state changed.
        self.incremental(previous)
        branch, metrics = self.incremental(withdrawn)
        full = self.full(withdrawn)
        original_projection = self.project(self.original)
        branch_projection = self.project(branch)
        full_projection = self.project(full)
        matches = normalised_facts(branch) == normalised_facts(full) and branch_projection == full_projection
        if not matches: raise PolicyError('sandbox_evaluation_mismatch', 'Incremental evaluation did not match the full oracle; no result is presented.', 500)
        supported_before, supported_after = set(original_projection['supported']), set(branch_projection['supported'])
        changes = [key for key in original_projection['facts'] if original_projection['facts'][key]['state'] != branch_projection['facts'][key]['state']]
        new_unknowns = [key for key in changes if branch_projection['facts'][key]['state'] == 'UNKNOWN']
        missing_mappings = [key for key in self.item_targets if branch_projection['facts'][key]['state'] in {'UNKNOWN', 'CONFLICTING'}]
        planning_engine = copy.deepcopy(branch)
        constraints = {}
        for key in missing_mappings:
            item = self.item_targets[key]
            fact = planning_engine.ensure('PARCEL_MAPPED', f"{self.state['order_id']}:{item['sku']}@{item['parcel']}")
            fact['state'] = branch_projection['facts'][key]['state']
            planning_engine.requirements.append(fact['id'])
            constraints[fact['id']] = {'get_packing_manifest'}
        retry = {(tool, info['scope']) for unit, info in self.units.items() if unit in withdrawn for tool in info['tools']}
        with factory() as session:
            selection = plan(filtered(self.state, withdrawn), session, sources, engine=planning_engine, retry_tools=retry, tool_constraints=constraints)
        graph_before = self.proof_graph(original_projection)
        graph_after = self.proof_graph(branch_projection)
        # Keep removed gates as visibly inactive nodes, not an invented animation.
        by_id = {n['id']: copy.deepcopy(n) for n in graph_before['nodes']}
        after_nodes = {n['id']: n for n in graph_after['nodes']}
        before_edges = {e['id']: copy.deepcopy(e) for e in graph_before['edges']}
        after_edges = {e['id']: e for e in graph_after['edges']}
        all_nodes = by_id | after_nodes
        for key, node in all_nodes.items():
            old, new = by_id.get(key), after_nodes.get(key)
            changed = old != new
            node['withdrawn'] = key in withdrawn
            node['affected'] = changed or key in withdrawn or (node['type'] == 'AND' and bool(set(node.get('evidence', [])) & withdrawn))
            node['active'] = key in after_nodes and key not in withdrawn
        dependencies = nx.DiGraph()
        dependencies.add_edges_from((e['source'], e['target']) for e in (before_edges | after_edges).values())
        affected = {key for key, node in all_nodes.items() if node['affected']}
        for key in list(affected):
            if key in dependencies: affected.update(nx.descendants(dependencies, key))
        for key in affected: all_nodes[key]['affected'] = True
        for key, edge in (before_edges | after_edges).items():
            edge['active'] = key in after_edges and all(all_nodes[n]['active'] for n in (edge['source'], edge['target']))
            edge['affected'] = not edge['active'] or any(all_nodes[n]['affected'] for n in (edge['source'], edge['target']))
        required = [f for f in branch_projection['facts'].values() if f['id'] in new_unknowns or f['id'] in branch.requirements and f['state'] in {'UNKNOWN', 'CONFLICTING'}]
        status = 'EVIDENCE_REQUIRED' if any(f['state'] in {'UNKNOWN', 'CONFLICTING'} for f in branch_projection['facts'].values() if f['id'] in branch_projection['conclusion_ids']) else 'SUPPORTED'
        if not withdrawn: status = self.state['status']
        return {
            'case_id': self.state['case_id'], 'order_id': self.state['order_id'], 'objective': self.state['objective'],
            'snapshot_hash': self.snapshot, 'read_only': True, 'withdrawn_evidence': sorted(withdrawn),
            'original': {'status': self.state['status'], **original_projection, 'graph': graph_before},
            'sandbox': {'status': status, **branch_projection, 'graph': {'nodes': list(all_nodes.values()), 'edges': list((before_edges | after_edges).values())}},
            'impact': {'conclusions_preserved': sorted(supported_before & supported_after), 'conclusions_withdrawn': sorted(supported_before - supported_after),
                       'conclusions_gained': sorted(supported_after - supported_before), 'new_unknowns': new_unknowns, 'changed_facts': changes,
                       'affected_nodes': sorted(key for key, node in all_nodes.items() if node['affected']),
                       'affected_edges': sorted(key for key, edge in (before_edges | after_edges).items() if edge['affected'])},
            'evidence_required': required, 'proposed_next_question': selection['proposed_next_question'],
            'partner_selection_explanation': selection['partner_selection_explanation'], 'blocked_candidates': selection['blocked_candidates'],
            'evaluation': {**metrics, 'matches_full_reevaluation': matches, 'full_fact_count': len(full_projection['facts']),
                           'scope': 'Recorded evidence attribution, not physical-world simulation. Withdrawing evidence means unknown, never a negative assertion.'},
            'evidence': [dict(info, withdrawn=unit in withdrawn) for unit, info in self.units.items()],
        }
