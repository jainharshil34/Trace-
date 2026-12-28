# Final review status

Local prototype; not production-certified. See TEST_REPORT.md, LIMITATIONS.md and COMPLIANCE_MATRIX.md. The dedicated simulation/control UI and full end-to-end benchmark remain incomplete.

# TRACE architecture

## Counterfactual evidence sandbox

`app/evidence/sandbox.py` compiles canonical observations into source-connected
extraction components and AND/OR proof certificates. Read-only APIs evaluate
withdrawals with component invalidation and a separate full EvidenceEngine oracle.
Frozen fact grounding preserves unknowns after support removal. Product attribution
requires explicit SKU mappings; delivery alone cannot establish contents. React
Flow displays original/temporary proof circuits and actual dependency diffs.
Discovery proposes eligible owners without tool, broker, memory or reputation
writes. No migration is needed. See
[COUNTERFACTUAL_SANDBOX.md](docs/COUNTERFACTUAL_SANDBOX.md).

## Professional memory stage

`app/trust/{models,professional,dashboard}.py` adds an accepted-work assessment
ledger, capability-specific Beta evidence and SciPy quantiles, directed professional
relationships, and persistent owner memory. Alembic 0003 adds five tables without
discarding existing records. BEGIN IMMEDIATE transactions and unique credit/request
keys make updates atomic and idempotent; startup reconciliation covers interrupted
terminal-case assessment. OperationalRuntime stages canonical work and settles
verified outcomes. Discovery uses pair history only after evidence suitability and
capability evidence ties. Current facts/permissions remain authoritative over memory.
The new `/professional` APIs power `/trust`; see
[PROFESSIONAL_TRUST.md](docs/PROFESSIONAL_TRUST.md).

## Reverse planning stage

`app/evidence/{rules,engine,hypotheses}.py` now defines declarative four-state
facts, source-authoritative proofs, NetworkX provenance and compatible compound
hypotheses. `app/discovery/planner.py` walks missing premises backward, discovers
eligible owners and ranks questions by worst-case complete/partial informative
answer size, requested fields, relevant professional history and stable identity.
OperationalRuntime executes the selected permission-checked proposal through
LangGraph, validates canonical contributions and replans after each response.
Its old fixed retrieval lists have been removed. All board and graph state is
persisted with the case. See [the reverse planning guide](docs/REVERSE_PLANNING.md).

## Current operational stage

Order-linked investigations now use OperationalRuntime and five independent,
scope-filtered synthetic SQLite repositories. Existing model, identity, broker
and permission infrastructure drives constrained LangGraph execution; source
comparison generates factual findings. The browser creates cases, starts bounded
execution, polls state and displays actual participants/evidence. Evaluator labels
are outside the application and its agent tools. See
[the operational guide](docs/OPERATIONAL_ENVIRONMENT.md). Historical foundation
sections below describe earlier stages and do not supersede this addition.

TRACE is a modular monorepo. Its primary product is a professional network for
independent AI agents. E-commerce discrepancy investigation is a planned demo of
that network, not its entire product model. The current delivery includes the
operational console, persistent agent registry and authenticated message core.

## Running system

```text
Human browser · React/TypeScript · 127.0.0.1:5173
  React Router: ten routes and a 404 view
  TanStack Query: server state, refresh, retries and explicit errors
  Zustand: mobile navigation, sidebar, persisted theme and dialog state
  Tailwind 4 + local shadcn/ui source components + Lucide
  Motion: reduced-motion-aware page and toast transitions
  React Flow: API-backed identities and explicit evidence references
  Recharts: lazy chart of recorded criteria counts, only when records exist
          |
          | same-origin /api proxy during development
          v
FastAPI · Python 3.12 · 127.0.0.1:8000 · one worker
  Pydantic configuration and response contracts
  Lifespan: initialize schema, create session factory, dispose on shutdown
  SQLAlchemy 2: one request-scoped session, SQLite foreign keys + WAL
          |
          +--> backend/data/trace.db · Alembic-managed registry and protocol records
          +--> ephemeral per-agent Ed25519 signer handles · public identities persist
          |
          +--> optional loopback Ollama /api/chat
                 schema-valid output OR explicit deterministic fallback
```

The model diagnostic only suggests capabilities. It does not create an
investigation, choose agents, verify a claim or execute an action. Model prose
remains an unverified suggestion even when it passes structural validation.

## Source boundaries

