# What would change this answer?

Open [the evidence lab](http://127.0.0.1:5173/sandbox), select a completed
operational investigation, and compare its original and temporary evidence
branches. Completed investigation rows and newly completed runs also link to
`/investigations/{case_id}/sandbox`. The picker pages through saved cases; direct
case URLs are independent of that page.

## ORD-1042 demonstration

1. Open a completed ORD-1042 missing-headphones investigation. If necessary, run
   it from Investigations; the deterministic demonstration checkbox is labelled.
   Real-model and demonstration cases use the same sandbox.
2. Find the P2 packing / product-to-parcel mapping observation containing SKU-3.
   Inspect its provenance, select it and click Withdraw selected.
3. The left pane retains the supported headphones-to-P2 relationship. The branch
   changes it to UNKNOWN and withdraws dependent recorded packing attribution.
   Because this observation is a manifest, other facts supported exclusively by
   that same original observation are also reassessed.
4. The original order and order lines, P1 delivery and independently recorded P2
   tracking observations remain retained. P2 label creation still does not prove
   carrier possession. Tracking alone never supplies product mappings.
5. Evidence required identifies the missing relationship. Discovery proposes an
   eligible warehouse owner and `get_packing_manifest`, subject to current identity,
   scope, permissions, availability and capacity. Nothing is sent or executed.
6. Restore original investigation clears the withdrawals. Facts match the original
   baseline, affected-node/edge counts become zero, and status returns to completed.

A live run recorded **14 preserved conclusions, 4 withdrawn conclusions and 4 new
unknowns**, with PACKCHECK proposed for the scoped packing-manifest tool. These
counts come from that accepted snapshot, not an order-ID rule. Different source
bundles can produce different counts. Runtime code has no ORD-1042 conclusion lookup.

## Read-only boundary

`app/evidence/sandbox.py` deep-copies the accepted case snapshot. Its API never
calls runtime save, a source tool, a broker, a model, contribution assessment,
reputation updates or professional-memory writes. Strict input accepts only
original observation IDs, previous withdrawal IDs and an optional SHA-256 snapshot
binding. Unknown IDs and injected evidence are rejected; changed snapshots return
409. Active, cancelled, non-source-backed and missing cases fail explicitly.

Both panes evaluate the frozen accepted snapshot under the same current evidence
rules. The original pane includes the new product-level attribution view; it does
not rewrite the historically recorded narrative. Fact subjects remain grounded
to the original case even if the last parcel record is withdrawn. An unresolved
question cannot disappear by shrinking the subject universe.

Branches are ephemeral calculations. Reloading or leaving discards selections.
No migration, cloned database, historical interaction, replayed decision or
reputation credit is created. Restore resets a branch; it never writes the case.
Tests snapshot **every workspace table**, hash all five operational SQLite stores,
and compare the full original case and professional scores/history/relationships
before and after open, withdrawal and restoration.

## Facts, AND/OR and sufficient sets

Native facts use the existing four-state EvidenceEngine. Product attribution adds:

| Predicate | Required support |
| --- | --- |
| ITEM_PARCEL_MAPPED | Effective authoritative manifest explicitly associates a positive SKU quantity with that parcel |
| ITEM_PACKING_RECORDED | Ordered SKU **AND** item mapping **AND** supported parcel packing record |
| ITEM_DELIVERY_RECORDED | Ordered SKU **AND** item mapping **AND** supported parcel delivery record |

Parcel delivery attribution is **not proof of actual contents or customer receipt**.
Both panes display that limitation. Explicit zero quantities can contradict a
mapping; omission and withdrawal never become negative evidence. Contradictory
records retain their logical states. Removing opposition can also gain a supported
claim, which appears separately in the impact panel.

Positive proof certificates use OR over alternative support paths and AND over
required observations. Minimal sufficient sets form an inclusion antichain:
duplicate sets and strict supersets are removed. Split shipment requires two
distinct parcel IDs, not two readings of one mapping. A manifest used for both
packing and mapping is one original observation, not two confirmations.

Canonical units combine source authority, owner scope and original record ID.
Carrier events use parcel/event ID too, collapsing duplicate carrier rows and
repeated retrieval receipts. All actual record/receipt IDs, payloads, times and
adapter provenance remain inspectable under each unit. The customer complaint is
independently selectable; an independent retailer dispute record can still support
the dispute if the complaint is withdrawn. Alternative paths do not assert
statistical independence or manufacture confidence scores.

The bounded monotone demonstration has exact minimal sets, tested against full
reevaluation for every retained subset. Contradictory/superseding fragments label
certificates as positive paths rather than promising exhaustive monotone proofs;
four-state validity still uses reevaluation. Above 256 minimal paths, the fact and
its dependants report a limit and no invented or silently truncated exact list.
This is a bounded recorded-evidence system, not a physical-world simulator.

## Incremental recalculation and graph changes

Extraction components group potentially interacting records: order lines by SKU,
manifests by parcel, tracking events by parcel, other kinds by grounded subject,
and the complaint separately. Explicit supersession links join components, so
withdrawing a newer observation correctly reactivates the older one.
Only changed component-cache entries are reevaluated; unchanged components are
reused. Cross-component derivation is then recalculated.

Every response also runs a **separate full EvidenceEngine oracle**. It compares all
native states, support, opposition, values, rules and limitations, then compares
product-level projections and sufficient sets. A mismatch fails closed. Displayed
component counts exclude baseline compilation and this deliberate full validation
pass: they are **not a speed benchmark**, nor a claim that the entire HTTP request
avoids full evaluation.

React Flow renders original observations, AND gates, fact OR gates and conclusions.
Stable semantic IDs align both views. Withdrawn paths remain faded and dashed.
Affected dependency closure includes conclusions preserved by another path;
withdrawn-conclusion counts include only lost SUPPORTED states. Counts and
highlights are actual graph/fact diffs. CSS transitions respond to those changes,
respect reduced motion, and do not simulate unrecorded agent activity. Focused
vertical paths support pan/zoom; full graph mode is available. Mobile panes stack.

Discovery reuses the permission-filtered backward planner. Previously read tool/
scope pairs are reconsidered only when their evidence has been withdrawn. Missing
SKU relationships require an item-bearing manifest; a generic parcel register
cannot falsely close that gap. Relevant professional evidence and relationships
remain tie signals and never supply new facts.

## API and reproduction

| Endpoint | Purpose |
| --- | --- |
| GET `/api/autonomy/completed?offset=0&limit=50` | Page completed source-backed cases |
| GET `/api/autonomy/cases/{id}/sandbox` | Open original and unchanged branch |
| POST `/api/autonomy/cases/{id}/sandbox` | Evaluate temporary withdrawals |

The POST accepts `withdrawn_evidence`, `previous_withdrawn_evidence` and optional
`snapshot_hash`, all using values returned on open. The response includes both
projections, the provenance catalogue, proof graphs, impact, missing evidence,
proposed collaborator, selection explanation and incremental/full comparison.
No private model reasoning or external-service access is involved.

From `backend/`, run `python probe_sandbox.py` against the live app and an existing
completed ORD-1042 case. It verifies withdrawal, preserved records, the proposed
tool, restoration and unchanged case/reputation, saving the three actual API
snapshots to `.tooling/sandbox-demo.json`.

`backend/tests/test_sandbox.py` and `frontend/tests/sandbox.spec.ts` cover independent
alternatives, complete support removal, exact bounded subset proofs, duplicates,
AND dependencies, conflicts/supersession, additional cases, component reuse,
read-only storage, current permissions/availability, malformed input, stale snapshot
binding, live controls, graph highlights, restore, case selection and mobile overflow.
Desktop/mobile screenshots are retained in `.tooling/`.

Installed NetworkX, FastAPI/Pydantic and React Flow dependencies were sufficient;
startup checked compatibility without requiring new packages.

## Final verification

- Full backend regression: **132 passed in 169.92 seconds**; includes nineteen
  sandbox tests and the memory pagination regression.
- Full live Chromium regression: **23 passed in 1.7 minutes**, including actual
  ORD-1042 UI withdrawals, independent support paths, Restore, unchanged reputation,
  case navigation and measured mobile graph-node bounds.
- TypeScript and production Vite build passed. Ruff passed for all changed Python
  modules/tests/probes. The existing upstream React compiler directive warning
  remains nonfatal.
- Alembic remains **0003_professional_memory (head)** with no schema drift.
- The live read-only probe verified incremental/full agreement, independent
  retained records, PACKCHECK's proposed manifest tool, exact restoration and
  unchanged original investigation and professional history. Desktop/mobile
  screenshots were visually inspected after viewport refitting was added.
- Repeated populated runs exposed and fixed the older memory dashboard's latest-40
  cutoff. Validated category filtering and pagination preserve access to earlier
  demonstrated capabilities without changing competence credit or model evidence.
