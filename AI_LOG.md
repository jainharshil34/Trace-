# AI implementation log

## 2026-12-28 - counterfactual evidence branches

- Inspected evidence extraction/derivation, source contracts, backward discovery,
  runtime persistence, professional memory, investigation UI and existing tests.
- Added `app/evidence/sandbox.py`, `app/api/sandbox.py`, `probe_sandbox.py`, dedicated
  backend/browser tests, the React counterfactual page and its visual styles.
  Extended the engine with an optional complaint-inclusion switch (normal default
  unchanged), and discovery with a supplied engine, constrained tools and explicit
  withdrawn tool/scope retries. Runtime execution behaviour remains the default.
- Implemented canonical observation units, duplicate event/receipt aliases,
  original provenance, fixed subject grounding, item mapping/attribution, AND/OR
  certificates, bounded minimal sets, source-connected invalidation, a separate
  full evaluation oracle and real dependency graph diffs. Read-only tests snapshot
  all workspace tables and all five source stores, not just reputation counters.
- Created the live split-screen lab, direct completed-case links, paged case picker,
  evidence selection/search, individual/batch withdrawals, Restore, proof-path and
  provenance inspection, actual impact panels, missing requirements and authorised
  collaborator proposals. CSS animates actual changed states; reduced motion is
  respected. Original narratives are not rewritten by the new attribution view.
- Corrected initial incremental extraction that introduced order-as-parcel unknowns
  after evidence removal; fixed universe grounding now preserves original subjects.
  Fixed graph comparisons to run before adding display annotations, so Restore
  correctly reports zero affected nodes/edges. Added dependency closure so surviving
  conclusions can still be marked affected when an alternative path disappears.
- Visual QA changed the focused proof layout to readable vertical paths and fixed
  nested-route breadcrumbs. Added ResizeObserver refitting and browser assertions
  that actual node bounds remain inside the graph after a mobile viewport change.
- Repeated populated browser runs exposed an existing latest-40 memory limit hiding
  old demonstrated capability rows. Added category filters and pagination to the
  read-only memory API/UI plus a regression with more than forty newer rows. The
  model's bounded advisory memory remains bounded; scores and credit are unchanged.
  Scoped the browser assertion to actual memory rows instead of matching options.
- Ran actual ORD-1042 API open/withdraw/restore. Observed 14 preserved, 4 withdrawn,
  4 new unknowns; PACKCHECK/get_packing_manifest proposed. Checked independent order,
  delivery and tracking evidence and unchanged original/reputation. Retained actual
  API snapshots and desktop/mobile QA images under ignored `.tooling/`.
- Existing NetworkX/FastAPI/Pydantic/React Flow dependencies suffice. Startup checked
  86 compatible Python packages and the npm tree. No migration or new dependency.
  Alembic head/schema checks passed; production build has only the existing upstream
  React compiler directive warning. Final exact verification is documented in the
  counterfactual guide and current status. No fabricated inference or impact counts.
- Limits are explicit: ephemeral branches reset on reload; positive certificate
  exactness is bounded to the monotone demonstration, nonmonotone evidence uses full
  four-state evaluation, and every response deliberately also runs a full oracle.
- Final complete regression: 132 backend tests passed in 169.92 seconds; all 23
  live browser tests passed in 1.7 minutes. Production build, changed-file Ruff,
  Alembic head/schema verification and actual ORD-1042 probe passed. The final
  services remain running at the existing local addresses.

## 2026-12-28 — professional memory, Beta evidence and Trust Intelligence

- Inspected source verification, professional contribution/history gates, discovery,
  identity/authority, persistence, UI and tests. Used installed compatible SciPy,
  SQLAlchemy, Alembic and React Flow; no missing dependency needed installation.
- Added frozen migration 0003 and five professional tables. Backed up the live
  SQLite database before migration, verified head and no schema drift, and kept
  existing rows/legacy history without inventing retrospective competence credit.
