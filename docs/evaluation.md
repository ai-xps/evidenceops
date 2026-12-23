# Evaluation

EvidenceOps owns `evals/`. The historical reliability benchmark repository is unchanged.

- Development split: 40 scenarios for tuning
- Held-out split: 120 frozen scenarios
- Scoreboard name: `evidenceops_offline`

```bash
uv run python evals/generate_scenarios.py
uv run python evals/run_orchestration_compare.py
uv run python evals/run_heldout.py
```

Reports include numerator, denominator, split, mode, and date. Do not tune on held-out results and then present that set as independent evidence.
