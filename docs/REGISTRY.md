# Persistent agent registry and identity

This stage implements persistent ownership/profiles, capability discovery,
declared permissions, Ed25519 identities, scoped authenticated messages and
private inbox delivery. It does not execute autonomous investigation workflows.

## Trusted local registration assumption

**The prototype trusts the local host operator as registration authority.**
Authority HTTP writes require a loopback client, an allowed local Origin when
present (including the API's own origin for local OpenAPI docs), and a
non-cross-site request. Host headers are restricted. There is no
login, password, API credential or production multi-tenant ownership proof. A
trusted local process can act for the fictional organizations. Keep the server
bound to `127.0.0.1`.

The authority asserts organization ownership and issues agent-specific signer
handles. Agent messages do not receive authority privileges. Registration cannot
mark capabilities demonstrated, create reputation or manufacture work history.
Python modules share one trusted process; handles and broker policy provide
logical isolation, not an OS sandbox for arbitrary untrusted Python code.
Independent process enrollment remains future work. Public directory records
are separate from an agent's private inbox/store.

## Persistent data and profiles

All fourteen requested models are implemented: Organization, Agent,
AgentCapability, AgentPermission, AgentAvailability, AgentIdentity,
AgentRelationship, AgentTask, AgentMessage, Contribution, ReputationEvent,
Investigation, EvidenceRecord and AuditEvent. The existing SimulationRun is
preserved. Alembic tracks the schema separately.

Foreign keys, uniqueness/check constraints, lookup indexes and UTC timestamps
are enforced. SQLite uses per-connection foreign-key enforcement, WAL and
explicit transactions, including migration DDL.

Profiles expose durable internal/public IDs, display name, description, owner,
version, declared/demonstrated capabilities, domains, allowed/restricted actions,
full read-only policy rules, operational scope, availability, public identity,
verified tasks, capability reputation, prior collaborators and recent contributions.

Demonstration and verified counts require a verified contribution with a criterion,
a completed matching task, a capability owned by the contributing agent and that
agent's task participation. Collaboration edges additionally require matching
participants. Reputation reads only anchored events for those contributions.
No public endpoint grants verification or reputation. Unknown scores are Unrated.

## Requested synthetic candidates

| Agent | Owner | Scope | Declared expertise |
| --- | --- | --- | --- |
| ORDERLY | Northstar Retail | `retail:northstar` | Order interpretation; discrepancy analysis |
| STOCKWISE | Atlas Warehouse | `warehouse:atlas` | Packing reconciliation; SKU mapping |
| TRANSIT | Swift Logistics | `carrier:swift` | Tracking events; shipment status |
| PACKCHECK | Atlas Warehouse | `warehouse:atlas` | Parcel verification; packing analysis |
| ROUTEIQ | Orbit Logistics | `carrier:orbit` | Tracking within its own carrier scope |
| RETURNLY | Reverse Logistics Centre | `returns:reverse` | Return shipment investigation |
| CATALOG | Northstar Retail | `catalog:northstar` | Product identification; SKU interpretation |
| DISPATCH | Meridian Warehouse | `facility:meridian` | Dispatch reconciliation within its own facility |

Seeding is idempotent by public identifier and preserves existing metadata and
availability. Candidates have distinct source grants/scopes and explicit
restrictions. Communication grants are separate from source grants; an Orbit
carrier grant never authorizes Swift records. No source-record tools exist yet.
Availability is an owner declaration, not proof that an autonomous worker runs.

Initially there are **no tasks, messages, contributions, reputation events or
collaboration relationships**. All capabilities remain declared/unverified.
`TRACE_SEED_SYNTHETIC_AGENTS=false` allows a blank registry, but never deletes
existing candidates. Foundation regression fixtures use that setting.

## Identity lifecycle and protocol

The maintained `cryptography` library generates Ed25519 keys and performs signing
and verification. Issuance includes a possession round trip. Only public keys,
epochs, expiry and revocation are persisted. Private keys are never serialized,
logged, returned by HTTP or committed. `RuntimeIdentities.signer_for` is an
internal trusted authority-to-owner handoff, not an HTTP signing API or agent
tool. A signer refuses to sign for another agent/identity.

Profiles/public IDs persist on restart; active keys rotate because private
handles are ephemeral. Historical public keys/message references remain.
Explicit revocation is preserved. Identities expire after 24 hours; operators
can rotate them. Issuing/rotating identity never changes reputation or permissions.

Messages contain protocol `trace.message.v1`, UUID message ID, sender, recipient,
sender identity, task ID, immutable scope, action, issued/expiry timestamps and
bounded structured content (`summary`, `references`, `claim_type`). Pydantic
rejects unknown fields. `canonical_bytes` signs Pydantic JSON values with sorted
keys, compact separators and UTF-8. Every envelope field is covered.

Before dispatch the broker validates registered sender/identity binding,
revocation/expiry, a request window of at most five minutes (30-second future
clock tolerance), Ed25519 integrity, a distinct registered recipient, send/action/
receive permission, task participants and scope. Explicit deny overrides allow;
missing grants deny access.

Identical authenticated message IDs return the committed receipt without another
delivery; conflicting reuse returns 409. Locking serializes the single-process
broker, while primary keys also enforce uniqueness. Task transition, message and
audit event commit atomically. Message claims do not become evidence or reputation.

For `collaboration.request`, the **sender agent chooses the recipient**. The
broker checks recipient-owned scope, availability and capacity before creating
a pending task; it never selects a partner or fixes an end-to-end team. Only the
assignee can accept/decline a pending request. Evidence/clarification requires an
accepted task, and evidence supply requires the sender's own operational scope.

Signed `trace.inbox.v1` reads return only the authenticated agent's inbox. There
is no arbitrary recipient selector. Identical read request IDs reuse a bounded
runtime snapshot. Authentication validates provenance, never factual truth.

## Endpoints

| Endpoint | Behavior |
| --- | --- |
| `GET/POST /api/registry/organizations` | List synthetic owners / trusted local registration |
| `GET /api/registry/capabilities` | Persisted capability catalog |
| `GET /api/registry/agents` | `q`, `capability`, `organization_id`, `availability`, `demonstrated`, `offset`, `limit` filters |
| `POST /api/registry/agents` | Trusted registration, owner binding and key issuance |
| `GET /api/registry/agents/{id-or-public-id}` | Full profile and professional history |
| `PATCH /api/registry/agents/{id}/availability` | Trusted owner availability declaration |
| `POST /api/registry/agents/{id}/identity/rotate` | Trusted key rotation |
| `POST /api/registry/agents/{id}/identity/revoke` | Trusted key revocation |
| `GET /api/network` | Actual agents/groups, verified collaborations and pending/active requests |
| `POST /api/network/messages` | Signed scoped dispatch |
| `POST /api/network/inbox/read` | Signed owner-only inbox |
| `GET /api/registry/audit` | Recent criteria for the local human operator |

Health, planner and existing collection endpoints remain compatible. The flat
`/api/agents` serves public search/activity records; full directory profiles use
`/api/registry/agents`. OpenAPI documents exact request/response models.

## Migrations

The previous database was backed up locally before migration. `0001_foundation`
records the original five-table schema. `0002_registry` contains an immutable
SQL snapshot and foundation-record import; it does not import evolving models.
Startup upgrades fresh databases or recognizes/stamps the original unversioned
TRACE foundation. Unknown schemas are refused. Legacy owner strings become
organizations, source fields/IDs are preserved and old reputation criteria grant
no score. Migration is followed by a foreign-key check.

From `backend/`:

```sh
uv sync --locked
uv run --locked python -m app.database.migrate upgrade
uv run --locked python -m app.database.migrate current
uv run --locked python -m alembic -c alembic.ini check
# Future reviewed schema changes:
uv run --locked python -m alembic -c alembic.ini revision --autogenerate -m "describe change"
uv run --locked python -m pytest -q
```

The registry revision refuses destructive downgrade; restore a reviewed database
backup if necessary. The data import requires an online SQLite connection, so
offline SQL export is not supported for that revision.

References: [cryptography Ed25519](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/),
[Alembic connection sharing](https://alembic.sqlalchemy.org/en/latest/cookbook.html#sharing-a-connection-across-one-or-more-programmatic-migration-commands).