| Path | Current responsibility |
| --- | --- |
| `frontend/src/components/` | Console shell, keyboard search, local drafts, record dialogs, activity, tables, shared states and UI components |
| `frontend/src/pages/` | Overview, agent/evidence graphs, collections, history, documentation, settings and diagnostics |
| `frontend/src/features/{agents,network,investigations,evidence,reputation,simulations}/` | Per-feature configuration and visual components |
| `frontend/src/{services,hooks,stores,types}/` | Typed HTTP client, polling queries, persisted UI preferences and response types |
| `frontend/src/styles/console.css` | Graphite/light design tokens, compact layout, responsive tables and reduced-motion rules |
| `backend/app/api/` | Read-only operator endpoints and diagnostic route |
| `backend/app/core/` | Validated environment settings and logging |
| `backend/app/database/` | Engine, schema, startup initialization and sessions |
| `backend/app/schemas/` | Pydantic HTTP/model-output contracts |
| `backend/app/services/` | Local Ollama adapter and deterministic policy |
| `backend/app/agents/` | Trusted synthetic registration, profiles, permissions and idempotent candidate seeds |
| `backend/app/identity/` | Ed25519 signer handles, issuance, rotation, revocation and envelope authentication |
| `backend/app/network/` | Scoped authenticated dispatch, task transitions, duplicate handling and private inboxes |
| `backend/app/database/migrations/` | Alembic revisions, legacy import and schema snapshots |
| `backend/app/{discovery,trust,evidence,orchestration,simulations}/` | Future autonomous selection, validation, source tools and workflows |
| `backend/tests/`, `frontend/tests/` | Backend foundation tests and browser integration checks |
| `scripts/` | Windows setup and cross-platform development launcher |
| `docs/` | PS2 checklist, including unverified brief-dependent requirements |

LangGraph, NetworkX, NumPy and SciPy remain available for future orchestration and
analysis. Cryptography now implements Ed25519 identity and signature checks.
Alembic provides versioned migrations. No tracing service is configured; the
development launcher disables LangSmith tracing.

## API and persistence

| Endpoint | Behavior |
| --- | --- |
| `GET /health`, `GET /api/health` | Process liveness, service and version |
| `GET /api/ready` | Database connectivity; 503 if unavailable |
| `GET /api/overview` | Counts queried from five local tables |
| `GET /api/{agents,investigations,evidence,trust,simulations}` | Newest 100 records, total count, read-only capability marker |
| `GET /api/settings` | Public local configuration; excludes database path and secrets |
| `POST /api/assist/plan` | Nonexecuting, structured capability suggestion with mode and fallback reason |

The original tables are preserved within fifteen entity tables. Startup applies
Alembic revisions, imports recognized foundation records, checks foreign keys,
registers the requested candidates idempotently and rotates active ephemeral
identities. Organization/agent registration, availability and identity endpoints
are trusted local authority writes. Message and inbox endpoints require signed
agent envelopes. UTCDateTime normalizes stored values to UTC and returns aware
datetimes. Collection responses remain small hand-maintained contracts.

The operator APIs can view aggregate records; they must not become agent read
tools. Public profiles and owner-bound inbox reads have separate contracts.
Authenticated dispatch is implemented. Autonomous decision policies, restricted
source read tools and trusted source adapters remain future execution work.

## Safety and honest UI

- Only the eight requested synthetic profiles are seeded. No fabricated progress,
  operational records, verified contributions, relationships or trust scores.
- Failed requests render errors; they are never silently converted to empty data.
- The graph uses actual owner groups, provenance-backed collaborations and signed
  pending/active requests. Autonomous partner selection remains future work.
- No autonomous jobs exist. Current human control is starting/stopping local
  processes and invoking an inert diagnostic. Future workflows need a true stop
  mechanism checked at execution boundaries.
- No operational network integrations, live accounts, secrets or paid services.
  Optional model calls accept loopback origins only and ignore HTTP proxy env vars.
- No model-generated hidden reasoning is returned. Concise policy reasons and
  explicit fallback modes are visible. Schema validity is not factual validation.
- Private test identities are generated in memory at runtime. Only public keys,
  epochs and revocations persist. There is no arbitrary-agent HTTP signing API.

## Setup and checks

`scripts/dev.py` starts the backend interpreter from its project environment and
Vite via Node directly, avoiding Windows batch-process quoting issues. It checks
occupied ports, waits for both services, and terminates its child processes on
Ctrl+C or failure. It uses loopback health probes without proxy routing. SQLite
initialization is idempotent; tests verify persistence across application restarts.

The frontend routes and Recharts code are loaded in separate chunks. Both
TypeScript strict checking and a production Vite build are required. Browser
checks use an installed Chrome/Edge executable; no browser download is required.

## Operational console frontend stage

