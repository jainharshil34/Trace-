# Synthetic operational environment

The subsequent reverse-planning stage replaces the fixed tool frontiers below
with declarative backward-chained facts and adaptive minimax discovery. The same
source environment and canonical provenance checks are retained. See
[REVERSE_PLANNING.md](REVERSE_PLANNING.md) for current execution behaviour.

Open http://127.0.0.1:5173/investigations. Select an order, describe the complaint,
choose a model tier, then press **Start investigation**. The unchecked default
uses real local Ollama inference. The checkbox explicitly selects the deterministic
demonstration policy. Execution status polls each second; participating agents,
decisions, tool results, provenance, source findings and follow-up questions are
shown as they become available. Stop prevents subsequent action boundaries and
cancels outstanding collaboration tasks. Browser-local drafts remain separate.

## Stores and data

Startup idempotently initializes five independent SQLite repositories under
`backend/data/operational/`. Each has its own records, metadata, scope fences and
read-only runtime adapter. Operators can control a source snapshot independently;
there is no model-accessible mutation API. Unknown generator versions are refused.
Seed **1042**, version **1**, fixed source time **2026-12-20T12:00:00Z** produce:

| Store | Records |
| --- | --- |
| Retailer | 120 orders, 360 order lines, 120 freshness records |
| Warehouse | 240 parcels, 250 manifests, 240 dispatch records, 120 freshness records |
| Logistics | 700 tracking events, 120 freshness records |
| Product catalogue | 360 product records, 120 freshness records |
| Returns department | 120 return-status records, 120 freshness records |

The existing registry supplies six fictional organisations, Atlas and Meridian
warehouse scopes, and Swift and Orbit carrier scopes. Orders run from ORD-1001
through ORD-1120. Quantity, split/partial fulfilment, incorrect mappings, missing
events, duplicate events, contradictory manifests, delays, unconfirmed possession,
unavailable snapshots, disputed deliveries and returns are represented. These are
static fictional snapshots; the tools do not claim current external status.

ORD-1042 contains keyboard and mouse in P1 and headphones in P2. P1 has a delivery
scan; P2 has only label creation. ORD-1043–1050 respectively exercise partial
fulfilment, missing tracking, delay/multiple quantities, incorrect mapping,
duplicates/conflicts, warehouse handoff without carrier confirmation, delivery
scans, and disputed delivery. ORD-1051 includes a received return; ORD-1052 has an
unavailable carrier snapshot; ORD-1053 has stale/conflicting records.

## Agent tools and provenance

`SourceTools` registers get_order_details, get_order_lines,
get_product_information, get_packing_manifest, get_parcel_mapping,
get_dispatch_record, get_tracking_events, get_return_status and
get_source_freshness. Each call checks active registered identity, owner scope,
an allowlisted tool and existing permission rules. Warehouse/facility owners may
inspect their own packing, mapping and dispatch records; carrier owners cannot
read another carrier's events. Repositories use parameterized read-only queries.
The runtime never gives the model filesystem, SQL, shell or HTTP tools.

Evidence contains its ID, agent, order, tool, result status, original record IDs,
owner scope, source, adapter version, source observation time, retrieval time,
freshness and synthetic marker. Missing/unavailable sources return explicit
unknowns. Observations persist in EvidenceRecord; full execution snapshots and
case-local agent memories persist in AuditEvent. No new application-table
migration or dependency installation was necessary.

## Execution and verification

Order-linked cases use OperationalRuntime, extending the existing LangGraph
decision/execution graph. Complaint categories establish a bounded source-check
frontier. Available scope-compatible agents and remaining tools determine the
next options. Qwen selects a strictly validated option; backend permission and
broker checks still apply. This is constrained model planning, not unrestricted
autonomy. Partner choices are not fixed by participant name or order ID.
Requests, accepts and declines use the existing signed broker and persistent
owner inboxes. Evidence is shared as validated case findings, not other owners'
raw stores. A live run can stop, decline, escalate or hit its step limit.

Generic comparisons deduplicate event IDs, retain conflicting manifests, compare
quantities, distinguish packing mappings from delivery scans, and distinguish
label creation from confirmed carrier possession. Findings cite observation IDs.
Completion means the requested checks finished, including explicit unknowns; it
does not establish customer receipt or resolve all disputes. Source-derived
follow-up questions differ for possession, returns/refunds, quantity differences,
delays and disputed delivery. These questions are deterministic policy prompts.

The initial real model run incorrectly described packing as delivery in its short
proposal prose. Model prose is now retained in the decision ledger as
`model_proposal_explanation`, separately from the backend's factual/policy
explanation. It is never used as verified evidence or signed factual content.
The UI displays the backend explanation and actual model-selected action.

`backend/evaluation/heldout_labels.json` is evaluator-only. Application code does
not import it, repositories do not mount it, and no agent tool can request it.
Tests read labels only after investigations finish. A renamed-order fixture
proves the interpreter derives results from records rather than order IDs.
This is application-level isolation in the trusted local prototype, not separate
OS sandboxes for hostile agent code.

## Actual end-to-end checks

Real Qwen3.5 2B runs completed in isolated temporary workspaces:

| Complaint | Actions | Tools | Model latency sum |
| --- | --- | --- | --- |
| Missing headphones, ORD-1042 | 10 | order details/lines, packing manifest, parcel mapping, tracking | 28.820 s (initial run) |
| Return/refund, ORD-1051 | 5 | order details, return status | 8.939 s |
| Wrong product mapping, ORD-1046 | 9 | order details/lines, catalogue, packing manifest | 19.255 s |

Missing-item and mapping runs recruited different warehouse/catalogue paths;
returns recruited the returns owner. Findings and follow-up questions differed.
An additional real ORD-1042 repeat accepted warehouse collaboration but declined
the carrier request and safely escalated after eight decisions. This terminal
refusal is retained in `.tooling/operational-real-missing-final.json`; it is not
reported as a completed investigation. Local-model choices are not guaranteed to
complete every run, even with identical source records.
Full ledgers are ignored local QA artifacts in `.tooling/operational-real-*.json`.
Reproduce a real run from backend with:

```powershell
.\.venv\Scripts\python.exe probe_operational.py
.\.venv\Scripts\python.exe probe_operational.py --order ORD-1051 --complaint 'Check return status and refund'
```

Add `--demo` for an explicitly labelled deterministic run. Each probe creates an
isolated temporary environment, preserving the running workspace. Model loading
and latency depend on available host resources; ADVANCED was not exercised here.

Validation: **73 backend tests passed in 45.78 s**, **19 browser tests passed in
53.9 s**, strict TypeScript and production build passed. Browser coverage includes
an actual UI-created scoped demonstration, correct ORD-1042 findings and mobile
overflow checks. Desktop/mobile screenshots were saved and inspected. Existing
third-party React compiler and host colour-environment warnings remain nonfatal.

Final backend rerun with the additional terminal-refusal regression: **74 passed
in 35.93 s**. The final service reload also passed the real UI demonstration test
again in 5.2 s and persisted its five source observations.

Known boundaries: complaint routing currently uses documented keyword policies;
there is no general semantic planner or persistent unattended job scheduler.
Restarted runs can resume by invoking step/run on their saved ID. Facts and
provenance persist, but verified observations do not automatically award agent
reputation. ModelManager and the legacy capability diagnostic still use separate
request locks. No production tenancy or external operational integration is claimed.
