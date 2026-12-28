# TRACE status

## Current stage - counterfactual evidence sandbox

Implemented **What would change this answer?** at `/sandbox` and
`/investigations/{case_id}/sandbox`, with completed-case selection, a premium
original/temporary split view, canonical evidence selection, batch or individual
withdrawal, Restore, provenance inspection and current authorised collaborator
proposals. Completed investigation rows and new runs link directly to the lab.

The branch reads a deep copy of the accepted case snapshot. It never saves an
investigation, invokes tools or a model, dispatches messages, or modifies source
records, historical interactions, professional memory or reputation. Strict IDs
and snapshot hashes bind requests to their original evidence. Tests compare every
workspace table, all five source-store hashes, the original case and reputation.

AND/OR proof circuits and inclusion-minimal positive evidence sets deduplicate
original observations, repeated receipts and duplicate carrier events. Explicit
SKU-to-parcel attribution prevents tracking from substituting for product mapping.
Source-connected incremental extraction is compared against a separate full
EvidenceEngine oracle on every response. Frozen grounding preserves unknowns;
affected dependency closure and all impact counts come from actual graph/fact diffs.
Exact sufficient-set claims are bounded; conflicts/supersession and path limits
are explicitly labelled. Full oracle validation is not a performance benchmark.

The actual ORD-1042 probe withdrew the headphones manifest: 14 supported
conclusions survived, 4 were withdrawn and 4 became unknown. The order, P1 delivery
and independent P2 tracking remained. PACKCHECK/get_packing_manifest was proposed.
Restore recovered original facts and zero affected nodes/edges; original case and
reputation were unchanged. Actual API snapshots are `.tooling/sandbox-demo.json`.

The dedicated sandbox suite passed 19 tests, including exhaustive bounded subset
checks, redundant/overlapping support, duplicate aliases, supersession, all-support
withdrawal, additional cases, permissions, immutability and proof limits. Existing
regressions also exposed a pre-existing latest-40 memory view that could hide old
demonstrated capabilities after repeated runs. Added read-only category filtering
and pagination, a backend regression and live UI coverage; no competence credit is
replayed. Mobile graph resize/refit is verified with actual node bounds.

Frontend TypeScript/production build and Ruff passed. Alembic remains at
0003_professional_memory with no schema drift. Existing installed dependencies
are compatible; no new packages or migration were required. Desktop/mobile
screenshots are saved and inspected. Full final regression results are recorded
in the verification section of `docs/COUNTERFACTUAL_SANDBOX.md`.

Final complete regressions: **132 backend tests passed** and **23 browser tests
passed**. The application is running with the final sandbox and memory fixes.

See [COUNTERFACTUAL_SANDBOX.md](docs/COUNTERFACTUAL_SANDBOX.md) for APIs, exact
semantics, reproduction and boundaries. Earlier stage sections follow as history.

## Current stage — persistent professional memory and capability reputation

Implemented capability-specific Beta distributions with alpha=1+verified successes,
beta=1+verified failures, posterior means and SciPy equal-tailed 95% credible
intervals. Zero-work capabilities display **UNPROVEN**, with null measured display
scores/intervals; mathematical prior parameters are explicitly labelled prior-only.
Identity, authority, competence, reliability, experience, information usefulness
and source quality are separate dimensions.

Accepted work is staged and assessed through an evidence-linked ledger. Correct
informative source work earns only its assigned capability. Verified incorrect
accepted structured claims add failures. Inability and cancellation are neutral;
accurate contradiction reports are not misconduct; unresolved claims remain
pending. Unsupported reviews and legacy status flags cannot create competence.
One case/agent/capability work unit cannot receive repeated credit. Canonical
fingerprints also suppress repeated equivalent snapshot credit across new cases.
BEGIN IMMEDIATE transactions, unique work/credit/request keys and immutable final
assessments keep counters, history, relationships and memory atomic/idempotent.
Startup reconciliation recovers committed terminal cases interrupted before grade.

Professional relationships retain requester, contributor, capability, verified
count, outcomes, last verified interaction and evidence references. Pair history
breaks ties only after question suitability, field cost and relevant capability
evidence. A regression gives both warehouse candidates Beta(2,1) and demonstrates
that previous verified work with the requester changes the later selection.

Persistent memory includes demonstrated capabilities, prior outcomes, source
limitations, scoped unresolved responsibilities and verified experience. Memory
is owner-bound and advisory; current verified source facts and permissions always
win. The fact engine never treats memory as source evidence.

The `/trust` route is now a live Trust Intelligence dashboard: capability scores,
credible intervals, evidence volume, timelines, before/after changes, inspectable
professional graph, source availability/freshness/conflict indicators, explanations
and memory. Source truth is labelled UNPROVEN absent independent verification.
Directory/profile demonstration and network history are now assessment-gated;
manual legacy review flags/linear scores do not bypass the ledger.

Actual checks: **112 backend tests passed in 101.59 s**, including fifteen new
professional tests; **20 browser tests passed (1.1 min)**; strict TypeScript/build
passed; Ruff passed. The professional browser test also passed in **5.6 s** after
final accessibility, graph inspection and layout refinements. It compares real
posterior/interval values to the API, tests UNPROVEN rendering, opens relationship
evidence/history, checks persistent memory and mobile overflow. Existing upstream
compiler and host colour warnings remain nonfatal.

