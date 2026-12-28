# TRACE installation and verification report

Completed **2026-12-28, Asia/Calcutta**. This delivery covers the requested
environment update only. Prompt 4 and autonomous investigations were not implemented.

## Execution environment and preservation

Commands ran natively on the Windows host at
`%USERPROFILE%\Desktop\dumroo`. Windows CIM identified a Lenovo 82Y9;
the local NVIDIA driver, Windows user profile and C: installation directories
were directly accessible. These are installations on this Windows host, not in
a Linux/cloud container. Physical ownership/location cannot be independently
established by software inspection. Windows reports `HypervisorPresent=true`;
that alone does not identify a remote development environment.

The existing application, SQLite database, frontend components and registry were
preserved. Backend listener PID **187584** and frontend listener PID **187604**
remained running throughout this setup. Eight agents remain registered; the
database revision remains **0002_registry (head)** and Alembic reports no schema
changes. No database migrations or application restarts were performed here.

The folder currently has no `.git` metadata. Git is installed; no repository was
initialized or overwritten. Original dependency metadata snapshots are retained
under ignored `.tooling/setup/`. Comparing both lockfiles against those snapshots
found **zero version changes to pre-existing packages**.

## Detected hardware

| Item | Actual observation |
| --- | --- |
| OS | Windows 11 Home Single Language, 64-bit, 10.0.26300 |
| CPU | AMD Ryzen 7 7840HS, 8 cores / 16 logical processors, x64 |
| Installed RAM | 16 GiB; about 15.19 GiB visible to Windows |
| Initial free RAM | About 1.30 GiB in the saved CIM inventory; varied during setup |
| Dedicated GPU | NVIDIA GeForce RTX 4050 Laptop GPU |
| GPU memory | 6141 MiB total / 5921 MiB free at inventory, from `nvidia-smi` |
| NVIDIA driver | 576.57 |
| Integrated GPU | AMD Radeon 780M; CIM reports 512 MiB adapter memory |
| C: capacity | About 474.71 GiB |
| Initial / later free disk | About 68.75 GiB / 42.43 GiB; live values vary |

The NVIDIA CIM `AdapterRAM` field reported roughly 4 GB; the report uses
`nvidia-smi`'s actual 6141 MiB measurement instead. No user applications were closed
to free RAM. Hardware evidence: `.tooling/setup/hardware.json`.

## Software installed or retained

| Tool | Verified version | Action / location |
| --- | --- | --- |
| Git | 2.48.1.windows.1 | Preserved, `C:\Program Files\Git\cmd\git.exe` |
| Node.js | 24.14.0 | Preserved, `C:\Program Files\nodejs` |
| npm | 11.9.0 | Preserved with Node |
| UV | 0.10.12 | Preserved, `%USERPROFILE%\.local\bin\uv.exe` |
| Standalone Python | 3.12.10 | Installed through winget, `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` |
| Application Python | 3.12.14 | Existing `backend/.venv` preserved |
| Ollama server / CLI | 0.40.26 | Installed through winget, `%LOCALAPPDATA%\Programs\Ollama\ollama.exe` |
| Playwright | 1.66.1 | Existing package preserved; Chromium binaries installed |
| Chromium | 161.0.8219.4, build v1260 | Actual browser launch and application regressions passed |

Python and Ollama were installed using official winget distributions and verified
installer hashes. Existing Python installations were retained. The application
environment still references the existing Codex-managed **local Windows** Python
3.12.14 runtime; it was not recreated against the new standalone interpreter.
Standalone Python was separately verified through its executable and `winget list`.

Chromium is stored under `%LOCALAPPDATA%\ms-playwright\chromium-1260`; its matching
headless shell was installed too. No execution policy, antivirus, firewall or OS
permission setting was changed.

## Backend dependencies

`backend/pyproject.toml` and `backend/uv.lock` are updated. UV resolves 87 packages;
the installed environment contains 86 distributions including the editable app.
`uv pip check` reports all installed packages compatible. All 24 required import
paths passed, including `langgraph.checkpoint.sqlite`, `a2a` and `sklearn`.

