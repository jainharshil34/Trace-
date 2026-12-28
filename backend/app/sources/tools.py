"""Agent tools expose owner-scoped evidence only, never repository handles."""
from datetime import UTC, datetime
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.agents.registry import permitted, require_permission
from app.core.errors import PolicyError
from app.database.models import utc_now
from app.sources.repository import (
    CatalogueRepository,
    LogisticsRepository,
    RetailerRepository,
    ReturnsRepository,
    WarehouseRepository,
)

# tool -> domain, permission, record kind
TOOLS = {
    'get_order_details': ('retailer', 'orders.read', 'order'),
    'get_order_lines': ('retailer', 'orders.read', 'line'),
    'get_product_information': ('catalogue', 'catalog.read', 'product'),
    'get_packing_manifest': ('warehouse', 'packing.read', 'manifest'),
    'get_parcel_mapping': ('warehouse', 'packing.read', 'parcel'),
    'get_dispatch_record': ('warehouse', 'dispatch.read', 'dispatch'),
    'get_tracking_events': ('logistics', 'carrier.read', 'event'),
    'get_return_status': ('returns', 'returns.read', 'return'),
}
# A warehouse packing owner can inspect its own dispatch ledger.
PERMISSION_ALTERNATIVES = {'get_dispatch_record': ('dispatch.read', 'packing.read'), 'get_packing_manifest': ('packing.read', 'dispatch.read'), 'get_parcel_mapping': ('packing.read', 'dispatch.read')}


class Evidence(BaseModel):
    model_config = ConfigDict(extra='forbid')
    evidence_id: str
    agent_id: str
    order_id: str
    tool: str
    status: str
    records: list[dict] = Field(default_factory=list)
    provenance: dict