An actual script-owned service restart preserved **5 verified capability outcomes,
13 capability rows, 3 professional relationships and 26 memory records** exactly
in before/after snapshots. These are measured snapshot counts, not seeded or fixed
dashboard values; later browser runs add neutral history/memory. Restart tests also
exercise interrupted terminal-case assessment and prove no duplicate credit.
The live app remains http://127.0.0.1:5173/trust.

Alembic revision **0003_professional_memory** adds five tables (20 application
tables total); head and no schema drift verified. Preserved a SQLite backup at
ignored `.tooling/pre-professional.sqlite3` before migrating the real workspace.
All required packages were already installed and compatible, including SciPy;
dependency lockfiles remain unchanged.

Changed paths: backend/app/trust/{models,professional,dashboard}.py;
backend/app/api/{professional,registry}.py; backend/app/agents/registry.py;
backend/app/discovery/planner.py; backend/app/orchestration/operational.py;
backend/app/{main,database/models,database/session}.py;
backend/app/database/migrations/versions/0003_professional_memory.py;
backend/tests/{test_professional,test_reverse_planning,test_registry,test_migrations}.py;
backend/probe_professional.py; frontend/src/pages/{trust-intelligence,agent-directory}.tsx;
frontend/src/features/agents/profile-drawer.tsx; frontend/src/{App.tsx,styles/console.css};
frontend/tests/{trust,registry}.spec.ts; docs/{PROFESSIONAL_TRUST,FRONTEND,REVERSE_PLANNING}.md;
README.md; ARCHITECTURE.md; STATUS.md; AI_LOG.md.

Actual corrections: strengthened old tests that treated a bare legacy verified
flag as professional evidence; updated migration-head expectations; replaced
browser assumptions of permanently empty history with live API comparisons; added
explicit filter labels after the new browser test timed out on a nested-label
selector; corrected a PowerShell string-edit quoting issue before the successful
TypeScript build; reapplied a rejected patch after inspecting Ruff-reordered
imports. None of these attempts was reported as a pass.

Read [PROFESSIONAL_TRUST.md](docs/PROFESSIONAL_TRUST.md) for exact grade units,
assumptions, duplicate rules, APIs and reproducible restart checks. Scores concern
bounded accepted source/claim correctness, not general intelligence, physical-world
truth or a permission grant. Final outcomes are immutable; no appeal/reversal UI
or production tenant isolation is claimed. Existing generic legacy collections
remain historical; the professional ledger is authoritative.

The previous stage reports below are historical.

## Current stage — reverse evidence planning and adaptive collaborator discovery

Implemented Pydantic four-state facts for all eleven requested predicates, plus
catalogue identity, and fifteen declarative rules with premises, evidence types,
authority, derived claims, limitations and alternative valid support. Backward
search now replaces fixed tool lists in OperationalRuntime. Each validated answer
re-grounds facts, preserves conflicts and recalculates unresolved requirements.

The discovery engine filters capability holders by source ownership, permissions,
active identity, availability, message policy, capacity and prior refusal. It
ranks useful questions using exact worst-case compatible-hypothesis counts over
both complete and partial informative answers, then requested fields, relevant
verified/rejected professional history and stable public identity. Unknown
answers never become negative evidence, and no probability estimates are used.
Exact minimax is explicitly unavailable above eighteen unresolved variables;
field cost/history/identity remain deterministic fallback criteria.

Source contributions are compared with their canonical scoped repositories and
validated for payload structure before facts are inserted. Explicit denies cannot
be bypassed through a tool alias. Secondary owned scopes and discovered alternative
carriers are respected by both broker messages and tool execution. Refusal triggers
re-discovery when alternatives exist. Terminal stopped/escalated/limited cases
release outstanding collaboration capacity.

NetworkX now builds the six requested node types and seven typed relation kinds.
Original source records, scopes, times, data and rule/premise references persist.
The React Flow board reads actual case state: objective, compound hypotheses,
missing facts, collaborators, next question, selection basis, verified records,
contradictions and supported conclusions. Users can filter graph types, pan/zoom,
inspect provenance, review four-state facts/rules and inspect minimax answer sets.
Graph/rule read endpoints are available under `/api/autonomy`.

Actual final checks: **97 backend tests passed in 70.27 s**, **19 browser tests
passed (1.1 min)**, strict TypeScript and production build passed (1.91 s), Ruff
passed. Browser coverage compares displayed initial/final hypothesis counts and
the proposed question against live API state, creates a real demonstration,
inspects graph nodes, filters fact nodes and checks mobile overflow. Screenshots
were visually inspected. Existing compiler/colour warnings remain nonfatal.
All dependencies were already installed; no lockfile changes were needed.

Real final partial-answer-aware Qwen3.5 2B runs completed:

| Case | Decisions | Model-request time sum | Remaining compatible interpretations |
| --- | --- | --- | --- |
| ORD-1042 missing headphones | 9 | 24.308 s | 4; P2 possession/delivery UNKNOWN |
| ORD-1047 conflicting packing/delivery | 9 | 24.597 s | 12; contradictions retained |
| ORD-1051 return/refund | 5 | 9.063 s | 1 for requested recorded facts; refund not established |

The final missing-item run selects tracking **before** packing and avoids a
redundant parcel-register read. Tests also change existing evidence to change the
next question, improve relevant history to change the selected partner, and move
P2's events to another carrier to trigger owner-mapping discovery and the correct
alternative carrier. Independent/overlapping explanations, negative/conflicting
facts, neutral unknowns, authority denial, tampering, capacity, alias denial and
supersession are covered.

