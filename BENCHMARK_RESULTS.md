# Bounded held-out replay benchmark

20 independently generated synthetic cases, seed 731921; labels are external to agent input. Raw rows and labels are in output/review. All policies produced 10 correct definite decisions, 10 appropriate unresolved decisions, zero incorrect definite conclusions and zero missed resolvable cases.

{
  "adaptive-evidence-scope": {
    "correct_supported_resolution": 10,
    "incorrect_definite": 0,
    "appropriate_unresolved": 10,
    "missed_resolvable": 0,
    "agents_contacted": 20,
    "fields_exchanged": 75,
    "latency_seconds": 0.0028725999873131514
  },
  "contact-all-eligible": {
    "correct_supported_resolution": 10,
    "incorrect_definite": 0,
    "appropriate_unresolved": 10,
    "missed_resolvable": 0,
    "agents_contacted": 80,
    "fields_exchanged": 235,
    "latency_seconds": 0.0089654007460922
  },
  "fixed-workflow": {
    "correct_supported_resolution": 10,
    "incorrect_definite": 0,
    "appropriate_unresolved": 10,
    "missed_resolvable": 0,
    "agents_contacted": 60,
    "fields_exchanged": 175,
    "latency_seconds": 0.007533298805356026
  }
}

IMPORTANT: these are replay-policy measurements, not end-to-end autonomous discovery or LLM latency. ?Contact all? enumerates the relevant retailer, two warehouse reviewers and carrier in this restricted replay. Field counts count payload keys, not bytes. Timings exclude model, network and SQLite costs and are single-pass, order-sensitive microbenchmarks. The adaptive arm receives the objective scope directly. No causal gain or production speedup is established. A full application-policy benchmark remains open.
