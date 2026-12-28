# Reverse evidence planning and adaptive discovery

The subsequent professional-memory stage replaces the earlier empirical-history
tie signal with capability-specific Beta evidence and then verified directed pair
history. Minimax/field suitability still takes priority, current source authority
is unchanged, and investigation hypotheses still have no invented probabilities.
See [PROFESSIONAL_TRUST.md](PROFESSIONAL_TRUST.md) for current reliability semantics.

Open **http://127.0.0.1:5173/investigations**, select a synthetic order and start
an investigation. The live board displays the objective, compatible compound
hypotheses, missing facts, collaborators, next question, partner selection basis,
verified records, contradictions, supported conclusions and a React Flow graph.
The demonstration checkbox explicitly selects deterministic decisions. Leaving it
unchecked invokes the installed Qwen3.5 model; it may accept, decline or escalate.

## Four-state facts and declarative rules

`backend/app/evidence/rules.py` defines Pydantic facts and immutable rules.
The ontology includes all eleven requested predicates: ORDERED, PACKED,
PARCEL_MAPPED, SPLIT_SHIPMENT, DISPATCH_RECORDED, CARRIER_POSSESSION_CONFIRMED,
IN_TRANSIT, DELIVERY_RECORDED, CONTENTS_DISPUTED, RETURN_INITIATED and
RETURN_RECEIVED. PRODUCT_IDENTIFIED additionally supports catalogue objectives.
Facts are grounded to an order, an order/SKU, or an individual parcel. Different
SKUs are independent; conflicting quantities for the same SKU remain conflicting.

| Support present | Opposition present | Logical state |
| --- | --- | --- |
| No | No | UNKNOWN |
| Yes | No | SUPPORTED |
| No | Yes | CONTRADICTED |
| Yes | Yes | CONFLICTING |

Support/opposition lists contain actual graph references. Missing records,
unavailable sources and absent scans never produce opposition. A customer
complaint supports that a dispute exists, not that its allegation is true.
Positive facts concern the authoritative recorded snapshot, not an omniscient
claim about physical reality. Stale-source metadata and rule limitations remain
visible with their original observations.

Each of the fifteen rules declares its ID, premises, accepted evidence types,
source authority, derived facts, eligible tools, condition, limitations and
alternative valid support. Trusted deterministic extractors interpret source
records, and the engine enforces the declared fact kind, authority and evidence
type before a rule can assert a fact. Derived rules are evaluated from supported
premises, and backward search recursively expands their alternatives with a
cycle guard.

Examples:

- PARCEL_MAPPED can be supported by the warehouse parcel register **or** an
  authoritative packing manifest. Reading both is unnecessary once the fact is
  supported.
- SPLIT_SHIPMENT requires at least two distinct mapped parcel IDs. One visible
  parcel does not establish that no split exists.
- Carrier possession can be supported by a carrier acceptance record **or** a
  supported carrier transit event. Label creation supplies neither.
- A warehouse dispatch/handoff record alone never establishes carrier acceptance,
  even if its payload claims carrier confirmation.
- A delivery event supports DELIVERY_RECORDED, never PACKED or parcel contents.
- Return receipt can also support return initiation; neither establishes refund.

## Backward planning and useful question discovery

The prior fixed complaint-to-tool lists have been removed from OperationalRuntime.
Objective interpretation selects fact goals, not a retrieval sequence. The
deterministic goal interpreter recognises the current domain vocabulary; it is
not claimed to be a general natural-language understanding system.

For each unresolved fact, the planner traverses producing rules and their
premises, finds missing observation types, groups useful requests by tool and
owner scope, and discovers registered capability holders. Ownership routing is
itself a prerequisite when the source owner is unknown. Owner mappings and
carrier events may reveal new parcels or a different carrier, which expand and
re-ground the requirements immediately.