Changed paths: backend/app/evidence/{rules,engine,hypotheses}.py;
backend/app/discovery/planner.py; backend/app/orchestration/{operational,runtime}.py;
backend/app/sources/tools.py; backend/app/api/autonomy.py;
backend/tests/{test_reverse_planning,test_operational}.py;
frontend/src/components/{investigation-board,operational-investigation}.tsx;
frontend/src/styles/console.css; frontend/tests/z-operational.spec.ts;
docs/{REVERSE_PLANNING,FRONTEND,OPERATIONAL_ENVIRONMENT}.md;
README.md; ARCHITECTURE.md; STATUS.md; AI_LOG.md.

Actual corrections: updated the old fixed-length refusal mock for adaptive
re-discovery, bounded model context after an initial real run received HTTP 400
and safely escalated, and included partial answers in the minimax worst case.
Two patches were rejected on duplicate/stale contexts before writing and reapplied
after inspection. Redirected INFO stderr caused a PowerShell NativeCommandError
for two completed probes; their persisted API ledgers were checked and the return
probe repeated without redirection. All intermediate attempts remain in ignored
`.tooling/reverse-*` artifacts; no failed attempt is counted as a successful run.

The running app remains at http://127.0.0.1:5173/investigations. Planning and graphs
persist in the existing SQLite snapshots; no application schema migration was
required. [REVERSE_PLANNING.md](docs/REVERSE_PLANNING.md) explains exact semantics,
measured examples and limits. Objective-to-fact interpretation currently uses
domain vocabulary rules; the hypothesis space is a finite abstraction of grounded
facts, not all possible physical explanations. Discovering more entities expands
that space. No unattended persistent worker, automatic reputation awards,
hostile-code OS isolation or production tenancy is claimed. The legacy diagnostic
still uses a separate model request lock.

The previous stage reports below are historical.

## Current stage — synthetic operational environment

Implemented five separate seeded SQLite repositories with read-only scoped
adapters: **120 orders, 360 lines, 240 parcels, 250 packing manifests, 240 dispatch
records, 700 tracking events, 360 catalogue rows and 120 return-status rows**.
Each source also contains 120 freshness/availability records. Seed 1042 and
versioned initialization make generation repeatable and preserve existing stores.

All nine requested agent tools return structured provenance, check active owner
identity and permissions, and suppress unavailable records. Order-linked LangGraph
execution uses complaint-driven tool frontiers and model-selected owner-scoped
proposals, signed collaboration, persisted evidence, deterministic comparisons,
explicit unknowns and evidence-derived follow-up questions. Evaluation labels
live outside application adapters and prompts. ORD-1042–1050 and a renamed-order
fixture are exercised without order-ID-based conclusion logic.

The Investigations page now has order selection, complaint, available record
metadata, execution tier, start/stop, live state, participating agents, decision
results and findings. Browser-local drafts remain separate. Application:
http://127.0.0.1:5173/investigations.

Three real Qwen3.5 2B investigations completed: missing headphones (10 actions,
28.820 s model-time sum), return/refund (5 actions, 8.939 s), wrong product mapping
(9 actions, 19.255 s). Their tool/partner paths and questions differ. An additional
real missing-item repeat declined carrier collaboration and safely escalated;
that run is retained and is not counted as completed. Initial model prose
confused packing and delivery; it is now separately labelled unverified and
cannot become a factual finding or signed factual message.

Checks: **73 backend tests passed in 45.78 s**, **19 browser tests passed in
53.9 s**, production build/typecheck passed, Ruff passed. After final service
reload the new browser end-to-end test passed again in 5.2 s. All previous tests
are retained; the foundation settings assertion now reflects actual execution.
No extra dependencies were needed. Existing nonfatal compiler/colour warnings
remain. See [the operational guide](docs/OPERATIONAL_ENVIRONMENT.md).

Changed paths: backend/app/sources/{__init__,generate,repository,tools,verification}.py;
backend/app/orchestration/{runtime,operational}.py; backend/app/{main,api/autonomy,
schemas/api}.py; backend/tests/{test_operational,test_foundation}.py;
backend/{probe_operational.py,evaluation/heldout_labels.json}; frontend/src/
{components/operational-investigation.tsx,components/investigation-draft.tsx,
pages/investigations.tsx,pages/settings.tsx,styles/console.css};
frontend/tests/z-operational.spec.ts; README.md; ARCHITECTURE.md; STATUS.md;
AI_LOG.md; docs/{AUTONOMY,FRONTEND,OPERATIONAL_ENVIRONMENT}.md.

Actual corrections: fixed an unavailable-source test that selected the wrong
carrier owner, replaced ambiguous timestamp/UUID snapshot ordering with SQLite
insertion ordering, updated an obsolete settings assertion, and scoped a new
browser text assertion to its findings list. Main source databases and browser
demo investigations are local generated state; real-model probes use isolated
temporary databases. Desktop/mobile QA screenshots and full real ledgers are
ignored `.tooling/operational-*` artifacts. No Git repository exists here.

Remaining boundaries: keyword policies constrain tool frontiers; this is not a
general semantic planner. Case reads/steps support restart continuation, but no
unattended job scheduler exists. Source observations do not award reputation.
ModelManager and the legacy diagnostic retain separate inference locks. Agent
isolation is through trusted local adapters, not hostile-code OS sandboxes.

The sections below are historical implementation-stage reports.

Final backend rerun including an explicit operational refusal test: **74 passed
in 35.93 s**. Ruff recheck passed. The running workspace contains five persisted
observations from the final browser-created demonstration. Source tools have no
evaluation-label repository or read path.