- Implemented exact requested Beta counts/means and SciPy 95% quantiles. UNPROVEN
  priors show no measured score/interval. Separated the seven requested dimensions.
- Added evidence-backed accepted-work assessment, canonical/scoped references,
  assigned-capability grading, neutral cancellation/inability, pending unknowns,
  correct conflict reports, unsupported-review rejection and before/after history.
  Final events are immutable, duplicate credits are constrained, and immediate
  writer transactions atomically update counters, events, relationships and memory.
- Added startup reconciliation and tests for the committed-case/unfinished-grade
  crash window. Added owner-only advisory memory summaries and scoped pending
  responsibilities; memory cannot become fact-engine evidence.
- Integrated capability posterior evidence and verified directed pair history into
  future tie selection without overriding evidence usefulness or permissions.
  Tested equal Beta(2,1) candidates and a relationship-only change in the winner.
- Replaced the trust collection screen with the live dashboard, credible intervals,
  histories/timelines, inspectable relationships, source indicators and memory.
  Updated directory/profile/network evidence gates to require actual assessments.
- Old migration/history tests initially failed for expected semantic changes: a new
  head and unsupported legacy verified flags. Strengthened the fixtures/assertions
  rather than importing unverified metadata into the Beta model. Browser tests now
  compare real populated histories instead of assuming an empty workspace forever.
- Fixed explicit accessibility labels after a browser filter locator timed out.
  Fixed a PowerShell literal-edit quoting issue before a successful build. One
  patch had stale Ruff-reordered import context and was reapplied after inspection.
- Final backend: 112 passed in 101.59 s; 20 browser tests passed, plus the final
  professional interaction/overflow test passed in 5.6 s; build/typecheck and Ruff
  passed. Inspected desktop/mobile QA images. Existing nonfatal dependency/colour
  warnings were recorded. Live stop/start comparison preserved 5 verified outcomes,
  13 capability rows, 3 relationships and 26 memory records exactly; identity keys
  rotated independently. Documented assumptions, source-scope limits and actual
  commands/results in the professional guide and status.

## 2026-12-28 — reverse evidence planning and adaptive discovery

- Read current contracts, source adapters, operational runtime, identity/broker,
  professional-history gates, UI and regression suites. Reused NetworkX, Pydantic,
  LangGraph, React Flow and the existing local model/dependency environment.
- Added four-state grounded facts, fifteen declarative source-authoritative rules,
  alternative support and backward traversal. Kept missing evidence neutral,
  warehouse dispatch separate from carrier acceptance, and delivery separate from
  contents. Preserved original records, contradictory observations and explicit
  supersession in a typed NetworkX graph.
- Removed fixed retrieval lists. Added authority/owner/availability/capacity/history
  discovery and exact minimax over complete and partial informative answers.
  Unrated reliability remains neutral and no probability estimates are invented.
  Refusal re-discovers alternatives; owner metadata can reveal another carrier.
- Added canonical contribution comparison, payload checks, explicit-deny alias
  handling, secondary owner scopes and terminal task-capacity release. Ordered
  SKU facts are independent; contradictory quantities for one SKU remain visible.
- Added the live React Flow board and graph/rule endpoints, with API-backed counts,
  missing facts, hypotheses, questions, selection criteria, records and conclusions.
  Extended browser coverage to compare the actual state, filter and inspect nodes.
- The old refusal test exhausted a fixed mock sequence after adaptive re-discovery;
  changed it to refuse by action semantics. An initial real inference run received
  HTTP 400 after large plan tables/history were included; bounded context and
  retained the safely escalated ledger. Subsequent final real runs completed.
- Corrected minimax scoring to include partial informative answers: singleton
  compatible sets attain their exact worst case, without treating omitted fields
  as false. Complete-answer-only development ledgers remain clearly separate.
- A duplicate-target patch and a stale Ruff-reordered import patch were rejected
  before mutation; inspected files and reapplied them. PowerShell redirected INFO
  stderr as NativeCommandError for completed conflict/return probes; checked their
  final ledgers and reran a return probe without redirection to verify its exit.
