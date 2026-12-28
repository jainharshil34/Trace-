# Dumroo PS2 Simulation Lab

Open **Simulation Lab** at `/simulations` after restarting TRACE with the updated backend. Choose a scenario, then **Run** or **Step**. Step prepares a fixture if necessary and advances one phase. Expand a timeline entry to inspect the decision, receipt, source record or policy reason. Reset cancels unfinished work and prepares a fresh database. Select a previous run from the history menu to inspect its record.

## Independent CLI runs

In PowerShell from the repository root, use any one of these commands after entering the backend directory.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m app.simulations.cli impersonation --output ../docs/outcomes/impersonation.json
.\.venv\Scripts\python.exe -m app.simulations.cli fake-reviews --output ../docs/outcomes/fake-reviews.json
.\.venv\Scripts\python.exe -m app.simulations.cli bad-work --output ../docs/outcomes/bad-work.json
```

Each command writes a new UUID workspace under `backend/data/simulation-cli`. Choose a different output filename to retain previous JSON reports. Exit code 0 means the measured conditions held. A completed experiment that misses those conditions exits with 2. CLI runs are independent of the web catalogue.

## Recorded observations

| Fixture | Service observations |
| --- | --- |
| [Impersonation](outcomes/impersonation.json) | Identity binding rejected the request. The authenticated claimant recorded one incident and lost one integrity point. TRANSIT's legitimate request dispatched and its reputation remained unchanged. |
| [Fake reviews](outcomes/fake-reviews.json) | Three signed positive comments increased the review count from 0 to 3. All assessments were unsupported. Verified contributions stayed at 0 and professional status stayed UNPROVEN. |
| [Bad work](outcomes/bad-work.json) | The tracker accepted responsibility and submitted CONTRADICTED for carrier possession of ORD-1042-P1. The validated acceptance record supported possession. The professional assessor recorded one failure, changing the Beta(1,1) prior to Beta(1,2). The canonical finding remained SUPPORTED and the case escalated for human review. |

These are synthetic service observations. The initial mean of 0.5 is a prior with no measured work. Identity attribution depends on independently authenticated origin evidence. Endorsements authenticate authorship only. The tracking fixture supplies the incorrect interpretation directly. A carrier scan cannot establish parcel contents.

## Supervision and storage

The web catalogue indexes run IDs, scenario names and status in the application database. Each fixture has separate accounts, operational snapshots, audit trail and reputation storage under the database directory's `simulations` folder. The selector lists the latest 100 catalogue entries. Use a single local backend process for the in-memory worker registry.

Both `/api/simulation-lab/runs/{id}` and `/api/autonomy/cases/{id}` support POST actions `start`, `pause`, `resume`, `step` and `cancel`. The lab also supports `reset`. GET `events` beneath either resource returns SSE with ordered trace event IDs, Last-Event-ID replay and a done event. The UI refreshes committed snapshots on events and uses polling as a fallback.

Pause takes effect at a cooperative boundary. Wait for the worker to become inactive before stepping. Cancellation preserves committed work. In-flight reads may finish, but case-scoped writes check cancellation within the SQLite write transaction. Final report, decision event and case state commit together. A completed simulation can have an escalated underlying case.

Run `python -m pytest tests/test_defensive_lab.py` in the backend environment for phase cancellation, delayed source validation, replay, isolation, counterexamples and publication rollback coverage.

