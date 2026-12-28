# Professional memory and Trust Intelligence

Open **http://127.0.0.1:5173/trust**. The dashboard shows live capability scores,
95% credible intervals, assessment history, verified contribution timelines,
before/after changes, professional relationships, source indicators and owner-bound
memory. Identity, authority, competence, reliability, experience, usefulness and
source quality have separate descriptions and fields. No scores or successful
work are seeded.

## Capability-specific Beta evidence

For each agent/capability:

```text
alpha = 1 + verified successes
beta  = 1 + verified failures
posterior mean = alpha / (alpha + beta)
95% equal-tailed credible interval = scipy.stats.beta.ppf([0.025, 0.975], alpha, beta)
```

Beta(1,1) is the explicitly labelled prior. A capability with zero verified
outcomes displays **UNPROVEN**, no measured score and no measured interval. The API
retains mathematical prior parameters/quantiles with `prior_only: true`, while
`display_score` and `display_interval` are null. Before/after displays use UNPROVEN
rather than suggesting the agent previously had a measured 50% reliability score.

Once assessed evidence exists, the posterior is a model of bounded accepted-work
correctness in that capability. It is not identity assurance, an authority grant,
proof of general intelligence, source truth, guaranteed future correctness or a
probability assigned to an investigation hypothesis. Credible intervals are
Bayesian posterior intervals under this model, not a frequentist guarantee.
For example, one success yields Beta(2,1), mean 2/3 and a broad interval of about
15.8%–98.7%. A success demonstrates relevant capability evidence; failures affect
reliability without inventing positive competence.

## Accepted work and assessment

The assessment unit is **one investigation, agent and assigned capability**.
Several tool reads serving the same capability form one work unit. Different
declared capabilities do not all receive credit for the same observation: the
tool policy assigns the relevant capability. A starter's accepted human objective
can earn source-work evidence without inventing a second agent/requester. Peer
work must belong to an accepted scoped collaboration.

The operational runtime records an evidence-backed pending unit after a canonical
source contribution is persisted and checked. Assessment considers the assigned
question and source-derived facts. A correct informative response, an explicit
refutation or an accurate conflict report can be verified correct work. Ownership
routing can be assessed as bounded canonical routing work. Available records that
cannot establish any requested fact, such as label-only possession answers, remain
honest inability, not evidence of competence or failure.

| Situation | Treatment |
| --- | --- |
| Verified correct accepted work | One success in the relevant capability |
| Structured accepted claim opposite to an unambiguous verified fact | One failure |
| Honest inability or UNKNOWN assertion | Neutral |
| Human cancellation of pending work | Neutral |
| Accurate reporting of contradictory records | Correct work, not misconduct |
| Evidence UNKNOWN, or an unsupported assertion about a conflict | Pending |
| Unstructured/unsupported review | Unsupported; no competence credit |
| Same work unit delivered/reviewed again | Idempotent; no second credit |
| Equivalent canonical snapshot already credited for this agent/capability/outcome | Neutral duplicate; no second credit |

Automatic positive assessment occurs when the source checks finish. Interrupted
or unresolved work stays pending unless neutral cancellation/inability or an
explicit evidence-backed assessment applies. An unresolved business fact can
remain a follow-up responsibility even after an agent correctly reported the
bounded source evidence: successful source reporting does not establish customer
receipt, physical parcel contents, carrier possession or refund.

Cancellation itself never adds positive or negative evidence. Previously final,
verified outcomes are retained; cancellation cannot erase a recorded incorrect
accepted claim. Final assessments are immutable. A later independent accepted
work unit is needed for new evidence; unsupported praise/criticism cannot regrade
an existing final outcome.

The assessment API accepts a structured fact claim and original evidence IDs, not
a caller-supplied verdict, numeric score, alpha or beta. It verifies investigation,
contributor, accepted task/human objective, assigned capability, canonical receipt
and source-backed support/opposition. Customer complaint prose by itself cannot
generate source competence. Current evidence, not memory or reputation, decides
the claim. Original source authority rules still apply.

## Transactional persistence and duplicate prevention

Alembic revision **0003_professional_memory** adds five tables, preserving the
existing fifteen entity tables and their records:

- `professional_work`: accepted unit, proof state, evidence, scope quality and
  usefulness; unique natural work key.
- `capability_trust`: nonnegative verified success/failure counters per capability.
- `professional_events`: immutable assessment history, idempotency key/payload
  binding, before/after parameters and evidence references.
- `professional_relationships`: directed requester/contributor/capability history.
- `professional_memory`: owner-bound demonstrated capabilities, outcomes,
  limitations, responsibilities and verified experience.

Assessment transactions reserve the SQLite writer using BEGIN IMMEDIATE before
reading counters. Event, counter, relationship and memory changes commit or roll
back together. Database constraints enforce one credited event per work unit,
unique canonical credit fingerprint and unique request keys. Reusing a request
key for a different payload returns 409. Concurrent identical requests return the
same event and update the posterior once. Pending, neutral and unsupported events
never change alpha or beta.

Canonical deduplication uses agent, assigned capability, actual source records,
order, tools, scopes and source snapshot times. Retrieval timestamps and new
investigation/request IDs do not create a new copy of the same evidence. The
fingerprint separates verified success and verified failure so an earlier correct
read cannot hide a later demonstrably incorrect accepted claim. This is a bounded
anti-duplication policy, not a claim that all work trials are statistically
independent.