- Final: 97 backend tests passed in 70.27 s, 19 browser tests passed, production
  build/typecheck and Ruff passed. Final real 2B runs retained four compatible
  interpretations for missing headphones and twelve for conflicting records;
  the return case established receipt without claiming refund. Recorded exact
  timings, source graph semantics, changed paths and remaining limits in docs.

## 2026-12-28 — scoped synthetic operational environment

- Inspected existing contracts, runtime, identity/broker permissions, source
  boundaries, UI and regressions. Reused installed compatible dependencies.
- Added five separate SQLite source repositories, deterministic versioned
  generation, nine scoped read tools, provenance, availability/freshness handling,
  generic source verification and evaluator-only labels. No label-reading agent
  tool or arbitrary filesystem/database/shell/network tool exists.
- Added complaint-dependent LangGraph frontiers, model-validated choices, signed
  owner collaboration, persisted observations and follow-up questions. Connected
  order/complaint creation, live status, participants and results to the frontend.
- Real 2B runs completed missing-item, return and product-mapping cases. An extra
  real rerun declined carrier collaboration and escalated safely; retained both
  successful and refused ledgers. Its result inspection initially assumed a
  conclusion existed and raised KeyError; this was a reporting-command error.
- Real model prose conflated packing with delivery. Separated its unverified
  explanation from source-verified findings and signed factual content, keeping
  the actual model-selected action visible. Never treated schema validity as truth.
- Corrected an unavailable-source assertion using Swift instead of the actual
  Orbit owner. An intermittent execution exposed ambiguous timestamp/UUID latest
  snapshot ordering; switched to SQLite insertion ordering. Cancellation is
  monotonic across snapshots and releases outstanding task capacity.
- Updated the original settings assertion for newly implemented execution.
  Browser E2E initially completed but its text locator matched both hidden JSON
  and visible findings; scoped it to the findings list. Fixed Ruff style findings.
- Verified 73 backend tests, 19 browser tests, production build/typecheck and Ruff.
  Rechecked UI E2E after reloading the final script-owned services. Inspected
  mobile screenshots and verified no horizontal overflow. Recorded actual counts,
  commands, evidence and remaining limitations in the operational guide and status.
- Final backend rerun with explicit operational model-refusal coverage:
  **74 passed in 35.93 s**. Final Ruff recheck passed. Confirmed five observations
  persisted by the final browser-created demonstration in the running workspace.

## 2026-12-28 — autonomous execution prototype

- Added central local model session manager and a bounded LangGraph runtime using
  existing registry permissions, identities, broker and SQLite audit persistence.
- Added operator execution endpoints, Settings controls, strict proposal tests
  and a real inference probe. Existing dependencies were sufficient.
- Real inference returned a REQUEST without a target; recorded this as a semantic
  validation limitation, not a successful collaboration. Full workflow remains
  incomplete as documented in docs/AUTONOMY.md.
- Corrected an invalid one-line async probe command by writing a normal script.
  Start required sandbox escalation to access the installed Ollama executable.
- Existing real planner output duplicated capabilities, causing one browser
  assertion failure; added stable deduplication. Ruff fixes passed on new files.
- Initial integrated backend: 58 passed; frontend build passed. Browser first
  failed with missing servers, then 17/18 passed; final rerun recorded separately.
- Final: 59 backend tests passed in 15.54 s; 18 browser tests passed in 51.6 s.
  Restarted only script-owned services so the deduplication fix was actually
  loaded. Added permission refusal and signed request/decline persistence tests.

## 2026-12-28 — persistent agent registry and identity

- Read the current architecture, contract, schemas, APIs, implemented UI and
  regressions before editing. Added Alembic with a locked dependency update and
  preserved the existing application rather than creating another project.
- Backed up the local database before migrating. Implemented all required models,
  immutable revisions, lossless recognized-foundation import, UTC handling,
  constraints, relationships and schema-drift checking. Unknown schemas are refused.
