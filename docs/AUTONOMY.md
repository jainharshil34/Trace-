# Autonomous execution prototype

Order-linked cases now have scoped synthetic source adapters, persisted evidence,
complaint-driven collaborator/tool routing and source verification. See
[OPERATIONAL_ENVIRONMENT.md](OPERATIONAL_ENVIRONMENT.md) for the completed operational
stage and current verification. The prototype limitations below remain historical
for the earlier generic objective-only execution path.

The new `/api/autonomy` operator API creates persisted investigations, executes
one LangGraph decision boundary (`step`) or a bounded loop (`run`), reads state,
and cancels execution. Mutations use the existing local authority restriction.
Settings includes model selection per investigation and decision/result output.

ModelManager detects installed Ollama models, serializes inference, downloads a
missing selected tier subject to a disk check, unloads the previous managed model
on switching, reuses sessions for five minutes, applies timeouts and validates
Pydantic proposals. All existing dependencies were sufficient.

Investigation snapshots and individual case memories persist as append-only
`autonomy.state` AuditEvents linked by investigation ID. No schema change is
required. State is checkpointed at action boundaries, not during model inference.
Restarting permits subsequent steps; execution is not automatically resumed.

The eight registry agents receive owner/domain instructions and scoped tools.
Initial discovery ranks available candidates against objective words. Subsequent
collaboration requests are model-selected and use existing signed broker checks.
Tool requests enforce existing permissions and a fixed allowlist. Without source
records they return unknown. Claims cannot become verified from model prose.

## Actual verification

58 backend tests passed after initial integration; strict TypeScript/build passed.
Real Qwen3.5 2B inference returned REQUEST in 9,923 ms with an empty target and
the explanation that an order identifier and source records were absent. This
is schema-valid but not executable: backend target lookup rejects it.
`backend/probe_autonomy.py` repeats the real, non-writing inference probe.

## Incomplete requirements

This is a prototype, not the completed intelligence layer. Trusted synthetic
source adapters, deterministic factual/mathematical validators, verified
contribution writes, clarification response/resumption, complete independent
decision policies, shared case evidence delivery and responsibility scheduling
remain to be implemented. Current run repeatedly executes the last active agent.
Discovery results are recorded but not yet supplied to subsequent model context.
ACCEPT/DECLINE have signed broker dispatch but recipient request context remains
incomplete. Agent memory currently records decisions within each case only.

Cancellation is checked before execution, but concurrent snapshot writes can
still race; transactional version checks are required before unattended use.
ModelManager's lock covers only its own calls, not the legacy capability planner;
global model exclusivity across those paths is not established. Download storage
checks use the application volume, which may differ from Ollama's model volume.
Do not claim end-to-end verified investigations or full execution isolation.

References: [LangGraph conditional edges](https://reference.langchain.com/python/langgraph/graph/state/StateGraph/add_conditional_edges),
[Ollama API](https://github.com/ollama/ollama/blob/main/docs/api.md).
