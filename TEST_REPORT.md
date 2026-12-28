# Final review test report

Current production frontend TypeScript and Vite build passed. Sixteen new defensive simulation/cancellation tests passed. Full backend and browser reruns were launched; see final appended results below. The browser run found at least one mobile overflow failure. Earlier stage counts are historical and must not substitute for current source validation.

Model probe: [
  {
    "model": "qwen3.5:2b",
    "valid": true,
    "wall_seconds": 9.704731700010598,
    "load_seconds": 9.4274282,
    "evaluation_seconds": 0.144209,
    "output": {
      "status": "ok",
      "sum": 5
    }
  },
  {
    "model": "qwen3.5:4b",
    "valid": true,
    "wall_seconds": 9.093721400015056,
    "load_seconds": 8.5795902,
    "evaluation_seconds": 0.204811,
    "output": {
      "status": "ok",
      "sum": 5
    }
  },
  {
    "model": "qwen3.5:9b",
    "valid": false,
    "wall_seconds": 25.3164989000652,
    "error": "HTTPStatusError"
  }
]

Simulation CLI results are actual isolated service observations retained in .tooling during development; the ZIP excludes runtime databases and private identity handles. Full clean-install verification remains open.

## Completed current-source results

- Full backend: 148 passed in 308.04 seconds, including simulation, persistence, API, cancellation and evidence sandbox tests.
- Frontend TypeScript/production build: passed.
- Initial full browser rerun: 20 passed, 3 failed. Failures were socket disconnection during mobile navigation (not proven overflow), settings diagnostic timeout, and investigation remaining active. These failures remain release blockers unless a targeted rerun resolves them.
- Separate viewport audit: all forty route/viewport combinations had no document-level overflow.
- Model tags confirm all three models installed; 2B and 4B structured probes passed, 9B initial HTTP error; 2048-context retry passed.
- PDF is one A4 page; ZIP integrity and extraction passed. Full clean dependency reinstallation remains unverified.

After restarting reviewed services, all three previously failing browser tests passed (34.1 s). Initial full run was 20/23; targeted rerun 3/3. No claim of a new complete 23-test pass is made. Changed backend files passed Ruff.

Clean extracted copy: locked Python dependencies installed (86 packages); npm ci installed locked packages (audit: zero vulnerabilities) and its TypeScript/production build passed. Initial sandboxed/offline attempts failed; approved install access resolved dependency installation. Focused clean-copy tests are being checked separately.

Final clean-copy result: locked dependencies installed; frontend production build passed; 35 defensive/sandbox tests passed in 99.06 seconds. This is not a fresh-OS installer test. All three installed models passed short real structured probes: 9B succeeded on retry with num_ctx=2048 (18.83 s wall; 17.51 s load). The initial 9B failure remains recorded. LIGHT/2B remains the demonstration recommendation for resource headroom.