## Latest work — autonomous execution prototype

Implemented ModelManager, strict proposals, LangGraph decision/execution nodes,
SQLite audit snapshots, bounded step/run/cancel APIs, signed collaboration dispatch
and a Settings execution panel. See [AUTONOMY.md](docs/AUTONOMY.md) for actual
behavior and substantial incomplete requirements; this does not complete Prompt 4.
Initial validation: 58 backend tests passed, TypeScript/production build passed,
real Qwen3.5 2B proposal returned in 9.923 seconds. Browser run initially failed
because services were absent; after startup 17/18 passed, exposing duplicate
capabilities from real model output. Added stable capability deduplication.

Final verification: **59 backend tests passed in 15.54 s**, including denied
tools and signed request/decline persistence; **18 browser tests passed in
51.6 s** after restarting the owned services to load the backend fix. Frontend
build passed with the existing third-party directive warning. Application remains
available at http://127.0.0.1:5173/settings.

Changed: backend/app/{services/model_manager.py,services/local_ai.py,
orchestration/runtime.py,api/autonomy.py,main.py}, backend/tests/test_autonomy.py,
backend/probe_autonomy.py, frontend/src/{components/autonomy-console.tsx,
pages/settings.tsx}, docs/AUTONOMY.md, STATUS.md, AI_LOG.md.

Next gate: complete trusted sources, verification, responsibility scheduling,
clarification resumption, transactional cancellation and full behavior tests.

## Current stage — environment installation and local models

Completed **2026-12-28, Asia/Calcutta**. Full hardware, package, command and
inference evidence is in [SETUP_REPORT.md](SETUP_REPORT.md). This stage stops at
setup; Prompt 4 is not implemented.

Installed standalone Python 3.12.10 and Ollama 0.40.26 on the native Windows host.
Preserved Node 24.14.0, npm 11.9.0, Git 2.48.1, UV 0.10.12 and the existing
Python 3.12.14 environment. Installed all missing requested backend/frontend
packages, updated both locks without changing pre-existing package versions, and
downloaded/actually launched Playwright Chromium 161.0.8219.4.

All three Qwen3.5 models are fully installed: 2B **2,683,396,812 bytes**, 4B
**3,324,173,934 bytes**, 9B **6,550,825,550 bytes**. Downloads were sequential and
disk-checked. Final real text/JSON probes passed for 2B (**7.455 / 7.444 s**) and
4B (**8.133 / 7.800 s**). Saved default is **4B**, with bounded context, serialized
requests and unload-after-request. 9B is downloaded but was not loaded: available
RAM **2.26 GiB** was below the preflight's **2.57 GiB** requirement.

The existing backend/frontend were **not restarted**. Live URLs remain
http://127.0.0.1:5173/overview and http://127.0.0.1:8000/docs. Existing runtime
configuration remains deterministic; saved model settings apply on the next
intentional backend start. Eight agents and Alembic head 0002_registry remain
unchanged. All three service listeners were verified on 127.0.0.1.

### Actual commands and results

| Command | Actual result |
| --- | --- |
| `winget install --id Python.Python.3.12 ...` / `Ollama.Ollama ...` | Installed; standalone Python and Ollama CLI/API independently verified |
| `uv add --directory backend ...` and `uv add --directory backend --dev pytest-asyncio ruff` | Missing requirements installed; existing package versions preserved |
| `npm install zod` / `npm install --save-dev shadcn@4.24.1` | Passed; UI/component source preserved |
| `node node_modules/playwright/cli.js install chromium` | Actual Chromium and headless shell binaries installed |
| `ollama pull qwen3.5:2b`, then `:4b`, then `:9b` | All installed and verified through manifests/digests/show |
| `python scripts/local_models.py benchmark` | Real 2B/4B text and Pydantic JSON probes passed; 9B memory guard recorded |
| `setup.bat` | Full repeat run passed, skipping installed models and reusing dependencies |
| `start.bat` | Passed; healthy existing services reused without restarting |
| `scripts/run-local.bat stop` | Passed; no owned services, existing processes left running |
| `scripts/run-local.bat verify --tests` | Passed 24 imports, dependency checks, Chromium launch, service/model verification and regressions |
| `python -m pytest -q` from backend | Final **54 passed in 10.96 s**, no warnings after cache correction |
| `npm run typecheck` / `npm run build` | Passed; final build **1.45 s**, nonfatal dependency directive warning |
| `npm run test:browser` | Final **18 passed in 37.0 s**, actual downloaded Chromium |
| `python -m app.database.migrate current` / Alembic `check` | **0002_registry (head)** / no new upgrade operations |
| `python -m ruff check <changed Python paths>` | All checks passed |
| PowerShell parser / `bash -n` for each new shell wrapper | Syntax passed; Unix installation not executed |

The verifier's first backend run passed with a cache permission warning. A cache
relocation attempt then triggered pytest's path guard; it was removed. Disabling
the optional cache produced the clean final backend result above. No ACL or
security policy was changed. Details and other corrected setup issues are in
the report and AI log.

### Changed paths

```text
setup.{ps1,bat,sh}
download-models.{ps1,sh}
start.{ps1,bat,sh}
stop.{ps1,sh}
verify-installation.{ps1,sh}
scripts/{environment.py,local_models.py,run-local.bat,run-local.sh}
backend/{pyproject.toml,uv.lock,.env.example}
backend/app/core/config.py
backend/app/api/routes.py
backend/app/services/{local_ai.py,model_configuration.py}
backend/tests/test_model_configuration.py
frontend/{package.json,package-lock.json,playwright.config.ts}
frontend/tests/shell.spec.ts
README.md
ARCHITECTURE.md
SETUP_REPORT.md
STATUS.md
AI_LOG.md
```

