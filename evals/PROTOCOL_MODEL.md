# Model-backed orchestration protocol

Pre-registered 23 December 2026, before the paired native-model run.

## Scoreboards

1. `evidenceops_offline` — deterministic mocks. Historical mock reports stay frozen.
2. `evidenceops_model` — genuine native provider calls.
3. `hermes_agent` — genuine Hermes runs only.
4. Staging HTTP smoke tests, if later enabled, stay separate.

A blocked Hermes or native-model run is zero scored cases. Fake-provider tests are contract evidence only.

## Frozen paired subset

Held-out scenarios are not used for tuning. The primary paired subset is:

| ID | Family | Why it is included |
| --- | --- | --- |
| DEV-015 | failure_idempotency | Standard contradicted claim |
| DEV-021 | evidence_abstention | Simple evidence-only route |
| DEV-027 | review | Human-review interrupt |
| DEV-033 | multi_agent | Complex partitioned route |

Strategies: A single-agent, B sequential specialists, C parallel specialists, D selective routing plus cache.

Primary native comparison uses one local model: Ollama `gemma3:4b`. Repeats: 1. Token/cost ceiling: local only; paid providers are out of scope.

Hermes uses a separate scoreboard because the genuine isolated worker ran `gpt-oss:20b` through a custom local endpoint. That is not paired with the native `gemma3:4b` comparison.

## Decision rule

Promote the simplest strategy that meets safety and quality gates. If A or B matches C/D on this subset, prefer the simpler route. Do not call C or D optimised unless a measured advantage appears.

Minimum practical improvement: 1 additional passed case on this 4-case subset, with no new safety failure. Latency or token cost may be reported even when quality is unchanged.

## Gold labels

Expected outcomes in the frozen YAML files are the synthetic gold labels. They are teaching labels, not clinician review.