Startup reconciliation settles pending verified units whose case committed as
completed before an interruption during assessment. It does not invent proof,
auto-resolve pending claims or replay old unassessed legacy reviews. Source raw
metadata and legacy `verified` flags/linear reputation events are retained but do
not become Beta credit without the new evidence-backed assessment ledger.

The live database was backed up using SQLite's backup API to ignored
`.tooling/pre-professional.sqlite3` before applying the migration. Alembic reports
the new revision at head and no schema drift. Destructive downgrade is refused.

## Relationships and future selection

Each professional relationship retains requester, contributor, capability,
verified collaboration count, successes/failures, previous assessed outcomes,
last interaction and original evidence IDs. Human-requested starter work does not
fabricate a peer edge. Accurate peer contributions also populate the existing
verified network/professional history through assessment-gated contributions.

Discovery still ranks evidence usefulness first: minimax remaining-hypothesis
count and requested fields. Capability-specific posterior evidence then applies,
with an unrated prior neutral and explicitly UNPROVEN. Among otherwise equal
candidates, relevant directed pair outcomes and verified collaboration count
precede stable public identity. A relationship cannot override current ownership,
authority, availability, capacity, missing evidence or a better question.

The selection regression creates real completed synthetic collaborations so both
warehouse candidates have identical Beta(2,1) evidence. One has previous successful
work with the current requester. That candidate is selected; neutralising only
the pair-history signal restores the other candidate's stable-identity tie win.

## Professional memory

Persisted categories include demonstrated capability, collaboration outcome,
source-specific limitations with scope/tool/as-of time, unresolved scoped
responsibilities and verified professional experience. Accepted tasks are recorded
before source delivery. A human objective retains coordination/follow-up memory.
Evidence references and case IDs connect memory to the original work.

The memory API supports validated category filters and offset/limit pagination;
the dashboard exposes both. Older demonstrated capabilities remain accessible
after more than forty recent responsibilities/outcomes accumulate. Pagination
does not refresh old competence, replay credit or change the bounded inference
summary. A regression verifies category access and disjoint pages of older memory.

Memory passed to the local model is a bounded owner-only advisory summary. The
fact engine never imports memory as evidence. Historical assertions, stale source
limitations and previously earned reputation cannot replace a current verified
record or grant access to another owner's tools. A regression inserts misleading
delivery/possession memory and confirms current P2 facts remain UNKNOWN.

Source quality indicators report actual observed availability, missing/unavailable
responses, stale snapshots and contradictory records. They are distinct from
agent competence. Canonical agreement does not independently establish source
accuracy, which is labelled UNPROVEN without external verification. Information
usefulness reports record/fact references separately from the Beta trial count.

## APIs and verification

| Endpoint | Responsibility |
| --- | --- |
| `GET /api/professional/dashboard` | Live dimensions, scores, intervals, histories, relationships, source indicators and pending work |
| `GET /api/professional/agents/{id}/memory` | Operator-visible owner-specific professional memory |
| `POST /api/professional/assessments` | Trusted local structured claim/inability/review assessment; no numeric verdict input |

Write routes use the existing local-operator authority boundary. This remains a
single-worker, trusted local synthetic prototype, not production tenancy or a
hostile-code execution sandbox. The read-only legacy collection API remains for
historical records; the professional dashboard and assessment ledger are the
authoritative capability model.

Actual checks:

- **112 backend tests passed in 101.59 s**, including fifteen professional tests.
  Coverage includes Beta arithmetic and SciPy quantiles, UNPROVEN priors, correct
  and incorrect accepted work, conflict reporting, no-evidence pending work,
  cancellation, inability, alias/capability boundaries, duplicate fingerprints,
  concurrent idempotency, immutable final outcomes, equal-candidate relationship
  selection, misleading memory, restart persistence and crash-window recovery.
- **20 browser tests passed (1.1 min)**. The new test creates actual source work,
  checks displayed posterior/interval values against the API, verifies UNPROVEN
  rendering, persistent owner memory, graph edges, relationship evidence/history
  inspection and mobile overflow. It also passed separately after final UI polish.
- TypeScript/production build and Ruff passed. The existing upstream React compiler
  directive and host colour-environment warnings remain nonfatal.
- An actual owned-service stop/start preserved **5 verified outcomes, 13 capability
  rows, 3 professional relationships and 26 memory records** exactly in the captured
  comparison. Identity keys rotated independently. Subsequent browser runs create
  additional neutral work/memory; the captured counts describe that verification
  moment, not a hardcoded dashboard total.
- Alembic **0003_professional_memory (head)** and no new upgrade operations.
  Existing SciPy/SQLAlchemy/FastAPI/React Flow dependencies were compatible; no
  additional package installation or lockfile change was required.

Reproduce the live restart check from `backend/`:

```powershell
.\.venv\Scripts\python.exe probe_professional.py --snapshot ../.tooling/professional-before-restart.json
# Intentionally stop/start only the owned TRACE services.
.\.venv\Scripts\python.exe probe_professional.py --compare ../.tooling/professional-before-restart.json
```

The comparison excludes rotating identity IDs and compares actual capability
posteriors, evidence histories, relationships, source indicators and memory.
Snapshot artifacts and desktop/mobile QA images remain ignored in `.tooling/`.

Math/API reference: [SciPy Beta distribution and quantile methods](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.beta.html).