Ignored generated state: `backend/.env`, existing dependency environments/builds,
`.tooling/setup/` evidence/logs/lock snapshots, local model weights and user-profile
tool/browser installations. No private key, password or API credential was added.

### Remaining limitations and next gate

- 9B has no inference result because of current free RAM; rerun the benchmark
  when availability changes. Small probes do not measure investigation quality.
- Saved model settings are not injected into the already-running backend.
- Restricted PowerShell policy remains unchanged; tested batch alternatives work.
  Unix installers and missing-tool branches for retained tools remain untested.
- The existing venv still references its preserved local Codex-managed runtime.
- Vite reports a nonfatal third-party React compiler directive warning.
- The workspace has no Git metadata; no repository initialization was performed.
- Autonomous workflows, source adapters, evidence validation, reputation changes
  and the three scenarios remain future product work.

Next gate: setup is complete. Await the next implementation prompt; no Prompt 4
features are included in this stage.

## Previous stage — persistent registry and authenticated identity

Completed on **2026-12-28, Asia/Calcutta**. The running application is available at
**http://127.0.0.1:5173/agents** and **http://127.0.0.1:5173/network**. Backend API
docs remain at **http://127.0.0.1:8000/docs**.

Implemented all fourteen requested models plus the existing SimulationRun,
organization ownership, unique public/internal IDs, complete agent profiles,
declared/demonstrated capability separation, scope permissions, owner availability,
ephemeral Ed25519 identities, persistent signed messages/tasks/inboxes, audit
criteria and verified-history read models. Seeded exactly the eight requested
synthetic candidates across six owners, with distinct source permissions/scopes.

Added Alembic with immutable revisions, transactional legacy import and a schema
drift check. The existing local database was backed up under ignored
`.tooling/pre-registry.sqlite3` before migration. Existing source IDs and records
are preserved; unknown schemas are refused. The application was restarted against
the migrated database: eight candidates remain, with stable IDs and rotated keys.

Directory search and capability/organization/availability/demonstration filters
use persistent endpoints. Profile drawers expose permissions, identity, neutral
reputation and professional history. Custom React Flow nodes are grouped by
organization, support selection/profile inspection and show only actual verified
collaborations or authenticated requests. Initial history/request edges are empty.

### Actual commands and results

| Working directory | Command/check | Actual result |
| --- | --- | --- |
| Root | `uv add --directory backend 'alembic>=1.14,<2'` | Added Alembic 1.20.1 and two support packages; UV lock updated without broad upgrades |
| Root | `uv sync --directory backend --locked --offline --python <detected Python 3.12>` | 63 packages resolved, 62 checked; exit 0 |
| `backend/` | `python -I -c "... configure_mappers(); print('clean import:', len(Base.metadata.tables), 'models')"` | `clean import: 15 models`, exit 0 |
| `backend/` | `python -m pytest -q` | **50 passed in 10.36s** on final run |
| `backend/` | `python -m app.database.migrate current` | **0002_registry (head)** |
| `backend/` | `python -m alembic -c alembic.ini check` | **No new upgrade operations detected.** |
| `frontend/` | `npm run typecheck` | Passed during implementation; also required by every build |
| `frontend/` | `npm run build` | Strict TypeScript passed; final Vite build passed in **1.23s** |
| `frontend/` | `TRACE_BROWSER_PATH=<installed Chrome>; npm run test:browser` | **18 passed in 43.7s** on final run |
| Root | `backend/.venv/Scripts/python.exe scripts/dev.py` | Existing database migrated; both local servers started successfully |
| `frontend/` | `npm run preview` + Playwright against built output | **10 routes**, 0 page errors, 0 console warnings, 8 agents, 6 organizations, 0 relationship/request edges, no mobile overflow |

Executables were the existing project Python environment, detected npm.cmd and
UV installation. Backend coverage includes the previous foundation/model tests
plus trusted registration, owner FK and duplicate rejection, capability filters,
scope policy, local authority boundaries, valid/tampered/expired/unknown identities,
task membership, explicit deny, capacity, exact/conflicting/concurrent duplicate
handling, owner-only inboxes, rotation/revocation, cross-restart message/profile
persistence, provenance gating and recognized/unrecognized database migrations.

All previous 20 backend and 12 browser regressions were retained in the expanded
suites. Expected schema assertions and browser fixtures were updated for the
new registration contract, while preserving their original test intent.

Desktop and mobile screenshots were inspected: `.tooling/registry-directory.png`,
`registry-profile.png`, `registry-identity.png`, `registry-network-final.png`,
`registry-mobile-profile.png`. Inspection caught an avatar flex rule stretching
the profile header and graph padding interpreted as pixels rather than a ratio.
Both were corrected; explicit padding reserves toolbar/minimap space.
The known nonfatal upstream React compiler build directive warning remains.

Final authority review also verified that same-origin local OpenAPI requests can
register organizations, while cross-site and nonlocal requests remain rejected.
The temporary production preview was stopped after QA; the development frontend
and backend were restarted with the final source and remain available.

### Changed paths

