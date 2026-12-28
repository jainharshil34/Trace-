"""Separate read-only repositories, parameterized queries and explicit scope fences."""
import json
import sqlite3
from pathlib import Path


class Repository:
    def __init__(self, path: Path, domain: str):
        self.path, self.domain = path, domain

    def read(self, order_id: str, scope: str, kind: str | None = None):
        with sqlite3.connect(self.path.resolve().as_uri() + '?mode=ro', uri=True) as db:
            query = 'SELECT id, kind, scope, payload, observed_at FROM records WHERE order_id=? AND scope=?'
            parameters = [order_id, scope]
            if kind:
                query += ' AND kind=?'
                parameters.append(kind)
            return [{'record_id': r[0], 'kind': r[1], 'scope': r[2], 'data': json.loads(r[3]), 'observed_at': r[4]} for r in db.execute(query + ' ORDER BY id', parameters)]


class RetailerRepository(Repository):
    def __init__(self, root): super().__init__(root / 'retailer.sqlite3', 'retailer')


class WarehouseRepository(Repository):
    def __init__(self, root): super().__init__(root / 'warehouse.sqlite3', 'warehouse')


class LogisticsRepository(Repository):
    def __init__(self, root): super().__init__(root / 'logistics.sqlite3', 'logistics')


class CatalogueRepository(Repository):
    def __init__(self, root): super().__init__(root / 'catalogue.sqlite3', 'catalogue')


class ReturnsRepository(Repository):
    def __init__(self, root): super().__init__(root / 'returns.sqlite3', 'returns')