| Package | Installed version |
| --- | --- |
| fastapi | 0.169.0 |
| uvicorn | 0.58.0 |
| pydantic | 2.14.4 |
| pydantic-settings | 2.16.4 |
| sqlalchemy | 2.1.10 |
| alembic | 1.20.1 |
| aiosqlite | 0.22.1 |
| langgraph | 1.3.6 |
| langgraph-checkpoint-sqlite | 3.2.0 |
| langchain-core | 1.9.7 |
| langchain-ollama | 1.2.0 |
| ollama (Python client) | 0.6.5 |
| a2a-sdk | 1.4.1 |
| networkx | 3.7 |
| numpy | 2.5.5 |
| scipy | 1.18.1 |
| scikit-learn | 1.10.0 |
| cryptography | 51.0.1 |
| httpx | 0.29.0 |
| python-dotenv | 1.2.5 |
| pytest | 9.2.0 |
| pytest-asyncio | 1.5.0 |
| ruff | 0.17.8 |

Only missing direct dependencies were added; existing compatible versions were
retained. Transitive packages required by those libraries do not imply that cloud
services, vector storage, tracing or additional product integrations are enabled.

## Frontend dependencies

`frontend/package.json` and `frontend/package-lock.json` are updated. Zod 4.6.7
and the shadcn CLI 4.24.1 were added; existing shadcn components and design were
preserved. `npm ls --depth=0` reports no missing or invalid direct packages.

| Required frontend package | Installed version |
| --- | --- |
| React / React DOM | 19.3.1 |
| TypeScript | 7.1.2 |
| Vite | 8.4.6 |
| Tailwind CSS | 4.3.5 |
| shadcn CLI | 4.24.1 |
| Lucide React | 1.96.0 |
| Motion | 15.0.3 |
| React Flow (`@xyflow/react`) | 13.1.0 |
| Zustand | 5.1.1 |
| TanStack Query | 5.108.11 |
| Recharts | 3.11.3 |
| React Router DOM | 7.18.8 |
| Zod | 4.6.7 |
| Playwright test | 1.66.1 |

Browser configuration now defaults to the installed Playwright Chromium.
`TRACE_BROWSER_PATH` remains available for an explicit Chrome/Edge executable.

## All three requested models

All three pulls completed sequentially. Each model was verified through Ollama's
registered manifest, nonzero size, digest and `/api/show`; a partially downloaded
blob is never treated as installed. Approximate installed total is **11.70 GiB**.

| Model | Verified bytes | Quantization | Final download status |
| --- | ---: | --- | --- |
| qwen3.5:2b | 2,683,396,812 | Q8_0 | Installed |
| qwen3.5:4b | 3,324,173,934 | Q4_K_M | Installed |
| qwen3.5:9b | 6,550,825,550 | Q4_K_M | Installed |

Before the managed 4B pull, free disk was **61.0 GiB**; before 9B it was
**57.9 GiB**. The first pull also had an explicit disk check. The initial setup
inventory showed sufficient capacity. Later repeat runs verified all three and
skipped their downloads. No larger model was omitted because a smaller one worked.

Models are stored in `%USERPROFILE%\.ollama\models`. Actual evidence is in
`.tooling/setup/downloads.json`, `downloads.log`, `verification.json` and Ollama's
local server log. Retry handling allows an initial attempt plus three retries;
no temporary network failure required a retry in this run.

## Real inference and selected configuration

The first complete benchmark and a repeat run through `setup.bat` both passed for
2B and 4B. Final measurements below are from that repeat run. Each text response
was validated as a nonempty bounded Pydantic string; JSON was validated against
a strict Pydantic schema requiring `status="ok"` and `synthetic=true`.

| Model | Text latency | JSON latency | Actual outcome |
| --- | ---: | ---: | --- |
| qwen3.5:2b | 7.455 s | 7.444 s | Both real requests passed |
| qwen3.5:4b | 8.133 s | 7.800 s | Both real requests passed; saved active default |
| qwen3.5:9b | Not attempted | Not attempted | Downloaded; unavailable for inference under current memory check |

Requests used a 1024-token context, at most 80 output tokens, temperature zero,
thinking disabled and `keep_alive=0`. Models were unloaded and `/api/ps` checked
between requests. Final `/api/ps` returned no loaded models. Latencies include
model loading; these tiny probes do not measure investigation quality or sustained
throughput.

