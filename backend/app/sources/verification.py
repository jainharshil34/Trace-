"""Evidence-derived findings. No case IDs, labels or model prose determine facts."""


def findings(evidence):
    results = []
    def emit(code, summary, refs):
        results.append({'code': code, 'summary': summary, 'references': sorted(set(refs)), 'verification': 'deterministic_source_comparison'})
    manifests, events, lines = {}, {}, {}
    for item in evidence:
        if item['status'] != 'ok':
            emit('source_unknown', f"{item['provenance']['source']} {item['tool']}: {item['status']}; absence is not proof of a shipment outcome.", [item['evidence_id']])
        if item['provenance'].get('stale'):
            emit('stale_source', 'Source snapshot is stale; later changes are unknown.', [item['evidence_id']])
        for row in item['records']:
            data, ref = row['data'], item['evidence_id']
            if row['kind'] == 'manifest': manifests.setdefault(data['parcel_id'], []).append((data, ref))
            if row['kind'] == 'event': events.setdefault(data['parcel_id'], []).append((data, ref))
            if row['kind'] == 'line': lines[data['sku']] = (data, ref)
            if row['kind'] == 'return' and data['status'] != 'not_requested': emit('return_recorded', f"Returns ledger reports {data['status']}.", [ref])
            if row['kind'] == 'order' and data.get('delivery_disputed'): emit('delivery_disputed', 'Customer disputes delivery; a scan alone does not resolve the dispute.', [ref])
    for parcel, rows in manifests.items():
        signatures = {str(sorted((x['sku'], x['quantity']) for x in data['items'])) for data, _ in rows}
        if len(signatures) > 1: emit('conflicting_manifests', f'{parcel}: conflicting packing records remain unresolved.', [ref for _, ref in rows])
        for data, ref in rows:
            for entry in data['items']:
                product = lines.get(entry['sku'], ({'product': entry['sku']}, None))[0]['product']
                emit('parcel_mapping', f"{product} quantity {entry['quantity']} is recorded in {parcel}.", [ref])
    for parcel, rows in events.items():
        unique = {data['event_id']: data for data, _ in rows}
        kinds = {data['event'] for data in unique.values()}
        refs = [ref for _, ref in rows]
        if len(unique) < len(rows): emit('duplicate_events', f'{parcel}: duplicate event IDs were deduplicated for interpretation.', refs)
        if not kinds.intersection({'accepted', 'in_transit', 'delayed', 'delivered', 'return_to_sender'}):
            emit('possession_unconfirmed', f'{parcel}: carrier possession remains unconfirmed; label creation does not establish possession.', refs)
        if 'delayed' in kinds: emit('delayed', f'{parcel}: carrier records a delay.', refs)
        if 'delivered' in kinds: emit('delivery_scan', f'{parcel}: carrier records delivery; contents and customer receipt are not established by the scan.', refs)
        if 'delivery_retracted' in kinds: emit('conflicting_tracking', f'{parcel}: delivery and retraction records conflict.', refs)
    tracking_reads = [e for e in evidence if e['tool'] == 'get_tracking_events']
    if tracking_reads:
        for parcel in manifests.keys() - events.keys():
            emit('source_unknown', f'{parcel}: no readable tracking records; carrier possession and delivery remain unknown.', [r for _,r in manifests[parcel]] + [e['evidence_id'] for e in tracking_reads])
    # Quantity reconciliation counts one manifest version per parcel only when unambiguous.
    packed = {}
    for rows in manifests.values():
        signatures = {str(data['items']) for data, _ in rows}
        if len(signatures) == 1:
            for entry in rows[0][0]['items']: packed[entry['sku']] = packed.get(entry['sku'], 0) + entry['quantity']
    if manifests:
        for sku, (line, ref) in lines.items():
            if packed.get(sku, 0) != line['quantity']:
                emit('quantity_discrepancy', f"{line['product']}: ordered {line['quantity']}; unambiguous manifests account for {packed.get(sku, 0)}. Missing or conflicting records may explain the difference.", [ref, *[r for rows in manifests.values() for _, r in rows]])
    return results


def questions(evidence):
    codes = {f['code'] for f in findings(evidence)}
    prompts = []
    if 'possession_unconfirmed' in codes: prompts.append('Can the warehouse or carrier supply a confirmed handover or acceptance record?')
    if 'quantity_discrepancy' in codes: prompts.append('Can the warehouse reconcile ordered quantities with the conflicting or incomplete packing records?')
    if 'delivery_disputed' in codes: prompts.append('Can the customer and carrier reconcile the disputed delivery without assuming scan contents?')
    if 'source_unknown' in codes: prompts.append('Can the owning organisation restore or supply the missing source snapshot?')
    if 'return_recorded' in codes: prompts.append('Has the retailer confirmed the refund separately from the returns receipt?')
    if 'delayed' in codes: prompts.append('Can the carrier provide an updated delivery estimate?')
    return prompts