- Implemented trusted local owner/agent registration, distinct candidate policies,
  availability and full profile/history views. Seeded only the eight requested
  profiles, with no fabricated tasks, contributions, scores or relationships.
- Used cryptography Ed25519 for ephemeral owner-bound signer handles and public
  identity persistence, rotation and revocation. Added canonical structured
  authentication, task/scope/permission checks, atomic inbox delivery, bounded
  owner-only reads, duplicate handling and recorded audit criteria.
- Documented the local authority's trust in the host operator, lack of production
  tenant/OS isolation, internal signer handoff and the distinction between identity,
  permissions, declared expertise and verified contributions.
- Connected searchable/filterable directory cards and profile drawers to the new
  API; added custom organization-grouped network nodes and actual request/history
  edge rendering. Retained prior console interactions and diagnostic behavior.
- No application test failure occurred. A documentation patch was rejected for
  mismatched context before writing; reapplied it with exact context. Browser
  inspection found an inherited flex rule stretching the profile avatar and
  React Flow 13's pixel-based numeric padding. Corrected the layout and used
  explicit fit padding after node initialization.
- Expanded regressions while retaining prior test intent. Final results:
  **50 pytest tests passed in 10.36s**, **18 browser tests passed in 43.7s**,
  strict TypeScript and production build passed (1.23s), and Alembic reported
  **0002_registry head / no new upgrade operations**. Locked offline sync passed.
- Inspected production output on ten routes with no page errors, console warnings
  or mobile document overflow. Confirmed eight agents, six organizations and zero
  initial relationships/requests. UI fixtures and verified-history fixtures stayed
  isolated in test contexts; none were seeded into the running database.
- Updated the architecture, README, registry guide and status with current behavior,
  commands, limitations, changed paths and next gate. No private key, credential,
  real account, external operational integration or model download was committed.
- Final authority review allowed the API's own local Origin for OpenAPI registration
  and added that assertion to the regression suite; all 50 backend tests passed.
  Stopped only tracked owned server processes when the PTY control character did
  not terminate the prior launcher, then restarted the final application. Stopped
  the temporary production preview after QA and left development services running.

## 2026-12-27 — operational console frontend

- Read architecture, contract, frontend components, API schemas/routes and storage
  boundaries before implementation. Inspected the running app and recorded a
  checksum baseline for backend preservation. Reused the existing stack and local
  Sites workflow; no agent delegation or public deployment was used.
- Replaced the light welcome dashboard with the requested graphite console and a
  matching light theme, self-hosted Geist typography, compact layout, grouped
  navigation and responsive tables. Preserved the existing diagnostic/backend.
- Added keyboard route/record search, persistent sidebar/theme, workspace menu,
  accessible dialogs/tooltips, record inspection, local-only drafts, honest
  notifications, skeletons and error boundaries. Added history/documentation views.
- Added API-backed registry nodes, explicit evidence references, polling creation
  activity, filtered investigation records and trust/health summaries. Kept missing
  collaboration/verification metrics unknown rather than substituting other counts.
- A first patch was rejected for duplicate delete/add targets; corrected with
  update operations. Two source-edit helper attempts failed before writing because
  of shell quoting and PowerShell JSON wrapping; used validated structured patches
  instead. No partial source corruption occurred.
- The first type check caught an outdated React Flow theme prop. Read the installed
  version's declarations and changed it to `forceColorMode`.
- Actual browser inspection found a Radix Slot/NavLink integration issue: the
  callback className was stringified, breaking sidebar spacing. Replaced it with
  a concrete string, then confirmed flex layout and active navigation in the DOM.
- Split React/Motion/Radix vendor bundles after the first build warned about size.
  Did not suppress the existing upstream compiler-directive warning.
- Final results: strict TypeScript passed; production build passed in 1.21s;
  **12 browser tests passed in 35.2s**; **20 backend tests passed in 1.53s**;
  all **29 backend baseline files unchanged**. Production preview rendered ten
  routes with zero page exceptions, external requests or document overflow.