Before the final 9B preflight, free RAM was **2,427,949,056 bytes (2.26 GiB)**.
The estimate required **2,758,126,158 bytes (2.57 GiB)**: model size beyond free
GPU memory minus a 1 GiB VRAM reserve, plus 1.25 GiB host/runtime headroom. The
model was therefore not loaded. This is a conservative current-resource decision,
not proof that 9B can never run on this laptop. Rerun the benchmark when memory
availability changes; it will not close other applications automatically.

The configuration service supports all seven requested environment names:
`OLLAMA_BASE_URL`, `TRACE_MODEL`, `TRACE_LIGHT_MODEL`, `TRACE_PRIMARY_MODEL`,
`TRACE_ADVANCED_MODEL`, `TRACE_INFERENCE_TIMEOUT`, `TRACE_EXECUTION_MODE`.
Saved `backend/.env` selects **qwen3.5:4b**, timeout **180 seconds**, mode **auto**
with local Ollama enabled; tier mappings are 2B / 4B / 9B. Legacy names remain
compatible. Deterministic mode and unavailable/invalid-output fallback stay
explicit. Structured validity is not factual verification.

**The currently running backend retains its previous deterministic configuration.**
It was not restarted. The saved model settings take effect on the next intentional
backend start. Calling the new start script reuses healthy services and does not
reload their configuration.

## Commands actually executed and results

Commands below use detected full executable paths where PATH had not refreshed.

| Working directory | Command | Actual result |
| --- | --- | --- |
| Root | `winget install --id Python.Python.3.12 --exact --source winget --scope user --silent --accept-package-agreements --accept-source-agreements --disable-interactivity` | Installed 3.12.10; executable and winget listing verified |
| Root | `winget install --id Ollama.Ollama --exact --source winget --scope user --silent --accept-package-agreements --accept-source-agreements --disable-interactivity` | Installed 0.40.26; CLI and API verified |
| Root | `uv add --directory backend aiosqlite langgraph-checkpoint-sqlite 'langchain-core>=1,<2' langchain-ollama ollama a2a-sdk 'scikit-learn>=1.5,<2' python-dotenv` | Lock updated and packages installed |
| Root | `uv add --directory backend --dev pytest-asyncio ruff` | Installed missing developer packages |
| Frontend | `npm install zod --no-fund --no-audit` | Passed |
| Frontend | `npm install --save-dev shadcn@4.24.1 --no-fund --no-audit` | Passed |
| Frontend | `node node_modules/playwright/cli.js install chromium` | Chromium and headless shell downloaded |
| Root | `ollama --version`, `ollama list`, local `/api/version` | 0.40.26; all three models registered |
| Root | `ollama pull qwen3.5:2b`, then `:4b`, then `:9b` | All completed; subsequent scripted downloads verified and skipped installed models |
| Root | `backend/.venv/Scripts/python.exe scripts/local_models.py benchmark` | 2B and 4B passed; 9B safely skipped; 4B selected |
| Root | `setup.bat` | Complete setup passed; reused dependencies/service and all model downloads |
| Root | `start.bat` | Passed; reused running backend, frontend and Ollama without restarting |
| Root | `scripts/run-local.bat stop` | Passed; no owned services, existing processes left running |
| Root | `scripts/run-local.bat verify --tests` | Passed imports, dependency checks, real browser launch, service checks and all four regression commands |
| Backend | `python -m pytest -q` after cache correction | **54 passed in 10.96 s**, no warnings |
| Frontend | `npm run typecheck` | Passed |
| Frontend | `npm run build` | Passed; final verifier build **1.45 s**, one dependency directive warning |
| Frontend | `npm run test:browser` | **18 passed in 37.0 s**, actual installed Chromium |
| Backend | `python -m app.database.migrate current` | **0002_registry (head)** |
| Backend | `python -m alembic -c alembic.ini check` | **No new upgrade operations detected.** |
| Root | `python -m ruff check <changed Python paths>` | All checks passed |
| Root | PowerShell parser and `bash -n` for each new wrapper | Syntax passed; Unix installers were not run |

The verifier's captured first backend pass contains a cache permission warning;
the separate final backend run above passed after the optional cache was disabled.
Full verifier output, resolved package versions and model metadata are retained
in ignored `.tooling/setup/verification.json`.

## Automation and service scope

Windows entrypoints: `setup.ps1`, `setup.bat`, `download-models.ps1`, `start.ps1`,
`start.bat`, `stop.ps1`, `verify-installation.ps1`. Under Restricted PowerShell
policy use the tested `.bat` entrypoints and `scripts/run-local.bat` actions.
Scripts do not change or bypass the policy.

