"""Declarative, source-authoritative rules. Premises are facts, not tool sequences."""
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LogicalState(StrEnum):
    SUPPORTED = 'SUPPORTED'
    CONTRADICTED = 'CONTRADICTED'
    UNKNOWN = 'UNKNOWN'
    CONFLICTING = 'CONFLICTING'


class FactKind(StrEnum):
    ORDERED = 'ORDERED'
    PACKED = 'PACKED'
    PARCEL_MAPPED = 'PARCEL_MAPPED'
    SPLIT_SHIPMENT = 'SPLIT_SHIPMENT'
    DISPATCH_RECORDED = 'DISPATCH_RECORDED'
    CARRIER_POSSESSION_CONFIRMED = 'CARRIER_POSSESSION_CONFIRMED'
    IN_TRANSIT = 'IN_TRANSIT'
    DELIVERY_RECORDED = 'DELIVERY_RECORDED'
    CONTENTS_DISPUTED = 'CONTENTS_DISPUTED'
    RETURN_INITIATED = 'RETURN_INITIATED'
    RETURN_RECEIVED = 'RETURN_RECEIVED'
    PRODUCT_IDENTIFIED = 'PRODUCT_IDENTIFIED'


class Rule(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)
    rule_id: str
    required_premises: tuple[FactKind, ...] = ()
    accepted_evidence_types: tuple[str, ...] = ()
    source_authority: tuple[str, ...] = ()
    derived_claims: tuple[FactKind, ...]
    tools: tuple[str, ...] = ()
    limitations: tuple[str, ...]
    alternative_valid_support: tuple[str, ...] = ()
    condition: str