- Visually inspected desktop 1366×768, mobile 390×844, light theme and collapsed
  navigation screenshots. Browser-only fixtures stayed isolated from application
  records. No live agents, model downloads, secrets or fake operational data added.
- Updated README, architecture, status and frontend guide with actual behavior,
  limits and the next backend gate. Existing development services were reused.
- Stopped the temporary production-preview process after QA. Rechecked the
  existing development frontend proxy and backend readiness successfully; both
  remain available at their original local URLs.

## 2026-12-27 — application foundation

- Inspected the workspace and ancestor instruction locations. The workspace was
  empty at this turn; there were no earlier scaffold files to migrate or overwrite.
- Treated the latest request as a scope and stack change. Preserved compatible
  behavior constraints in CONTRACT.md, while replacing the old no-Node and
  no-agent-framework constraints with the explicitly requested modern stack.
- Checked installed Node 24.14.0, Python 3.12.14 and UV 0.10.12. Checked the
  official npm registry for stable versions and peer requirements; consulted
  official Vite, Tailwind, shadcn/ui, Ollama and UV documentation.
- Built the modular backend, synthetic-only SQLite foundation, SQLAlchemy sessions,
  local configuration, logging, read APIs, health/readiness checks and typed
  optional Ollama capability planner. No investigation execution was added.
- Built the React shell, all eight routes, typed API client, TanStack Query hooks,
  Zustand mobile menu, local shadcn-style source components and configuration,
  React Flow canvas, Motion transition and data-only Recharts component.
- Generated npm and UV lockfiles. Dependency installation required approved network
  access. No global package upgrades or model downloads were performed.
- Real verification mistake: the initial pytest launch put an unquoted Windows
  path with spaces/backslashes in PYTEST_ADDOPTS; pytest parsed it as arguments and
  collected no tests. Corrected by removing that environment override and using
  the standard test command. This was a launcher error, not an application pass.
- Initial frontend type check/build passed but reported a large bundle. Added
  route and chart code splitting before the final build.
- Added the official shadcn/ui Separator using CLI 4.24.1 and integrated it into
  the sidebar. Preserved the updated package lockfile.
- Added `backend/trace_app` as a compatibility entry point for the original
  `python -m trace_app` command while keeping application code under `backend/app`.
- Actual Windows quoting issue: a Node `-p` expression containing embedded quotes
  was mangled by PowerShell. Changed the version probe to
  `parseInt(process.versions.node)` and verified it prints 24.
- An edit batch was rejected because a README context line was placed after an
  earlier target. Confirmed the batch had made no partial edits and reapplied it
  with the correct context. No project files were lost.
- Improved small text sizes and contrast after inspecting desktop and mobile
  screenshots. Added route and chart chunking instead of suppressing size warnings.
- `Get-NetTCPConnection` was denied by the host; used `netstat` to verify both
  listeners bind to loopback. PowerShell execution policy blocked the optional
  setup helper; used its documented manual equivalents without changing policy.
  Locked offline setup succeeded (59 backend packages checked, 184 npm packages
  installed). The helper was also syntax-checked with the PowerShell parser.
- Verified initial server startup and intentional child-failure cleanup, then
  restarted the final launcher. It remains running for the requested preview.
- Final actual checks: clean backend imports including the compatibility entry
  point; **20 pytest tests passed in 1.41s**; strict TypeScript and production Vite
  build passed; dependency tree valid; **4 Chrome browser tests passed in 13.4s**.
  Rechecked real backend health/readiness and frontend API proxy responses.
- Final screenshots were visually inspected at desktop and mobile sizes. Local
  model execution, Unix setup and future agent workflows were not tested or claimed.
- Recorded one nonfatal upstream React compiler directive warning and the host's
  Playwright color-environment warning. Neither was hidden or described as a failure.
- Completed README.md, ARCHITECTURE.md and STATUS.md with actual command results,
  created paths, running URLs, limitations and the next gate. No paid service,
  model download, public deployment, live account or secret was introduced.