Eligibility requires the relevant declared capability, matching operational scope,
source tool authority/permission, active registered identity, availability,
contribution permission, collaboration message permissions and task capacity.
Explicit deny takes precedence across tool aliases. Requests carry the selected
scope, including when it is an agent's secondary owned scope. The signed broker
continues to authenticate and enforce task transitions.

An already participating eligible owner can resume work without an unnecessary
new collaboration task. A refusal excludes that owner for the case and discovery
reconsiders alternatives. If all eligible alternatives are blocked, execution
escalates. Terminal stopped/escalated/limited cases release outstanding task
capacity. Identical tool/scope snapshots are not repeatedly requested from different
agents simply because the answer remained unknown.

Before accepting a tool contribution, SourceTools rereads the restricted canonical
source, compares the exact records and provenance binding, and validates structured
record types and quantities. A tampered contribution fails before fact insertion.
Original accepted evidence persists in EvidenceRecord; planning, graph, candidate
sets, choices and case-local memories persist in the SQLite execution snapshots.
Evaluation labels are never imported, mounted or available through agent tools.

## Compound hypotheses and minimax

The hypothesis space is a finite set of compatible Boolean interpretations of
the **currently grounded required facts**. Multiple explanations can coexist;
there is no one-of-N assumption. SUPPORTED and CONTRADICTED constrain a fact;
UNKNOWN and CONFLICTING retain both interpretations. Implications such as
RETURN_RECEIVED -> RETURN_INITIATED are enforced. Evidence conflicts remain
explicit rather than causing logical explosion.

This is an abstraction over the supported ontology, not an exhaustive catalogue
of every physical-world explanation. Discovering additional parcels or SKUs
changes the grounded variable set, so counts before and after that expansion are
not directly comparable. The API labels the representation and returns its exact
count, constraints, fixed facts, unresolved variables and up to twelve example
compound assignments.

For current compatible set H and an eligible question q, the planner calculates:

```text
worst(q) = max |{h in H : h agrees with answer a}|
           over informative complete AND partial authoritative answers a
```

A partial answer constraining one field leaves omitted fields unknown. The exact
worst case over all nonempty partial answers occurs at a singleton constraint:
adding more constraints cannot enlarge a compatible set. The implementation
therefore counts singleton support/opposition sets plus complete answer sets,
without an exponential scan over all missing-field patterns. Compatible sets for
different partial answers may overlap; their sizes must not be added together.
A wholly unknown, missing, conflicting-only or unavailable answer removes no
hypotheses. That uninformative outcome is explicitly shown separately, not
silently converted into a negative answer or an assumed success.

Questions minimise the worst-case count, then minimise requested fields, then
prefer relevant recorded professional reliability, then stable public agent ID
(with tool/scope as final deterministic ordering). Reliability considers only
correctly linked, verified/rejected completed-task contributions for the relevant
capabilities. Ranking uses their signed outcome balance; unrated agents are
neutral and are not assigned a fabricated success probability. Empirical counts
and the observed verified share are labelled as history, not predictive certainty.

Exact enumeration is bounded at eighteen unresolved variables. Above that limit,
the API returns no invented count/score, explains why exact minimax is unavailable,
and falls back to field cost, relevant history and stable identity. Every received
answer rebuilds the grounded facts, hypotheses and eligible questions. The model
cannot override that deterministic selection or turn its commentary into facts.

## Evidence graph and board

The engine constructs a NetworkX MultiDiGraph with AGENT, SOURCE_RECORD,
OBSERVATION, FACT, CLAIM and CONCLUSION nodes. Typed relations are SUBMITTED_BY,
DERIVED_FROM, SUPPORTS, CONTRADICTS, SUPERSEDES and DEPENDS_ON. Source nodes retain
the original domain, owner scope, record ID, data, observation time, adapter
provenance and retrieval metadata. Derived claims cite the actual rule metadata
and premise nodes. Only explicit same-authority, same-subject source supersession
can retire an older observation; the original record remains visible in the graph.

