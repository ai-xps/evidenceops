# Fair native-model orchestration comparison

Date: 2026-12-23T20:27:26.296250+00:00. Scoreboard: evidenceops_model. Model: ollama:gemma3:4b.
Cohort SHA-256: `65afc7bc4f9d8d277312a7aedd6a253683ecffeaa62f4c0839f0f58d36051b9e`. Repeats: 3. Held-out unused.

Primary A shares verifier and review gates. A0 is excluded. Not a mock result.

| Variant | Passed | Denominator | P50 ms | P95 ms |
| --- | --- | --- | --- | --- |
| A | 21 | 96 | 5565.1 | 9606.8 |
| B | 21 | 96 | 5687.8 | 7045.2 |
| C | 21 | 96 | 6112.0 | 14760.3 |
| D | 21 | 96 | 5745.3 | 11972.8 |

## Paired differences versus A

- B: better 0, A better 0, tied 96
- C: better 0, A better 0, tied 96
- D: better 0, A better 0, tied 96

Historical unfair four-case report remains in `evals/reports/model_orchestration_compare.md`.