- Backend: `pyproject.toml`, `uv.lock`, `.env.example`, `alembic.ini`;
  `app/{main.py,core/config.py,core/errors.py}`;
  `app/database/{models.py,entities.py,session.py,migrate.py}`;
  `app/database/migrations/{env.py,script.py.mako,versions/0001_foundation.py,versions/0002_registry.py}`;
  `app/agents/{registry.py,seed.py}`; `app/identity/keys.py`;
  `app/network/{__init__.py,broker.py}`; `app/api/{routes.py,registry.py}`;
  `app/schemas/{api.py,registry.py}`.
- Tests: `backend/tests/{conftest.py,test_foundation.py,test_registry.py,test_migrations.py}`;
  `frontend/tests/{shell.spec.ts,registry.spec.ts}`.
- Frontend: `src/{App.tsx,main.tsx,types/registry.ts,services/api.ts}`;
  `pages/{agent-directory.tsx,network.tsx,settings.tsx,documentation.tsx}`;
  `features/agents/profile-drawer.tsx`; `features/network/{agent-network.tsx,network-canvas.tsx}`;
  `styles/registry.css`. Removed the obsolete agent-directory placeholder metadata.
- Documentation: `README.md`, `ARCHITECTURE.md`, `STATUS.md`, `AI_LOG.md`,
  `docs/{REGISTRY.md,FRONTEND.md,PS2_CHECKLIST.md}`.

### Trust assumption, limitations and next gate

Registration trusts the local host operator. This is a documented prototype
authority, not production user authentication or tenant/process isolation.
Private keys are in memory only and rotate on restart; revoked identities remain
revoked. Agent signer handoff is internal; no HTTP signing endpoint exists.
Source permissions are enforced by message policy but no operational source read
tools are implemented. A signature never validates a claim or awards reputation.

No autonomous decision policies, task execution, contribution validator, scoring
engine or end-to-end PS scenarios are claimed. Human investigation drafts remain
local until submission/orchestration is implemented. No historical fixtures,
successful cases, contribution scores or relationships were fabricated.

Next gate: owner-specific decision policies and restricted source tools, followed
by supervised discovery/execution and evidence-backed contribution validation.
Preserve registry provenance, scope checks and truthful unknowns throughout.

---

## Previous stage — operational console frontend

Completed the frontend polish stage on 2026-12-27. The existing local application
continues at **http://127.0.0.1:5173/overview** with the same backend on port 8000.
The backend preservation baseline checked **29 source/metadata files: 0 changed**.

Implemented dark graphite and light themes with self-hosted Geist/Geist Mono,
grouped collapsible navigation, a workspace selector, keyboard command/search
palette, source-record dialogs, local investigation drafts, toasts, tooltips,
skeletons, focus management and error boundaries. Added history/documentation
routes, API-backed network/evidence views, polling record activity, investigation
filters and source-aware trust/health sections. No fake operational data was added.

### Actual checks

| Working directory | Command/check | Actual result |
| --- | --- | --- |
| `frontend/` | `npm install @fontsource-variable/geist @fontsource-variable/geist-mono --no-fund --no-audit` | Added 2 packages; npm lockfile preserved and updated |
| `frontend/` | `npm run typecheck` | Passed, exit 0 |
| `frontend/` | `npm run build` | TypeScript passed; final Vite build passed in **1.21s** |
| `frontend/` | `TRACE_BROWSER_PATH=<installed Chrome>; npm run test:browser` | **12 passed in 35.2s** |
| `backend/` | `python -m pytest -q` | **20 passed in 1.53s** |
| Root | SHA-256 comparison with pre-edit backend baseline | **29 files checked, 0 changed**, exit 0 |
| Root | `npm --prefix frontend ls --depth=0` | Dependency tree valid, exit 0 |
| `frontend/` | `npm run preview` and Playwright against port 4173 | **10 production routes rendered**, 0 page errors, 0 external requests, no document overflow; proxied health returned `ok` |

Browser coverage includes all ten routes, real backend connectivity, Ctrl+K and
Enter navigation, persistent themes/sidebar, local draft storage with unchanged
backend counts, API-backed record search, tooltip access, skeleton loading, mobile
navigation, mobile overflow on all routes, offline retries, and refusing to infer
unavailable metrics or complete counts from partial responses.

Screenshots were captured and visually inspected at **1366×768** and **390×844**,
including dark/light themes and collapsed navigation. Ignored QA artifacts:
`.tooling/console-laptop-final.png`, `console-presentation.png`,
`console-mobile.png`, `console-light.png`, and `console-collapsed.png`.

The initial type check caught React Flow 13's changed theme prop; corrected to
the installed API's `forceColorMode`. Browser inspection caught Radix converting
a NavLink class callback to text; replaced it with a concrete class string and
verified the sidebar layout. Vendor chunking removed the size warning without
raising the limit. The known nonfatal upstream `react-compiler-runtime` directive
warning remains. All current-stage failures are corrected.

### Changed paths

- Updated: `frontend/package.json`, `package-lock.json`, `components.json`,
  `vite.config.ts`, `index.html`, `public/favicon.svg`.
- Updated: `frontend/src/{App,main}.tsx`, `hooks/use-workspace.ts`, `stores/ui.ts`,
  `components/{brand,query-state}.tsx`, `pages/{collection,network}.tsx`,
  `features/network/network-canvas.tsx`, and `features/reputation/contribution-chart.tsx`.
- Added: `frontend/src/styles/console.css`, `lib/{navigation,records}.ts`,
  `components/{console-shell,command-palette,investigation-draft,record-dialog,
  activity-stream,investigations-table,system-panels,toasts,error-boundary}.tsx`,
  `components/ui/tooltip.tsx`, and
  `pages/{workspace-overview,investigations,evidence,history,documentation}.tsx`.
