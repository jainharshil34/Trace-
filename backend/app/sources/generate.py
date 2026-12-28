"""Versioned, deterministic fictional records; never evaluates an investigation."""
import json
import random
import sqlite3
from pathlib import Path

SEED = 1042
VERSION = 1
STAMP = '2026-12-20T12:00:00+00:00'
DOMAINS = ('retailer', 'warehouse', 'logistics', 'catalogue', 'returns')


def generate(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    records = {domain: [] for domain in DOMAINS}
    def add(domain, order, scope, kind, data):
        rows = records[domain]
        rows.append((f'{domain}:{len(rows)+1:05}', order, scope, kind, json.dumps(data, sort_keys=True), STAMP))
    for number in range(1001, 1121):
        order = f'ORD-{number}'
        variant = (number - 1042) % 12
        # ORD-1042 is a fixture, not a runtime conclusion branch.
        warehouse = 'warehouse:atlas' if number <= 1050 or rng.random() < .7 else 'facility:meridian'
        carrier = 'carrier:swift' if number <= 1046 or number in (1048, 1049, 1050) else 'carrier:orbit'
        quantities = [1, 1, 1] if number == 1042 else [rng.randint(1, 3), 1, 2 if variant == 3 else 1]
        add('retailer', order, 'retail:northstar', 'order', {'order_id': order, 'customer': f'Fictional Customer {number}', 'organisation': 'Northstar Retail', 'warehouse_scope': warehouse, 'carrier_scope': carrier, 'fulfilment': 'partial' if variant == 1 else 'split', 'customer_reported_received': ['keyboard', 'mouse'] if number == 1042 else [], 'delivery_disputed': variant == 8})
        for index, product in enumerate(('keyboard', 'mouse', 'headphones')):
            sku = f'SKU-{index+1}'
            add('retailer', order, 'retail:northstar', 'line', {'sku': sku, 'product': product, 'quantity': quantities[index]})
            add('catalogue', order, 'catalog:northstar', 'product', {'sku': sku, 'name': product, 'canonical_sku': sku, 'warehouse_code': f'W-{index+1}', 'unit_weight_g': (700, 90, 220)[index]})
        for parcel_index in (1, 2):
            parcel = f'{order}-P{parcel_index}'
            contents = [{'sku': 'SKU-1', 'quantity': quantities[0]}, {'sku': 'SKU-2', 'quantity': quantities[1]}] if parcel_index == 1 else [{'sku': 'SKU-3', 'quantity': quantities[2]}]
            if variant == 1 and parcel_index == 2: contents = []
            if variant == 4 and parcel_index == 2: contents = [{'sku': 'SKU-2', 'quantity': 1}]
            add('warehouse', order, warehouse, 'parcel', {'parcel_id': parcel, 'carrier_scope': carrier, 'warehouse_scope': warehouse})
            add('warehouse', order, warehouse, 'manifest', {'parcel_id': parcel, 'items': contents, 'warehouse_status': 'packed' if contents else 'awaiting_stock'})
            add('warehouse', order, warehouse, 'dispatch', {'parcel_id': parcel, 'status': 'handoff_claimed' if variant == 6 else 'ready', 'confirmed_by_carrier': False})
            if variant == 5 and parcel_index == 2:
                add('warehouse', order, warehouse, 'manifest', {'parcel_id': parcel, 'items': [{'sku': 'SKU-3', 'quantity': 0}], 'warehouse_status': 'conflicting_revision'})
            # Empty tracking remains a genuine missing record, never fabricated.
            if variant == 2 and parcel_index == 2: continue
            events = ['label_created', 'accepted', 'in_transit', 'delivered'] if parcel_index == 1 else ['label_created']
            if variant == 3 and parcel_index == 2: events = ['label_created', 'accepted', 'delayed']
            if variant == 7 and parcel_index == 2: events = ['label_created', 'accepted', 'delivered']
            if variant == 8: events = ['label_created', 'accepted', 'delivered']
            if variant == 9 and parcel_index == 2: events = ['label_created', 'accepted', 'return_to_sender']
            if variant == 11 and parcel_index == 2: events = ['label_created', 'accepted', 'delivered', 'delivery_retracted']
            for event_index, event in enumerate(events):
                payload = {'parcel_id': parcel, 'event_id': f'{parcel}-E{event_index}', 'event': event, 'occurred_at': f'2026-12-{16+min(event_index,3):02}T12:00:00+00:00', 'carrier_scope': carrier}
                add('logistics', order, carrier, 'event', payload)
                if variant == 5 and event == 'delivered': add('logistics', order, carrier, 'event', payload)
        add('returns', order, 'returns:reverse', 'return', {'order_id': order, 'status': 'received' if variant == 9 else 'not_requested', 'items': [{'sku': 'SKU-3', 'quantity': 1}] if variant == 9 else []})
        for domain, scope in [('retailer','retail:northstar'), ('warehouse',warehouse), ('logistics',carrier), ('catalogue','catalog:northstar'), ('returns','returns:reverse')]:
            add(domain, order, scope, 'freshness', {'available': not (variant == 10 and domain == 'logistics'), 'as_of': STAMP, 'stale': variant == 11 and domain == 'warehouse', 'synthetic': True})
    for domain, rows in records.items():
        path = root / f'{domain}.sqlite3'
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS metadata (version INTEGER, seed INTEGER)')
            existing = db.execute('SELECT version,seed FROM metadata').fetchone()
            if existing:
                if existing != (VERSION, SEED): raise RuntimeError('Unknown synthetic source version; refusing overwrite')
                continue
            db.execute('CREATE TABLE records (id TEXT PRIMARY KEY, order_id TEXT, scope TEXT, kind TEXT, payload TEXT, observed_at TEXT)')
            db.execute('CREATE INDEX source_lookup ON records(order_id,scope,kind)')
            db.executemany('INSERT INTO records VALUES (?,?,?,?,?,?)', rows)
            db.execute('INSERT INTO metadata VALUES (?,?)', (VERSION, SEED))
    return {domain: len(rows) for domain, rows in records.items()}
