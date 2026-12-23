# Evaluation

EvidenceOps owns `evals/`. The historical reliability benchmark repository is unchanged.

- Development split: 40 scenarios for tuning
- Held-out split: 120 frozen scenarios
- Scoreboards: `evidenceops_offline`, `evidenceops_model`, `hermes_agent`
- Native paired protocol: `evals/PROTOCOL_MODEL.md`
- Primary A shares verifier and review gates. A0 is an ablation only.

```bash
uv run python evals/generate_scenarios.py
uv run python evals/run_orchestration_compare.py
uv run python evals/run_heldout.py
EVIDENCEOPS_MODEL_PROVIDER=ollama EVIDENCEOPS_MODEL_NAME=gemma3:4b uv run python evals/run_model_benchmark.py
```

Reports include numerator, denominator, split, mode, and date. Do not tune on held-out results and then present that set as independent evidence.

Current fair native report: `evals/reports/model_orchestration_compare_fair.md`. Historical unfair four-case native report remains `evals/reports/model_orchestration_compare.md`.