## 2026-12-28 — environment update and real local model setup

- Read the attached environment request and existing architecture, contract,
  status, dependency metadata, configuration, scripts and regression tests.
  Preserved the running application, UI, SQLite data and existing environment.
- Inspected native Windows/Lenovo CPU, RAM, GPU/VRAM, disk, installed tools and
  project packages. Used approved host access for CIM/tool installation reads;
  distinguished the preserved local runtime from newly installed standalone
  Python. No security settings or OS permissions were modified.
- Installed official standalone Python 3.12.10 and Ollama 0.40.26 through winget.
  Added missing backend requirements with UV and missing Zod/shadcn CLI through
  npm. Lockfile comparison found zero version changes to pre-existing packages.
  Installed Playwright Chromium and matching headless shell binaries.
- Downloaded all three requested Qwen3.5 models sequentially. The initial console
  logger failed on Unicode spinner output under Windows CP1252; the active pull
  continued and was allowed to finish. Corrected UTF-8 handling. Interleaved blob
  progress also produced excessive logs, so future progress tracks each blob and
  deduplicates status text. Did not silently terminate or discard downloads.
- Added repeatable Windows/Unix setup, download, start, stop and verify scripts.
  Tested the full Windows batch setup, existing-service reuse and no-owned-service
  stop path. PowerShell/Unix wrappers were syntax checked; their installers were
  not claimed as executed. Process ownership uses creation tokens; stop leaves
  reused services running. Restricted PowerShell policy remains unchanged.
- Added canonical model settings, measured default selection, bounded serialized
  adapter requests and preserved explicit fallback. Both complete inference runs
  passed for 2B and 4B, with actual Pydantic text/JSON validation and unloading.
  Selected 4B; downloaded 9B was not loaded because its memory preflight failed.
  Did not claim this is a permanent hardware inability or a model-quality result.
- Corrected inspection/test commands initially run from the wrong directory or
  without sandbox access to the standalone interpreter. Ruff identified import
  order and explicit subprocess-result handling issues; fixed them. One patch
  failed on stale context before writing and was reapplied with current text.
- The first full verification passed with a pytest-cache permission warning.
  My attempt to relocate the cache above the backend triggered pytest's path
  guard and caused an internal error before tests ran. Removed that change and
  disabled optional disk caching, leaving ACLs untouched. Final backend rerun:
  **54 passed in 10.96 s**, no warnings. Set async fixture scope explicitly.
- Updated the browser diagnostic assertion to check its actual API response mode,
  so verification works with deterministic or locally enabled model configuration.
  Final browser result: **18 passed in 37.0 s** on downloaded Chromium. TypeScript,
  production build, all required imports and dependency compatibility passed.
  Recorded the nonfatal upstream React compiler directive warning.
- Verified loopback listeners, unchanged backend/frontend listener PIDs, eight
  registered agents, Alembic head and no schema drift. Wrote SETUP_REPORT.md,
  updated setup/architecture/status docs and retained machine evidence under
  ignored .tooling/setup. The running backend was deliberately not restarted;
  its saved model configuration takes effect at the next intentional start.
- Stopped at the requested setup stage. No Prompt 4 workflows, external accounts,
  communications, payments, API credentials or operational records were added.


## Final review warning

See LIMITATIONS.md, TEST_REPORT.md and COMPLIANCE_MATRIX.md. The project is not certified production-ready. Backend simulations exist, but their dedicated frontend and complete SSE control UI are unfinished. Benchmark results are replay-only; 9B initial inference failed; a bounded-context retry passed.

Final clean-copy result: locked dependencies installed; frontend production build passed; 35 defensive/sandbox tests passed in 99.06 seconds. This is not a fresh-OS installer test. All three installed models passed short real structured probes: 9B succeeded on retry with num_ctx=2048 (18.83 s wall; 17.51 s load). The initial 9B failure remains recorded. LIGHT/2B remains the demonstration recommendation for resource headroom.
