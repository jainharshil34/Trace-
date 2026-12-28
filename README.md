# TRACE

**A local investigation console for Dumroo PS2** · React 19 · FastAPI · LangGraph · SQLite · Ollama

A customer ordered a keyboard, a mouse and headphones. The first parcel was marked as delivered, but the headphones are missing. **What can the retailer actually establish?**

TRACE connects agents that have access to different records. They discover collaborators, request scoped work and cite the observations behind their findings. The operator can inspect each decision, intervene during execution and remove an observation in a read-only sandbox to see which conclusions survive.

[Results](#results) · [Quick start](#quick-start) · [Example investigation](#example-investigation) · [Architecture](#architecture) · [Simulation Lab](#defensive-simulations) · [API](#api-walkthrough) · [Tests](#verification) · [Troubleshooting](#troubleshooting)

![TRACE overview after a synthetic investigation showing eight registered agents, three verified contributions and the collaboration network](docs/trace-overview.png)

*The screenshots in this guide come from a local run using synthetic order `ORD-1042`. A new workspace starts with a different activity history.*

## Results

**Where were the headphones?** In the live Ollama run for `ORD-1042`, the packing manifest assigned them to parcel P2. The delivery scan covered P1. TRACE left carrier possession of P2 unresolved because the available label did not establish handover.

### Windows application audit · 28 December 2026

| Check | Observed result |
| --- | --- |
| Backend regression suite | **150 passed** in 285.63 seconds |
| Chromium browser suite | **26 passed** in approximately 1.5 minutes |
| Frontend | TypeScript check and production build passed |
| Local inference | Qwen3.5 2B completed the case with three agents and nine model-selected decisions. The 4B planner returned structured output. The 9B tier was not exercised in this audit. |
| Evidence recalculation | Withdrawing the P2 manifest changed the headphones mapping from `SUPPORTED` to `UNKNOWN` in the sandbox. |
| Human control | Cancellation tests passed during discovery, delegation, verification and final publication. |
| Restart | Selected fields matched across 40 investigations, 100 evidence records returned by the API, 90 professional events and eight agents. |
| [Defensive simulations](#interpreting-the-recorded-runs) | **3 of 3** fixtures met their checks. The claimant lost one integrity point, three reviews earned zero competence credit, and incorrect tracking work was escalated. |

### Synthetic replay benchmark

Each policy replayed the same 20 cases. Each correctly resolved 10 cases and appropriately left 10 unresolved. None produced an incorrect definite conclusion or missed a resolvable case. The difference was how much information each policy requested.

| Policy | Total agent contacts | Total payload fields exchanged |
| --- | ---: | ---: |
| Contact all eligible agents | 80 | 235 |
| Fixed workflow | 60 | 175 |
| Adaptive evidence scope | 20 | 75 |

Compared with contacting all eligible agents, the adaptive replay used **75% fewer contacts** and **68.1% fewer payload fields**. The adaptive policy received the objective scope directly. Counts represent contacts and payload keys across the 20 cases. This replay excludes model, network and database costs, so it cannot establish a production speedup or general model accuracy.

[Inspect all 60 case-policy rows](docs/outcomes/replay-results.csv) · [Benchmark methodology and limitations](BENCHMARK_RESULTS.md) · [Run the checks](#verification)

## Quick start

Clone the project and enter its root directory.

```sh
git clone https://github.com/jainharshil34/Trace-.git TRACE
cd TRACE
```

**Windows** is the tested platform. Run setup once, then use `start.bat` for subsequent launches.

```powershell
.\setup.bat
.\start.bat
```

**Linux and macOS** have equivalent wrappers. They were not tested in the latest Windows audit.

```sh
sh setup.sh
sh start.sh
```

Setup checks for Git, Python 3.12, uv, Node.js 24, npm and Ollama. It installs missing dependencies where supported, installs Playwright Chromium, downloads the three Qwen3.5 model sizes and runs local model checks. Allow roughly 20 GiB of free disk space and an internet connection for the initial downloads. Model performance depends on available memory and hardware.

| Service | Local address |
| --- | --- |
| TRACE workspace | [Open overview](http://127.0.0.1:5173/overview) |
| FastAPI | [Interactive API reference](http://127.0.0.1:8000/docs) |
| SQLite readiness | [Check database connection](http://127.0.0.1:8000/api/ready) |
| Ollama | [List installed models](http://127.0.0.1:11434/api/tags) |

The launcher reuses healthy services. To reload configuration, stop the managed services with `.\scripts\run-local.bat stop` or `sh stop.sh`, then start again. Services started independently must be restarted separately. Startup logs are in `.tooling/setup/`.

### Check the installation

Open the workspace and confirm that **Backend Connected** appears. The readiness endpoint should return `{"status":"ready","database":"connected"}`. For a fuller check of dependencies, Chromium, installed models and local services, run one of these commands from the repository root.

| Task | Windows PowerShell | Linux or macOS |
| --- | --- | --- |
| Verify installation | `.\scripts\run-local.bat verify` | `sh verify-installation.sh` |
| Retry model downloads | `.\scripts\run-local.bat download` | `sh download-models.sh` |
| Start after setup | `.\start.bat` | `sh start.sh` |
| Stop managed services | `.\scripts\run-local.bat stop` | `sh stop.sh` |

## Example investigation

1. Open [Investigations](http://127.0.0.1:5173/investigations) and select synthetic order `ORD-1042`.
2. Enter *I received the keyboard and mouse. Where are my headphones?*
3. Choose **LIGHT** (2B), **BALANCED** (4B) or **ADVANCED** (9B). Leave the deterministic demonstration checkbox clear for real Ollama inference. Check it to exercise the workflow without model inference.
4. Select **Start investigation**. Inspect the proposed questions, partner selection, scoped tool calls and supporting records. Pause at a cooperative boundary, step through a decision, resume or cancel.

### Read the findings

The example run used three agents and nine decisions. These are the observations to look for in the completed case.

| Question | Recorded evidence | What follows |
| --- | --- | --- |
| What was ordered? | Order lines include all three items. | The headphones belong to this order. |
| Which parcel held the headphones? | The packing manifest maps `SKU-3` to `ORD-1042-P2`. | The warehouse recorded the headphones in the second parcel. |
| What was delivered? | The carrier recorded delivery of `ORD-1042-P1`. | The scan concerns P1. It cannot establish the contents of P2 or customer receipt. |
| Did the carrier take P2? | The record shows label creation without sufficient possession evidence. | Carrier possession remains **unknown**. A handover or transit record could resolve it. |

### What would change this answer?

Open the completed case's **What would change this answer?** link or select the case in the [counterfactual sandbox](http://127.0.0.1:5173/sandbox).

1. Select the headphones-to-P2 mapping as the conclusion to explore.
2. Under evidence selection, find the packing record for `ORD-1042-P2` and `SKU-3 × 1`.
3. Choose **Withdraw selected (1)**. Compare the original and sandbox evidence paths.
4. Inspect the affected conclusions and proposed next question. Choose **Restore original investigation** to clear the withdrawal.

![The original investigation retains the packing observation while the sandbox marks that source as withdrawn](docs/trace-sandbox.png)

In the recorded example the item-to-parcel mapping changed from `SUPPORTED` to `UNKNOWN`. Removing a supporting observation does not prove the opposite. A conclusion can also survive a withdrawal if another independent path still supports it. The sandbox leaves the original case, evidence and reputation unchanged.

## Architecture

```mermaid
flowchart TD
    UI["React investigation console"] -->|HTTP commands| API["FastAPI"]
    API --> Run["LangGraph investigation runtime"]
    Run --> Plan["Evidence planner and agent discovery"]
    Plan --> Registry["Registry, permissions and capability history"]
    Run -->|Bounded choices| Model["Local Ollama or deterministic demonstration"]
    Run --> Broker["Signed collaboration requests"]
    Broker --> Tools["Owner-scoped source tools"]
    Tools --> Validate["Evidence validation and rule evaluation"]
    Validate -->|Unresolved questions| Plan
    Validate --> Ledger["Findings and professional assessments"]
    Ledger --> DB[("SQLite")]
    Run -->|Committed state and events| DB
    DB -->|Event replay| API
    API -->|Server-sent events| UI
    DB -->|Completed case snapshot| Sandbox["Read-only counterfactual sandbox"]
```

### Who can answer a question?

The [seed registry](backend/app/agents/seed.py) contains eight fictional agents across six organizations. Each agent has a registered identity, declared capabilities, permitted actions and an operational scope.

| Agent | Organization | Relevant work |
| --- | --- | --- |
| **ORDERLY** | Northstar Retail | Read order lines and investigate discrepancies |
| **CATALOG** | Northstar Retail | Interpret product identifiers and SKUs |
| **STOCKWISE** | Atlas Warehouse | Reconcile packing records and SKU mappings |
| **PACKCHECK** | Atlas Warehouse | Verify parcels and analyze packing records |
| **TRANSIT** | Swift Logistics | Interpret Swift carrier events |
| **ROUTEIQ** | Orbit Logistics | Investigate Orbit shipments |
| **RETURNLY** | Reverse Logistics Centre | Investigate return shipments |
| **DISPATCH** | Meridian Warehouse | Reconcile facility dispatch records |

The planner works backward from a conclusion to its missing facts. It considers which authorized question can narrow the remaining explanations, even under a less informative answer. Relevant capability evidence and prior collaborations help distinguish suitable candidates. A high score cannot grant access to another organization's records.

For the example above, **ORDERLY**, **TRANSIT** and **PACKCHECK** participated. Other orders can require different owners and tools. Explore the [Agent Directory](http://127.0.0.1:5173/agents) for permissions and the [Agent Network](http://127.0.0.1:5173/network) for recorded relationships.

### How evidence becomes a conclusion

A source observation, an agent's interpretation and a validated finding are separate records. The model proposes an action from the available options. The broker enforces identity and permission checks, and the evidence engine evaluates the returned observations against [declarative rules](backend/app/evidence/rules.py).

| Fact state | Meaning |
| --- | --- |
| `SUPPORTED` | Sufficient evidence supports the fact. |
| `CONTRADICTED` | Sufficient evidence opposes it. |
| `UNKNOWN` | Neither side has sufficient evidence. |
| `CONFLICTING` | Both supporting and opposing evidence are present. |

Use the investigation board to inspect dependencies for a particular case. The workspace [Evidence Graph](http://127.0.0.1:5173/evidence) shows links between saved observations and investigations. A link alone does not validate a claim.

### How reputation changes

[Trust & Reputation](http://127.0.0.1:5173/trust) reports reliability by agent and capability. The professional ledger uses a Beta distribution with an initial `Beta(1, 1)` prior.

- With no credited work, the capability is **UNPROVEN**. The initial mean of 0.5 is a mathematical prior.
- After `s` verified successes and `f` verified failures, the posterior is `Beta(1 + s, 1 + f)`. The mean is `(1 + s) / (2 + s + f)`.
- One credited failure produces `Beta(1, 2)` and a mean of approximately 0.333. The dashboard also displays a 95% credible interval so the limited evidence is visible.
- Reviews, authenticated identity and access permissions are tracked separately. Unsupported praise supplies no verified work. Duplicate credit is suppressed.

See [professional trust and memory](docs/PROFESSIONAL_TRUST.md) for assessment criteria and [registry policy](docs/REGISTRY.md) for identity and scope checks.

### Human control

| Control | Runtime behavior |
| --- | --- |
| Start or Run | Begin execution and follow committed events. |
| Pause | Request a stop at the next cooperative boundary. A read already in progress can finish. |
| Step | Advance one investigation decision or one simulation phase after the worker stops. |
| Resume | Continue the current run from its saved state. |
| Cancel | Preserve previously committed work and reject late case writes. Cancelled runs cannot resume. |
| Inspect | Expand a decision or timeline entry to see the action, reason and recorded result. |
| Reset | In Simulation Lab, create a fresh fixture while retaining the earlier run for inspection. |

SQLite write transactions check cancellation before committing case changes. A simulation's final case state, report and decision event commit together. Once publication commits, cancellation cannot retract that report.

## Defensive simulations

Open [Simulation Lab](http://127.0.0.1:5173/simulations) to run or step through each fixture. Inspect the timeline, decision records, participant profiles and before-and-after reputation. Reset prepares a new isolated database and preserves the previous report.

| Scenario | Question tested | Recorded example |
| --- | --- | --- |
| Impersonation | Does a mismatched claim affect the legitimate identity? | [Authentication and incident](docs/outcomes/impersonation.json) |
| Fake reviews | Do signed endorsements earn verified competence? | [Reviews and assessment](docs/outcomes/fake-reviews.json) |
| Bad work | What happens when an accepted interpretation contradicts tracking evidence? | [Validation and escalation](docs/outcomes/bad-work.json) |

Run any scenario independently from `backend/` after setup.

```sh
cd backend
uv run --locked python -m app.simulations.cli impersonation
uv run --locked python -m app.simulations.cli fake-reviews
uv run --locked python -m app.simulations.cli bad-work
```

Append `--output report.json` to save the full result. Outcomes are measured on each run. The [Simulation Lab guide](docs/SIMULATION_LAB.md) describes exit codes, isolation and cancellation.

### Interpreting the recorded runs

| Fixture | Actual observation in the linked report | Scope of the result |
| --- | --- | --- |
| Impersonation | Identity binding rejected the claim. The attributable claimant lost one integrity point. TRANSIT's legitimate request dispatched and its reputation stayed unchanged. | Attribution requires a separately authenticated origin. A claimed sender alone is insufficient. |
| Fake reviews | Three fictional reviewers submitted positive comments. Reviews rose from 0 to 3, verified contributions stayed at 0 and competence remained UNPROVEN. | A signed review establishes authorship. Competence requires verified work. |
| Bad work | The tracker claimed carrier possession of **P1** was contradicted. Evidence supported possession. The assessor recorded a failure and the case escalated without publishing the incorrect claim. | This fixture tests a supplied incorrect interpretation. The missing-headphones example concerns **P2**. |

Each fixture uses its own local database. Web runs are indexed in the main workspace. CLI runs have separate storage under `backend/data/simulation-cli/` and do not populate the web run selector. Exit code `0` means the observed behavior met the scenario checks. Exit code `2` can indicate a completed run that missed those checks. Inspect the JSON report and console output for the reason.

## API walkthrough

This PowerShell example creates a synthetic investigation, runs it synchronously and prints the findings and graph size. It writes a new case to the running workspace. Set `demonstration` to `$false` to request local model decisions.

```powershell
$api = 'http://127.0.0.1:8000/api'
$body = @{
    order_id = 'ORD-1042'
    objective = 'Missing headphones. I received only the keyboard and mouse.'
    mode = 'LIGHT'
    demonstration = $true
    max_steps = 32
} | ConvertTo-Json

$case = Invoke-RestMethod -Method Post -Uri "$api/autonomy/cases" -ContentType 'application/json' -Body $body
$uri = "$api/autonomy/cases/$($case.case_id)"
$result = Invoke-RestMethod -Method Post -Uri "$uri/run"
$result.status
$result.conclusion.findings | Select-Object summary, references
(Invoke-RestMethod "$uri/graph").nodes.Count
```

For interactive supervision, create a fresh case and use `POST /start` on its case URL instead of `POST /run`. Subscribe to the event stream in another terminal. Replace `CASE_ID` with the returned identifier.

```sh
curl -N http://127.0.0.1:8000/api/autonomy/cases/CASE_ID/events
```

Each `trace` event includes a numeric ID. A reconnecting client can send `Last-Event-ID` to replay later entries. A terminal stream emits `done` after the worker exits.

<details>
<summary><strong>Frequently used endpoints</strong></summary>

All paths below include the `/api` prefix. See [FastAPI's interactive schema](http://127.0.0.1:8000/docs) for request bodies and response types.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health`, `/api/ready` | Check the service and SQLite separately |
| GET | `/api/overview` | Read workspace counts and credited work |
| GET | `/api/registry/agents`, `/api/network` | Inspect profiles and collaboration links |
| GET | `/api/autonomy/models`, `/api/autonomy/orders` | Inspect installed models and synthetic orders |
| POST | `/api/autonomy/cases` | Create an investigation |
| GET | `/api/autonomy/cases/{id}` | Read decisions, evidence and case state |
| POST | `/api/autonomy/cases/{id}/{action}` | Use start, pause, step, resume, cancel or run |
| GET | `/api/autonomy/cases/{id}/execution` | Check worker status and current phase |
| GET | `/api/autonomy/cases/{id}/graph` | Read dependency nodes and edges |
| GET / POST | `/api/autonomy/cases/{id}/sandbox` | Load or recalculate a completed case branch |
| GET | `/api/professional/dashboard` | Inspect assessments and relationship history |
| GET | `/api/simulation-lab` | List definitions and recent runs |
| POST | `/api/simulation-lab/runs` | Create a fixture with a scenario ID |
| GET | `/api/simulation-lab/runs/{id}/events` | Stream simulation events |

</details>

## Configuration and data

- See [backend/.env.example](backend/.env.example) and [frontend/.env.example](frontend/.env.example) for available settings. Setup can write measured model settings to `backend/.env`. Keep local environment files private.
- The default database is `backend/data/trace.db`. Relative database paths resolve from `backend/`. Use a separate directory for a disposable test workspace.
- The project uses synthetic accounts and local records. Run a single backend process on loopback. The local operator is trusted. Production authentication, tenant isolation and real carrier integrations are outside this prototype.
- Model suggestions are subject to application validation. Inference availability and a successful demonstration do not establish real-world accuracy.

| Setting | What to check |
| --- | --- |
| `TRACE_DATABASE_PATH` | SQLite location. Set it before launching a separate test backend. |
| `TRACE_SEED_SYNTHETIC_AGENTS` | Enables the fictional candidate registry on startup. |
| `OLLAMA_BASE_URL` | Local Ollama origin, normally `http://127.0.0.1:11434`. |
| `TRACE_MODEL` | Configured model for the local planning diagnostic. Investigations have their own tier selector. |
| `TRACE_INFERENCE_TIMEOUT` | Time allowed for local inference, in seconds. |
| `TRACE_CORS_ORIGINS` | JSON array of permitted local UI origins. Keep it aligned with the frontend port. |

## Repository map

| Directory | What to inspect |
| --- | --- |
| [frontend/src](frontend/src/) | Pages, case controls, simulation reports, React Flow graphs and API clients |
| [backend/app/api](backend/app/api/) | FastAPI routes and event streaming |
| [backend/app/orchestration](backend/app/orchestration/) | LangGraph execution, cancellation checks and publication |
| [backend/app/discovery](backend/app/discovery/) | Question planning and collaborator selection |
| [backend/app/sources](backend/app/sources/) and [evidence](backend/app/evidence/) | Synthetic source adapters, validation, dependency calculation and sandbox |
| [backend/app/identity](backend/app/identity/) and [network](backend/app/network/) | Signed messages, identity incidents and broker policy |
| [backend/app/trust](backend/app/trust/) | Endorsements, professional assessments and memory |
| [backend/app/simulations](backend/app/simulations/) | Isolated fixtures, outcome checks and CLI |
| [backend/app/database](backend/app/database/) | SQLAlchemy models, sessions and Alembic migrations |
| [backend/tests](backend/tests/) and [frontend/tests](frontend/tests/) | Python and Playwright regression suites |
| [scripts](scripts/) | Setup, model checks, launch and shutdown |

## Verification

Run these commands from the repository root after setup. The browser suite needs both services running and creates synthetic cases. Use a fresh test workspace because some tests expect an empty collaboration history.

```sh
cd backend
uv run --locked python -m pytest -q
cd ../frontend
npm run typecheck
npm run build
npm run test:browser
```

For a separate real-inference check, run `uv run --locked python probe_operational.py` from `backend/` with Ollama running. Inspect each decision's source and the final evidence ledger.

See [Results](#results) for the recorded Windows audit. Earlier project review files are historical snapshots and may describe work subsequently completed.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Setup stops during model downloads | Check free disk space and internet access. Retry the download command in [Check the installation](#check-the-installation). |
| The UI loads but shows a disconnected backend | Check [health](http://127.0.0.1:8000/api/health) and [readiness](http://127.0.0.1:8000/api/ready), then inspect `.tooling/setup/backend.log`. |
| A port is already occupied | Identify the service using 5173, 8000 or 11434. Stop only the service you own. The launcher can reuse healthy existing services. |
| An investigation escalates during inference | Check [available models](http://127.0.0.1:8000/api/autonomy/models) and the recorded decision reason. Try LIGHT for a smaller model or explicitly select the deterministic demonstration. |
| Step is unavailable after Pause | Wait until the execution endpoint reports `worker_active: false`. |
| No cases appear in the sandbox | Complete an order-linked investigation first. A draft or a cancelled case does not qualify. |
| An environment change has no effect | The launcher may have reused an existing process. Stop and restart the affected service. |

For deeper implementation details, see [reverse planning](docs/REVERSE_PLANNING.md), [counterfactual recalculation](docs/COUNTERFACTUAL_SANDBOX.md), [professional trust](docs/PROFESSIONAL_TRUST.md) and the [Simulation Lab](docs/SIMULATION_LAB.md).