class SourceTools:
    def __init__(self, root):
        self.repositories = {repo.domain: repo for repo in (RetailerRepository(root), WarehouseRepository(root), LogisticsRepository(root), CatalogueRepository(root), ReturnsRepository(root))}

    def available_tools(self, agent):
        tools = []
        for name, (domain, permission, _) in TOOLS.items():
            for scope in agent.operational_scope:
                if self.domain_for_scope(scope) == domain and self.allowed(agent,name,scope):
                    tools.append(name)
        return [*tools, 'get_source_freshness'] if tools else []

    @staticmethod
    def allowed(agent,tool,scope):
        alternatives = PERMISSION_ALTERNATIVES.get(tool,(TOOLS[tool][1],))
        if any(rule.effect=='deny' and rule.action in alternatives and rule.scope in {scope,'network'} for rule in agent.permissions): return False
        return any(permitted(agent,permission,scope) for permission in alternatives)

    def validate_contribution(self,agent,tool,order_id,result):
        """Re-read the restricted canonical snapshot before accepting a contribution."""
        Evidence.model_validate(result)
        expected = self.call(agent,tool,order_id,result['provenance']['scope'])
        if any(result[key]!=expected[key] for key in ('agent_id','order_id','tool','status','records')) or any(result['provenance'].get(key)!=expected['provenance'].get(key) for key in ('source','scope','adapter','as_of','stale','synthetic')):
            raise PolicyError('contribution_invalid','Contribution differs from its authorized canonical source snapshot.')
        required = {'order':{'order_id':str,'warehouse_scope':str,'carrier_scope':str},'line':{'sku':str,'product':str,'quantity':int},'manifest':{'parcel_id':str,'items':list,'warehouse_status':str},'parcel':{'parcel_id':str,'warehouse_scope':str,'carrier_scope':str},'dispatch':{'parcel_id':str,'status':str},'event':{'parcel_id':str,'event_id':str,'event':str,'occurred_at':str},'return':{'order_id':str,'status':str,'items':list},'product':{'sku':str,'canonical_sku':str,'name':str,'warehouse_code':str}}
        for row in result['records']:
            data = row['data']
            shape = {'available':bool,'as_of':str,'stale':bool,'synthetic':bool} if row['kind']=='freshness' else required.get(row['kind'])
            if shape is None or not isinstance(data,dict) or any(type(data.get(field)) is not expected_type for field,expected_type in shape.items()): raise PolicyError('source_schema_invalid','Canonical source payload does not match its declared structured record type.')
            if row['kind']=='line' and data['quantity']<0: raise PolicyError('source_schema_invalid','Source quantities cannot be negative.')
            if row['kind'] in {'manifest','return'} and any(not isinstance(item,dict) or not isinstance(item.get('sku'),str) or type(item.get('quantity')) is not int or item['quantity']<0 for item in data['items']): raise PolicyError('source_schema_invalid','Source item quantities and SKUs must be structured nonnegative records.')
        return {'accepted':True,'criterion':'Exact owner-scoped canonical source comparison','record_ids':[row['record_id'] for row in result['records']]}

    @staticmethod
    def domain_for_scope(scope):
        return {'retail': 'retailer', 'warehouse': 'warehouse', 'facility': 'warehouse', 'carrier': 'logistics', 'catalog': 'catalogue', 'returns': 'returns'}.get(scope.split(':')[0])

    def call(self, agent, tool, order_id, scope=None):
        if agent.status == 'disabled' or not any(i.revoked_at is None and i.expires_at > utc_now() for i in agent.identities):
            raise PolicyError('identity_inactive', 'Source tools require a registered active owner identity.')
        scope = scope or agent.operational_scope[0]
        if scope not in agent.operational_scope:
            raise PolicyError('source_scope', 'Tool cannot read another owner scope.')
        domain = self.domain_for_scope(scope)
        if tool == 'get_source_freshness':
            require_permission(agent, 'evidence.provide', scope)
            kind = 'freshness'
        else:
            if tool not in TOOLS: raise PolicyError('unknown_tool', 'Tool is not registered.')
            expected, _permission, kind = TOOLS[tool]
            if expected != domain: raise PolicyError('source_scope', 'Tool domain does not belong to agent scope.')
            if not self.allowed(agent,tool,scope):
                raise PolicyError('permission_denied', 'Owner policy does not authorize this tool.')
        if domain not in self.repositories: raise PolicyError('source_scope', 'No adapter exists for this owner.')
        repository = self.repositories[domain]
        freshness = repository.read(order_id, scope, 'freshness')
        available = bool(freshness) and freshness[0]['data']['available']
        rows = repository.read(order_id, scope, kind) if available or tool == 'get_source_freshness' else []
        status = 'unavailable' if freshness and not available else ('ok' if rows else 'missing')
        return Evidence(evidence_id=str(uuid4()), agent_id=agent.id, order_id=order_id, tool=tool, status=status, records=rows, provenance={'source': domain, 'scope': scope, 'adapter': 'synthetic-v1', 'retrieved_at': datetime.now(UTC).isoformat(), 'as_of': freshness[0]['data']['as_of'] if freshness else None, 'stale': freshness[0]['data']['stale'] if freshness else None, 'synthetic': True}).model_dump()

    def orders(self):
        # Human-only selector; no arbitrary query or repository path endpoint.
        import json
        import sqlite3
        with sqlite3.connect(self.repositories['retailer'].path.resolve().as_uri() + '?mode=ro', uri=True) as db:
            return [json.loads(row[0]) for row in db.execute("SELECT payload FROM records WHERE kind='order' ORDER BY order_id")]

    def inventory(self, order_id):
        # Human record availability metadata; never included in an agent prompt.
        import sqlite3
        result = []
        for domain, repo in self.repositories.items():
            with sqlite3.connect(repo.path.resolve().as_uri() + '?mode=ro', uri=True) as db:
                result.extend({'source': domain, 'scope': scope, 'kind': kind, 'count': count} for scope, kind, count in db.execute('SELECT scope,kind,count(*) FROM records WHERE order_id=? GROUP BY scope,kind', (order_id,)))
        return result