- Replaced/removed: `frontend/src/index.css`, `components/app-shell.tsx`,
  `pages/overview.tsx`.
- Updated tests: `frontend/tests/shell.spec.ts`.
- Documentation: `README.md`, `ARCHITECTURE.md`, `STATUS.md`, `AI_LOG.md`,
  and new `docs/FRONTEND.md`.

### Limitations and next gate

Collaboration and verification telemetry remain unavailable and display `—`.
Missing participants/activity fields are explicit. Activity is polled record
creation, not an execution event stream. New Investigation saves local drafts
only; submission/start is not supported by the unchanged backend. Configured
Ollama availability is not assumed or newly probed. The collection API returns
at most 100 records; searches are bounded and complete counts are withheld where
the source data is incomplete. Existing unimplemented agent/scenario behavior
remains unimplemented.

Next gate: agree and implement authenticated agent, collaboration, verification
and investigation-write contracts before enabling execution or replacing unknown
metrics with values. No public deployment or operational integration was added.

---

## Previous stage — application foundation

Date: 2026-12-27 (Asia/Calcutta). Stage: **application foundation complete**.
Gate: clean backend imports, health tests, strict TypeScript check, production
build and browser rendering checks **passed**. This is not a claim that the
eventual social network or investigation engine is complete.

## Implemented

- React/Vite/TypeScript monorepo frontend with Tailwind 4, shadcn/ui configuration,
  local UI source, an official CLI-added Separator, Lucide and Motion.
- All eight routes, responsive navigation, overview, interactive empty React Flow
  canvas, searchable read-only collections and configuration/diagnostic settings.
- Typed API client, TanStack Query server state and Zustand UI state. Failed
  requests show explicit errors, not fabricated zero counts.
- FastAPI/Pydantic backend, environment validation, logging, automatic SQLite
  initialization, request-scoped SQLAlchemy sessions and five empty tables.
- Liveness, database readiness, aggregate counts, read-only lists and safe runtime
  settings endpoints. The frontend connects through a working local API proxy.
- Optional loopback Ollama/Qwen3.5 structured-output adapter. Disabled by default;
  unavailable or invalid responses use explicit deterministic fallback. The
  diagnostic only suggests capabilities and never executes an investigation.
- UV and npm lockfiles, Windows/Unix setup instructions, cross-platform launcher,
  example configuration without secrets, contract, architecture and AI log.

## Actual verification

Test environment: Windows, Node 24.14.0, npm 11.9.0, Python 3.12.14,
UV 0.10.12 and installed Chrome. Executable paths are shortened in this table:
`python` was the project virtual-environment interpreter, `npm` was `npm.cmd`,
and UV was `%USERPROFILE%\.local\bin\uv.exe`. Initial environment
creation used the bundled Python 3.12 executable under the Codex runtime cache.

| Working directory | Command executed | Actual result |
| --- | --- | --- |
| Root | `uv sync --directory backend --python <detected Python 3.12 executable>` | Resolved 60 packages, installed 59 including the backend; `backend/uv.lock` generated |
| `frontend/` | `npm install --no-fund --no-audit` | Installed 116 packages; lockfile generated |
| `frontend/` | `npm exec --yes --package=shadcn@4.24.1 -- shadcn add separator --yes` | Official source component added; dependencies and lockfile updated |
| Root | `uv sync --directory backend --locked --offline --python <detected Python 3.12 executable>` | Successful locked sync; final check: 60 resolved, 59 checked |
| `frontend/` | `npm ci --offline --no-fund --no-audit` | **184 packages installed** from the preserved lockfile/cache |
| `backend/` | `python -I -c "import trace_app; from trace_app.__main__ import main; from app.main import create_app; import sqlalchemy, langgraph, networkx, numpy, scipy, cryptography; print('clean import:', trace_app.__version__, create_app().title)"` | **`clean import: 0.2.0 TRACE`**, exit 0 |
| `backend/` | `python -m pytest -q` | **20 passed in 1.41s** on the final run |
| `frontend/` | `npm run build` | **Strict `tsc --noEmit` passed**; Vite 8.4.6 production build passed in 1.26s |
| `frontend/` | `npm ls --depth=0` | Exit 0; all direct dependencies present with no invalid peer tree |
| Root | `backend/.venv/Scripts/python.exe -m py_compile scripts/dev.py` | Exit 0 |
| Root | PowerShell parser check of `scripts/setup.ps1`; `node -p 'parseInt(process.versions.node)'` | Script parsed; detected Node major **24** |
| Root | `backend/.venv/Scripts/python.exe scripts/dev.py` | Both servers ready; frontend HTTP 200 and backend database readiness HTTP 200 |
| `frontend/` | `TRACE_BROWSER_PATH=<installed Chrome>; npm run test:browser` | **4 passed in 13.4s** on the final run |
| Root | `Invoke-RestMethod` for `/api/health`, `/api/ready` and the frontend-proxied `/api/overview` | Health `ok`, database `connected`, actual empty database counts all zero |
| Root | `netstat -ano -p TCP` filtered to listening app ports | Confirmed **127.0.0.1:5173** and **127.0.0.1:8000** listeners |

Backend tests cover both health routes, persistent/idempotent SQLite startup,
empty collections, actual overview counts, local CORS, rejected remote or
credentialed configuration, input validation and default/unavailable/invalid/
valid local-model outputs using in-process doubles.