Unix entrypoints: `setup.sh`, `download-models.sh`, `start.sh`, `stop.sh`,
`verify-installation.sh`. They share `scripts/environment.py` and
`scripts/local_models.py`; normal OS permission prompts apply. Unix wrappers and
PowerShell wrappers passed syntax checks; native Windows batch execution was
actually tested. Linux/macOS installation execution remains untested here.

Start checks installed dependencies, reuses healthy services, starts missing
services in the background, waits for health and prints URLs. Stop checks a
recorded creation token before terminating only a process tree it started.
Unowned/reused services are left running. Script-started Ollama uses one loaded
model and one parallel request; download invocations have an exclusive lock.

Verified listeners all bind to **127.0.0.1**:

| Service | Running URL |
| --- | --- |
| Existing application | http://127.0.0.1:5173/overview |
| Agent directory | http://127.0.0.1:5173/agents |
| Backend health / readiness | http://127.0.0.1:8000/api/health and `/api/ready` |
| API docs | http://127.0.0.1:8000/docs |
| Ollama API | http://127.0.0.1:11434/api/version |

## Errors, corrections and remaining limitations

- No installation remains failed. No permission approval remains pending.
- Initial download logging failed on Windows CP1252 Unicode spinner output. The
  active pull was allowed to finish; UTF-8 logging was fixed. Interleaved blob
  progress also produced excessive logs; throttling now tracks each blob and
  deduplicates status messages. Completed model artifacts were preserved.
- Some inspection/test commands initially used the wrong working directory or
  lacked access to user-installed executables in the sandbox. They were rerun
  with the correct directory or authorized native-host access and verified.
- Ruff found import/order and explicit subprocess-result-handling issues; these
  were corrected. A patch with stale context was reapplied using current text.
- The original pytest cache path produced a Windows access warning. Relocating
  it above the backend triggered pytest's path guard; that change was removed.
  Optional pytest disk caching is disabled without changing ACLs or policies.
- Vite emits a nonfatal third-party `react-compiler-runtime` `use no memo`
  bundling warning. TypeScript, production build and browser regressions pass.
- 9B remains downloaded but unavailable under the measured memory preflight.
  No real 9B inference success is claimed. The small model probes validate setup,
  not broad model quality, factuality or autonomous agent behavior.
- The active app deliberately retains its prior settings until an intentional
  start. The preserved venv still depends on its existing local runtime path.
- Windows missing-tool installers were exercised for Python/Ollama. Retained-tool
  install branches and Linux/macOS installers were not exercised on this host.
- Existing registry, identity and messaging remain implemented. Discovery policy,
  autonomous investigations, source tools, evidence validation, reputation updates
  and the three PS scenarios remain future work. Prompt 4 was not implemented.

Reference behavior was checked against the official
[Ollama chat API](https://docs.ollama.com/api/chat),
[UV project guide](https://docs.astral.sh/uv/guides/projects/) and
[Playwright browser documentation](https://playwright.dev/docs/browsers).


## Final review warning

See LIMITATIONS.md, TEST_REPORT.md and COMPLIANCE_MATRIX.md. The project is not certified production-ready. Backend simulations exist, but their dedicated frontend and complete SSE control UI are unfinished. Benchmark results are replay-only; 9B initial inference failed; a bounded-context retry passed.

Final review: all requested model tags found through the local Ollama API. The CLI was absent from the current PATH; API availability was verified directly. Default demonstration recommendation is LIGHT/2B for memory headroom; both 2B and 4B passed only a short structured probe, not broad accuracy qualification.

Clean extracted copy: locked Python dependencies installed (86 packages); npm ci installed locked packages (audit: zero vulnerabilities) and its TypeScript/production build passed. Initial sandboxed/offline attempts failed; approved install access resolved dependency installation. Focused clean-copy tests are being checked separately.

Final clean-copy result: locked dependencies installed; frontend production build passed; 35 defensive/sandbox tests passed in 99.06 seconds. This is not a fresh-OS installer test. All three installed models passed short real structured probes: 9B succeeded on retry with num_ctx=2048 (18.83 s wall; 17.51 s load). The initial 9B failure remains recorded. LIGHT/2B remains the demonstration recommendation for resource headroom.
