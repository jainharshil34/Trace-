# Compliance matrix: supplied PS2 requirements

| Requirement | Actual evidence | Status |
|---|---|---|
| Independent agents and identity/ownership | app/agents, app/identity, registry tests | Implemented; synthetic only |
| Scoped permissions and signed collaboration | network/broker.py and registry tests | Implemented custom protocol |
| LangGraph execution and local inference | orchestration/runtime.py, operational.py, models.json | Implemented; 9B bounded-context retry passed after an initial failure |
| Structured outputs and deterministic verification | Pydantic proposals, evidence engine, professional assessor | Implemented bounded domain |
| Reverse planning and adaptive discovery | discovery/planner.py, reverse-planning tests | Implemented; broad efficacy unproven |
| Bayesian reputation and professional memory | trust/professional.py, professional tests | Implemented |
| Counterfactual sandbox | evidence/sandbox.py, sandbox tests and browser tests | Implemented bounded proofs |
| Three defensive simulations | simulations/lab.py, CLI and sixteen defensive tests | Backend/CLI verified; UI absent |
| SSE and cooperative cancellation | orchestration/control.py, api/execution.py, phase-cancellation tests | Backend implemented; UI wiring incomplete |
| A2A integration | SDK dependency only; custom broker in use | Not interoperable A2A |
| Twenty held-out cases / three policies | output/review/benchmark-raw.json | Replay only; full app benchmark outstanding |
| Responsive final frontend | browser rerun and viewport audit | No overflow in forty checks; three initial failures passed targeted reruns |
| Three requested local models | output/review/models.json | All installed; 2B/4B probe pass, 9B initial HTTP error; 2048-context retry passed |
| Clean submission and reproducible setup | package-review.py, setup/model scripts | ZIP integrity/extraction checked separately; clean reinstall not certified |
| Official original brief compliance | docs/PS2_CHECKLIST.md notes brief absent | Not independently verified |