Browser tests cover rendering all eight routes with no page exceptions, real
backend connectivity, the fallback diagnostic, mobile navigation without
horizontal overflow, and an explicit retry state on a 503 response. Desktop
(1440 px) and mobile (390 px) screenshots were captured and visually inspected.
They are ignored local QA artifacts in `.tooling/overview-desktop.png` and
`.tooling/overview-mobile.png`.

The initial pytest launcher failed before collection because a Windows path was
incorrectly encoded in PYTEST_ADDOPTS. Removing that override fixed the launcher;
the standard test command then passed. The initial frontend build passed but
warned about a large chunk; route/chart splitting removed that size warning.

The final build retains one nonfatal upstream warning about `use no memo` in
`react-compiler-runtime`. It is not suppressed; both build and browser checks pass.
Playwright also reports the host's harmless NO_COLOR/FORCE_COLOR conflict.

Windows policy blocked execution of the optional `setup.ps1` helper. The script
was parse-checked; the documented manual equivalents succeeded, including the
locked installs. No execution policy was changed. A CIM listener inspection was
denied; `netstat` successfully verified the listeners instead. No application
check remains failing.

The first development session was intentionally stopped by terminating its owned
frontend process. The launcher detected the exit and stopped the backend. The
final launcher was then started with the compatibility `python -m trace_app`
entry point and is serving the URLs below.

## Running application at handoff

- Frontend: **http://127.0.0.1:5173/overview**
- Backend health: **http://127.0.0.1:8000/api/health**
- API docs: **http://127.0.0.1:8000/docs**

The development launcher remains running for the requested local preview. When
running it in your own terminal, Ctrl+C stops both services. No hosting or public
deployment was created.

## Created paths

The workspace was empty at the start of the current request. All source paths
below are new; no previous project was overwritten.

```text
.gitignore
README.md
ARCHITECTURE.md
CONTRACT.md
STATUS.md
AI_LOG.md
docs/PS2_CHECKLIST.md
scripts/dev.py
scripts/dev.ps1
scripts/setup.ps1
backend/.env.example
backend/.python-version
backend/pyproject.toml
backend/uv.lock
backend/data/.gitkeep
backend/trace_app/{__init__.py,__main__.py}
backend/app/{__init__.py,__main__.py,main.py}
backend/app/api/{__init__.py,routes.py}
backend/app/core/{__init__.py,config.py,logging.py}
backend/app/database/{__init__.py,models.py,session.py}
backend/app/schemas/{__init__.py,api.py}
backend/app/services/{__init__.py,local_ai.py}
backend/app/agents/__init__.py
backend/app/discovery/__init__.py
backend/app/identity/__init__.py
backend/app/trust/__init__.py
backend/app/evidence/__init__.py
backend/app/orchestration/__init__.py
backend/app/simulations/__init__.py
backend/tests/{conftest.py,test_foundation.py,test_local_ai.py}
frontend/.env.example
frontend/{package.json,package-lock.json,index.html,components.json}
frontend/{tsconfig.json,vite.config.ts,playwright.config.ts}
frontend/public/favicon.svg
frontend/src/{main.tsx,App.tsx,index.css}
frontend/src/lib/utils.ts
frontend/src/components/{app-shell,brand,empty-state,page-heading,query-state}.tsx
frontend/src/components/ui/{badge,button,card,separator}.tsx
frontend/src/pages/{overview,network,collection,settings}.tsx
frontend/src/features/agents/agent-directory.tsx
frontend/src/features/network/network-canvas.tsx
frontend/src/features/investigations/investigations.tsx
frontend/src/features/evidence/evidence.tsx
frontend/src/features/reputation/{reputation,contribution-chart}.tsx
frontend/src/features/simulations/simulations.tsx
frontend/src/services/api.ts
frontend/src/hooks/use-workspace.ts
frontend/src/stores/ui.ts
frontend/src/types/api.ts
frontend/tests/shell.spec.ts
```

Ignored generated paths: `backend/.venv/`, `frontend/node_modules/`,
`frontend/dist/`, `backend/data/trace.db*`, test caches/results and `.tooling/`.
No credentials, model weights or committed database records were created.

## Remaining limitations and next gate

- Agent registration, authentication, inboxes, capability discovery, execution,
  stop controls for jobs, source adapters, evidence validation, reputation updates
  and three PS scenarios remain unimplemented. The shell labels these boundaries.
- LangGraph/NetworkX/NumPy/SciPy/cryptography are installed and import-checked;
  their future product behavior is not claimed. No cryptographic keys are needed
  yet. The backend APIs are local operator endpoints, not authenticated agent tools.
- No live Ollama instance or downloaded Qwen3.5 model was exercised. Adapter tests
  use in-process doubles. Deterministic operation and unavailable/invalid fallbacks
  are verified. Structured model validity does not prove a factual claim.
- The schema is a foundation; `create_all` is not schema migration. The evidence
  table and reputation events need full policy/domain models before execution.
- The production build is static output only. Deployment, production API proxying,
  migrations and hosted SPA fallback are not configured. Unix setup is documented
  but was not run on this Windows host.
- The original organizer brief was not supplied. Exact scenario names and final
  submission requirements remain unverified in the PS2 checklist.

Next gate: define and test per-owner identities, permissions, isolated inboxes and
restricted tools before enabling agent registration or execution. Reconcile the
original brief's three scenario and submission requirements before implementing
those scenarios. This stage stops at the working application foundation.
