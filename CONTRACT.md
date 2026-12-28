# TRACE project contract

The 2026-12-27 product request replaces the previous Python-only, plain-HTML
scaffold scope and stack restrictions. The current workspace was empty at the
start of this implementation; no previous project files were overwritten.
Use the newly requested React/Vite/Tailwind frontend and modular FastAPI backend.
The compatible behavioral invariants below continue to apply in subsequent stages.

1. Three honest agents complete the eventual demonstration together. Additional
   candidates make discovery real; bad actors are additional test accounts.
   The human supplies the objective and can stop execution, but never chooses
   partners. No agent execution is implemented in this foundation.
2. Each agent owns its policy, restricted read tools and inbox. The broker
   authenticates, routes, enforces policy, validates outputs and commits state.
   It must never assign a fixed team; workflows may branch or stop early. Only
   the trusted source adapter can read operational records. Agents cannot read
   labels, other stores or raw global state. Foundation overview/list APIs are
   for the human interface, not agent tools.
3. Observations, claims, validated claims and final conclusions are distinct.
   A label creation event never proves possession; a delivery scan never proves
   contents. Truthful unknowns are neutral. Contradictions remain visible. The
   current placeholder evidence table is not a completed evidence model.
4. All operational data and accounts are fictional. No real integrations,
   payments, public posts, external communication, passwords or API credentials.
   Ollama is an explicitly requested optional loopback integration. Generate
   ephemeral test keys at runtime when identity is added. Local servers bind to
   127.0.0.1; backend uses one process/worker. PS scenarios use in-process doubles.
5. Human-visible decisions cite facts or policy criteria, with concise reasons
   rather than hidden reasoning. Never hardcode outcomes by case ID, participant
   name, attack flag or expected label. Model suggestions are not validated claims.
6. Keep a modular monorepo with the requested frontend features and backend
   boundaries. Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2 and SQLite underpin
   the backend. Preserve UV and npm lockfiles. No Docker or paid services.
7. After each stage run relevant checks, record actual commands/results, changed
   paths, limitations and next gate in STATUS.md. Append AI contributions and real
   mistakes/corrections in AI_LOG.md. Never invent a pass or claim unimplemented
   product capabilities. Fix current-stage failures before reporting completion.