class Fact(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str
    kind: FactKind
    subject: str
    state: LogicalState = LogicalState.UNKNOWN
    support: list[str] = Field(default_factory=list)
    opposition: list[str] = Field(default_factory=list)
    values: list[Any] = Field(default_factory=list)
    rule_ids: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


RULES = (
    Rule(rule_id='ORDER_LINES', accepted_evidence_types=('line',), source_authority=('retailer',), derived_claims=(FactKind.ORDERED,), tools=('get_order_lines',), limitations=('Order lines establish ordered quantities, not packing or shipment.',), condition='positive_order_quantity'),
    Rule(rule_id='PACKING_MANIFEST', accepted_evidence_types=('manifest',), source_authority=('warehouse',), derived_claims=(FactKind.PACKED,), tools=('get_packing_manifest',), limitations=('Packing is a warehouse record assertion, not proof of carrier acceptance or receipt.', 'Incompatible manifests remain conflicting unless explicitly superseded.'), condition='manifest_status_and_quantities'),
    Rule(rule_id='PARCEL_REGISTER', accepted_evidence_types=('parcel',), source_authority=('warehouse',), derived_claims=(FactKind.PARCEL_MAPPED,), tools=('get_parcel_mapping',), limitations=('Parcel mapping does not prove dispatch or possession.',), alternative_valid_support=('MANIFEST_MAPPING',), condition='explicit_parcel_reference'),
    Rule(rule_id='MANIFEST_MAPPING', accepted_evidence_types=('manifest',), source_authority=('warehouse',), derived_claims=(FactKind.PARCEL_MAPPED,), tools=('get_packing_manifest',), limitations=('The manifest associates the parcel with this order, not with delivery.',), alternative_valid_support=('PARCEL_REGISTER',), condition='explicit_parcel_reference'),
    Rule(rule_id='SPLIT_FROM_MAPPINGS', required_premises=(FactKind.PARCEL_MAPPED,), derived_claims=(FactKind.SPLIT_SHIPMENT,), source_authority=('warehouse',), limitations=('At least two distinct parcel IDs are required. A single visible parcel is not proof of no split.',), condition='at_least_two_distinct_parcels'),
    Rule(rule_id='DISPATCH_LEDGER', accepted_evidence_types=('dispatch',), source_authority=('warehouse',), derived_claims=(FactKind.DISPATCH_RECORDED,), tools=('get_dispatch_record',), limitations=('Warehouse dispatch or handoff claims alone never establish carrier acceptance.',), condition='explicit_dispatch_status'),
    Rule(rule_id='CARRIER_ACCEPTANCE', accepted_evidence_types=('event',), source_authority=('logistics',), derived_claims=(FactKind.CARRIER_POSSESSION_CONFIRMED,), tools=('get_tracking_events',), limitations=('Label creation is never acceptance. Missing acceptance is UNKNOWN, not negative evidence.',), alternative_valid_support=('POSSESSION_FROM_TRANSIT',), condition='accepted_or_explicit_denial'),
    Rule(rule_id='CARRIER_TRANSIT', accepted_evidence_types=('event',), source_authority=('logistics',), derived_claims=(FactKind.IN_TRANSIT,), tools=('get_tracking_events',), limitations=('A transit/delay event concerns movement, not contents or customer receipt.',), condition='in_transit_or_delayed'),
    Rule(rule_id='POSSESSION_FROM_TRANSIT', required_premises=(FactKind.IN_TRANSIT,), derived_claims=(FactKind.CARRIER_POSSESSION_CONFIRMED,), source_authority=('logistics',), limitations=('Requires a supported carrier transit event; a warehouse assertion is insufficient.',), alternative_valid_support=('CARRIER_ACCEPTANCE',), condition='supported_premises'),
    Rule(rule_id='CARRIER_DELIVERY', accepted_evidence_types=('event',), source_authority=('logistics',), derived_claims=(FactKind.DELIVERY_RECORDED,), tools=('get_tracking_events',), limitations=('Delivery records do not establish parcel contents. Explicit retractions contradict the delivery assertion.',), condition='delivered_or_delivery_retracted'),
    Rule(rule_id='CUSTOMER_DISPUTE', accepted_evidence_types=('complaint', 'order'), source_authority=('customer', 'retailer'), derived_claims=(FactKind.CONTENTS_DISPUTED,), tools=('get_order_details',), limitations=('Supports the existence of a dispute, never the truth of an allegation about contents.',), condition='explicit_dispute'),
    Rule(rule_id='RETURN_REQUEST', accepted_evidence_types=('return',), source_authority=('returns',), derived_claims=(FactKind.RETURN_INITIATED,), tools=('get_return_status',), limitations=('An initiated return does not prove receipt or refund.',), alternative_valid_support=('INITIATED_FROM_RECEIPT',), condition='explicit_return_status'),
    Rule(rule_id='RETURN_RECEIPT', accepted_evidence_types=('return',), source_authority=('returns',), derived_claims=(FactKind.RETURN_RECEIVED,), tools=('get_return_status',), limitations=('Returns receipt does not establish a retailer refund.',), condition='received_or_explicit_not_requested'),
    Rule(rule_id='INITIATED_FROM_RECEIPT', required_premises=(FactKind.RETURN_RECEIVED,), derived_claims=(FactKind.RETURN_INITIATED,), source_authority=('returns',), limitations=('Receipt supports that a return occurred, not its financial resolution.',), alternative_valid_support=('RETURN_REQUEST',), condition='supported_premises'),
    Rule(rule_id='CATALOGUE_IDENTITY', accepted_evidence_types=('product',), source_authority=('catalogue',), derived_claims=(FactKind.PRODUCT_IDENTIFIED,), tools=('get_product_information',), limitations=('Catalogue identity does not prove which product was physically packed.',), condition='canonical_product_identifier'),
)

RULE_BY_ID = {r.rule_id:r for r in RULES}
PARCEL_FACTS = {FactKind.PACKED, FactKind.DISPATCH_RECORDED, FactKind.CARRIER_POSSESSION_CONFIRMED, FactKind.IN_TRANSIT, FactKind.DELIVERY_RECORDED}


def rules_for(kind):
    return [rule for rule in RULES if kind in rule.derived_claims]


def backward_rules(kind, visited=None):
    """Traverse alternatives and recursively expand premises; cycles are bounded."""
    visited = set() if visited is None else visited
    if kind in visited: return []
    visited = visited | {kind}
    result = []
    for rule in rules_for(kind):
        result.append(rule)
        for premise in rule.required_premises:
            result.extend(backward_rules(premise, visited))
    return list({rule.rule_id:rule for rule in result}.values())