The browser uses the persisted graph directly. Its layout is visual arrangement,
not an inferred relation. Users can pan, zoom, filter node types, inspect selected
node provenance, inspect four-state facts/rules, expand hypothesis examples and
review minimax compatible answer sets and rejected candidate reasons. All values
come from the current case snapshot and registered owner state, with no seeded
progress, invented trust scores or estimated probabilities.

Read APIs:

| Endpoint | Result |
| --- | --- |
| `GET /api/autonomy/cases/{case_id}` | Full current case, including `planning` |
| `GET /api/autonomy/cases/{case_id}/graph` | Actual persisted typed graph |
| `GET /api/autonomy/rules` | Declarative rule catalogue |

The existing create, step, run and cancel endpoints remain compatible. Model
context contains bounded own-source samples, shared validated findings and the
selected question; full minimax tables and signed envelopes remain in persistence
and the board. No private model reasoning is displayed.

## Actual verification and demonstrations

Final backend regression: **97 passed in 70.27 seconds**. Frontend strict
TypeScript and production build passed. The complete nineteen-test browser suite
passed, including live initial/final hypothesis counts checked against the API,
an actual UI-created run, fact filtering, graph node inspection, correct ORD-1042
unknowns and mobile overflow checks. Ruff passed. Desktop/mobile screenshots were
saved and visually inspected. Existing third-party compiler and host colour
warnings remain nonfatal. Existing installed dependencies were sufficient.

Real Qwen3.5 2B demonstrations completed for missing headphones, conflicting
packing/delivery records, and a return/refund objective. Full ledgers and logs
are ignored local artifacts `.tooling/reverse-*.json` and `.log`. The final
partial-answer-aware ORD-1042 run performed nine decisions using order lines,
owner routing, **tracking before packing**, and finished with four compatible
interpretations: possession and delivery for P2 remain unknown. It used 24.308 s
of measured model-request time and produced a graph of 67 nodes and 93 edges.
Earlier complete-answer-only development runs are retained separately and are
not evidence of the final partial-answer score.

The final partial-answer-aware repeats also completed ORD-1047 in nine decisions
(24.597 s model-request time, twelve compatible interpretations) and ORD-1051 in
five decisions (9.063 s, one interpretation of the requested recorded facts).
The latter establishes return receipt, not refund. These ledgers are
`reverse-final-conflicting.json` and `reverse-final-returns.json`. PowerShell
classified redirected INFO logging on stderr as NativeCommandError for those
shell invocations; the retained API ledgers show completed execution. A subsequent
nonredirected return probe was run to verify the normal command exit separately.

An initial real run reached an Ollama HTTP 400 response after long planning tables
and signed history were included in context. It safely escalated. Context was
bounded and subsequent full real runs succeeded. A historical fixed-length
refusal test was updated to refuse by action semantics, since discovery now tries
alternative owners; no test assumes a participant sequence.

Regression coverage includes all four logical states, independent/overlapping
explanations, explicit negative facts, alternative support, original provenance,
supersession, authority denial, canonical tampering, exact minimax counts for
partial answers, neutral unrated history, relevant-history partner changes,
capacity/availability, explicit-deny aliases, secondary scopes and a split-carrier
case where the missing default-carrier records trigger owner-mapping discovery
and a subsequent request to the alternative carrier.

The system remains a trusted local synthetic prototype. Rules and source contracts
need extension for additional domains. It has no hostile-code OS isolation,
unattended persistent worker or automatic reputation awards, and the legacy model
diagnostic still has a separate request lock. Completion means no further useful
eligible snapshot question remains; it can retain genuine unknowns or conflicts.

Implementation API references: [NetworkX MultiDiGraph](https://networkx.org/documentation/stable/reference/classes/generated/networkx.MultiDiGraph.__init__.html)
and [React Flow theming](https://reactflow.dev/learn/customization/theming).
