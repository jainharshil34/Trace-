# TRACE operational console

The counterfactual evidence lab lives at `/sandbox` and
`/investigations/:caseId/sandbox`. Its completed-case picker, split-screen proof
graphs, AND/OR evidence paths, actual impact counts, withdrawal/restore controls,
provenance and collaborator proposals use read-only sandbox APIs. Completed rows
and live runs link directly to it. Desktop panes stack on mobile; animations
respect reduced motion. See [COUNTERFACTUAL_SANDBOX.md](COUNTERFACTUAL_SANDBOX.md).

The current `/trust` route is the professional Trust Intelligence dashboard, with
UNPROVEN priors, capability-specific posterior means/95% credible intervals,
histories, before/after changes, inspectable relationship graphs, source quality
indicators and persistent agent memory. Directory/profile evidence now uses the
assessment ledger, and unsupported legacy flags cannot create demonstrations.
See [PROFESSIONAL_TRUST.md](PROFESSIONAL_TRUST.md).

The current investigation board also displays live compound hypotheses, missing
four-state facts, proposed minimax questions, partner selection criteria,
contradictory observations and supported conclusions. Its React Flow graph uses
the actual persisted NetworkX nodes/edges and supports filtering, zoom and source
inspection. See [REVERSE_PLANNING.md](REVERSE_PLANNING.md).

The current Investigations page includes a synthetic order selector, complaint,
record availability, execution mode, start/stop controls, live polling, agent list,
tool results and evidence-based findings/questions. It uses the scoped operational
API described in [OPERATIONAL_ENVIRONMENT.md](OPERATIONAL_ENVIRONMENT.md). Local
draft dialogs remain separate. Earlier read-only frontend-stage notes below are
historical.

The frontend stage upgrades the existing application without changing backend
source, configuration, schemas or dependencies. The default local URL remains
http://127.0.0.1:5173/overview.

This section records the frontend polish stage. The subsequent persistent registry
stage adds full agent directory/profile and owner-grouped network functionality;
see [REGISTRY.md](REGISTRY.md) for the current backend and identity contracts.

## Visual system

Dark tokens: background `#0B0D11`, sidebar `#101318`, panels `#15191F`, borders
`#272D36`, text `#F3F5F7`, secondary `#98A2B3`, accent `#64E4C4`, blue `#719BFF`,
warning `#F5B942`, error `#F97066`. The light theme has separate readable tokens.
Geist and Geist Mono are bundled local assets, with no runtime font CDN.

The layout uses compact panels, 8px spacing increments, small corner radii,
border-based separation and consistent Lucide icons. At 1366×768 the main metrics,
network and activity are prominent; investigations and supporting insights
continue in the same vertical page. The sidebar fits the laptop viewport and
can collapse to 64px. Tables scroll inside their own regions on mobile.

## Working interactions

- Workspace selector: current local workspace and Settings navigation.
- Sidebar: all existing routes plus `/history` and `/docs`; icon tooltips in
  collapsed mode and a focus-trapped navigation dialog on mobile.
- Global search: Ctrl+K / Command+K, arrow keys, Enter, Escape; searches pages
  and up to 100 most recent records from each API collection. Source failures are
  explicit. Record results open inspectable source fields.
- Theme switch: dark/light preference stored locally and applied before paint.
- Refresh: re-fetches active API queries and reports success or failure by toast.
- New Investigation: edit, preview capabilities, save or discard a browser-local
  draft. No backend record is created. Execution remains disabled with a reason.
- Network: pan, zoom, fit, inspect API-backed nodes and filter agent statuses.
- Evidence: switch between graph and records. Only explicit foreign-key references
  to returned investigation records create edges.
- Investigations: search, filter unresolved/closed, inspect source fields and
  prepare local drafts. Record identifiers can be copied from dialogs.
- Activity: filter all records or investigations; refreshes from the API every
  15 seconds. History shows the same source-based activity with more room.
- Settings: preserves the existing structured planner diagnostic and read-only
  backend configuration. Documentation links to the actual local OpenAPI docs.

Skeletons, actionable errors, Radix focus management/tooltips, reduced-motion
support, route/root error boundaries and accessible notification regions are
included. Draft saves fail visibly if browser storage is unavailable.

## Metric and record semantics

| Field | Source / unavailable behavior |
| --- | --- |
| Registered agents | `/api/overview.agents`; not an identity-verification claim |
| Active collaborations | `—`; no API telemetry exists |
| Verified contributions | `—`; raw criteria counts do not establish verification |
| Unresolved investigations | Recorded statuses excluding closed/resolved/completed/cancelled; `—` if the response is incomplete or fails |
| Participating agents | Not recorded; never inferred from owners or case text |
| Evidence count | Explicit matching investigation references, only from a complete evidence response |
| Last activity | `—`; the API supplies creation time, not an activity timestamp |
| Trust insights | Actual contribution-record count; verified share remains unknown |
| Local AI availability | Disabled / not probed / unknown from runtime configuration; enabled does not imply availability |

Creation-time activity is not a complete audit ledger. No verification scores,
successful cases, connections, event streams or performance charts are fabricated.
No operational records are seeded. Local drafts remain separate from server data.

## Verification

```sh
# frontend/
npm run typecheck
npm run build
npm run test:browser

# backend/ using its virtual environment
python -m pytest -q
```

Browser checks require both development servers and installed Chrome/Edge, as
documented in the main README. They include isolated API response fixtures for
unknown metrics, partial responses and record search; fixtures never seed the
application database. Real backend connectivity is also tested.

To inspect the production artifact, run `npm run preview` from `frontend/` and
open http://127.0.0.1:4173/overview while FastAPI runs on port 8000. The preview
proxy is configured locally. Deployment remains out of scope.