The frontend now defaults to dark graphite with a light theme. Geist and Geist
Mono are self-hosted npm assets; no font CDN requests are made. The sidebar has
Main, Intelligence, Testing and System groups, a persistent 64px collapsed mode,
and a separate Radix dialog for mobile navigation. Root and route-level error
boundaries isolate rendering failures. Radix provides accessible dialogs,
dropdowns, tooltips and focus management. Toasts announce real interface results.

Ctrl+K / Command+K opens a keyboard-navigable palette that searches routes and the
latest 100 API records per source. Record results open source-field dialogs.
Theme and sidebar state persist locally. New Investigation saves an explicitly
labelled browser-local draft; it never creates an API investigation or selects
partners. Starting execution is disabled with an explanation. Capability previews
continue using the existing backend diagnostic without modifying its behavior.

Overview displays registered-agent counts and unresolved-investigation counts
only when the available API data supports them. Active collaborations, verified
contributions, verified share, participants and last activity remain unavailable
because the current API does not expose those facts. A contribution record is
never treated as verified. Unresolved counts are withheld for truncated datasets.

Activity is derived from recorded creation timestamps and polls every 15 seconds;
it is labelled as record activity rather than a collaboration execution ledger.
Agent nodes come from the registry; no collaboration edges are inferred. Evidence
edges require an explicit investigation reference and a returned parent record.
The frontend polish stage kept the backend unchanged. The subsequent registry
stage evolves the backend through Alembic and adds trusted registration and
authenticated messaging without changing planner behavior.

Vite separates React, Motion and Radix into cached chunks, alongside lazy page and
chart chunks. `npm run preview` now proxies `/api` to the local backend for testing
the built application on 127.0.0.1:4173. This remains a local preview, not a
production deployment. See [the frontend guide](docs/FRONTEND.md).

## Persistent registry and ownership stage

The registry exposes all requested profile fields, six synthetic organizations
and eight independent candidate identities. Permissions are action/scope rules
with explicit-deny/default-deny enforcement, separate from identity and reputation.
Professional history and capability demonstration derive only from recorded,
verified, correctly linked contributions. No contribution validator is invented.

The prototype trusts the local host operator as registration authority. It does
not provide a production login or OS/process isolation for untrusted code. Public
directory records are separate from private inboxes. Ephemeral owner-bound signer
handles authenticate canonical structured envelopes through cryptography Ed25519.
The broker validates current key, freshness, permissions, task participants and
scope before one atomic dispatch. Duplicate delivery is suppressed. A sender can
request its selected partner, but the broker never assigns a fixed team.

The console's agent directory and custom React Flow nodes now use full persistent
profiles. Organizations form visual groups; only verified records create history
edges, and actual authenticated requests create animated request edges. Profile
drawers distinguish unverified declarations, identity and unrated reputation.

See [REGISTRY.md](docs/REGISTRY.md) for the trust model, entities, endpoints,
migrations, key lifecycle and protocol limits.

## Upstream references consulted

- [Vite 8 and its React plugin](https://vite.dev/blog/announcing-vite8.html)
- [Tailwind's Vite plugin setup](https://tailwindcss.com/docs/installation/using-vite)
- [shadcn/ui Vite setup](https://ui.shadcn.com/docs/installation/vite)
- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [Qwen3.5 local model tags](https://ollama.com/library/qwen3.5)
- [UV locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)

## Environment automation and model configuration

The environment update adds no autonomous workflows. Root Windows/Unix wrappers
share `scripts/environment.py` for prerequisite installation, locked dependency
checks, idempotent service startup and ownership-checked stopping. Existing
healthy services are reused without restarting them. `scripts/local_models.py`
downloads all three model tiers sequentially under an exclusive invocation lock,
checks storage, retries temporary failures and records real probe results.

`app/services/model_configuration.py` resolves canonical environment variables
while preserving legacy adapter configuration. It selects a default only from
models that pass a current-memory preflight and both real text/strict JSON probes.
The existing capability diagnostic consumes this configuration; settings report
the resolved active model. Explicit deterministic mode remains available.
The adapter serializes its model requests and sets `keep_alive=0`; script-started
Ollama also uses one loaded model, one parallel request and a 1024-token context.
The local Ollama server remains separate from the single-worker application.

All operational data stays synthetic. Benchmark prompts contain only setup
greetings and a synthetic JSON object. No agent decision policy, source tool,
broker team assignment or investigation execution was added. See
[SETUP_REPORT.md](SETUP_REPORT.md) for measured hardware, actual installations,
inference limits and the deliberate preservation of the running configuration.


## Final review warning

See LIMITATIONS.md, TEST_REPORT.md and COMPLIANCE_MATRIX.md. The project is not certified production-ready. Backend simulations exist, but their dedicated frontend and complete SSE control UI are unfinished. Benchmark results are replay-only; 9B initial inference failed; a bounded-context retry passed.
