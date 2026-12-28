# TRACE

TRACE is a local, multi-agent investigation workspace built for Dumroo PS2. It helps an operator answer a question about a synthetic order, inspect the evidence behind each conclusion, and test **what would change the answer**.

For example, a customer reports missing headphones. The order, packing and carrier agents can establish which parcel contained the headphones and whether the carrier recorded possession. If the only carrier record is a shipping label, possession remains unconfirmed.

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

## Run an investigation

1. Open [Investigations](http://127.0.0.1:5173/investigations) and select synthetic order `ORD-1042`.
2. Enter *I received the keyboard and mouse. Where are my headphones?*
3. Choose **LIGHT** (2B), **BALANCED** (4B) or **ADVANCED** (9B). Leave the deterministic demonstration checkbox clear for real Ollama inference. Check it to exercise the workflow without model inference.
4. Select **Start investigation**. Inspect the proposed questions, partner selection, scoped tool calls and supporting records. Pause at a cooperative boundary, step through a decision, resume or cancel.
5. After completion, open **What would change this answer?** Withdraw a packing observation and inspect the affected conclusions. Restore the observation to compare against the original investigation.

The counterfactual workspace is read-only with respect to the original case and its reputation ledger. The [Trust & Reputation](http://127.0.0.1:5173/trust) page separates professional competence, signed identity, permissions and source quality. Capabilities without assessed work are shown as unproven.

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

## How it works

| Component | Responsibility |
| --- | --- |
| [Frontend](frontend/src/) | React, TypeScript, Vite and React Flow provide the console, graphs and live controls. |
| [Orchestration](backend/app/orchestration/) | FastAPI and LangGraph coordinate bounded decisions, scoped collaboration and cooperative cancellation. Server-sent events deliver execution updates. |
| [Identity and permissions](docs/REGISTRY.md) | Registered agents sign requests. The broker checks identity, scope and allowed actions. |
| [Evidence](docs/REVERSE_PLANNING.md) | Source validators and declarative rules determine which findings are supported, contradicted, conflicting or unknown. |
| [Counterfactual analysis](docs/COUNTERFACTUAL_SANDBOX.md) | Recalculation tracks dependencies and alternate evidence paths when observations are withdrawn. |
| [Professional trust](docs/PROFESSIONAL_TRUST.md) | Credited assessments update capability-specific Beta distributions and collaboration history. |
| [Storage](backend/app/database/) | SQLite, SQLAlchemy and Alembic persist case state, evidence and audit records. |

## Configuration and data

- See [backend/.env.example](backend/.env.example) and [frontend/.env.example](frontend/.env.example) for available settings. Setup can write measured model settings to `backend/.env`. Keep local environment files private.
- The default database is `backend/data/trace.db`. Relative database paths resolve from `backend/`. Use a separate directory for a disposable test workspace.
- The project uses synthetic accounts and local records. Run a single backend process on loopback. The local operator is trusted. Production authentication, tenant isolation and real carrier integrations are outside this prototype.
- Model suggestions are subject to application validation. Inference availability and a successful demonstration do not establish real-world accuracy.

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

The Windows audit on 28 December 2026 passed **150 backend tests** and **26 Chromium tests**, plus TypeScript and the production build. A live 2B investigation completed with three agents and nine model-selected decisions. The 4B planner also returned structured output. The 9B model was installed but was not exercised in that audit. Earlier project review files are historical snapshots and may describe work subsequently completed.

