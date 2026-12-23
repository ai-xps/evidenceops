# Results

Recorded 23 December 2026 from local mock runs. These are not clinical results and not model-quality claims.

## Mock slice

- SYN-042 / C-17 outcome: `contradicted`
- Citations: fictional `northmere-acs-chest-pain` passages
- Terminology: `CTKG-ACS-0010`
- HIP generated answer: ignored

## Tests

`uv run pytest -q`: 31 passed, 1 skipped without Postgres. With Compose Postgres and `EVIDENCEOPS_TEST_POSTGRES_URL` set: 32 passed. Alembic `upgrade head` succeeded on port 5433.

## Development comparison

Scoreboard: `evidenceops_offline`. Split: development. Mode: mock. Policy/schema scenarios are scored in pytest, so this comparison denominator is 32.

| Variant | Passed | Denominator |
| --- | --- | --- |
| A | 29 | 32 |
| B | 32 | 32 |
| C | 32 | 32 |
| D | 32 | 32 |

Variant A is a narrower baseline. These numbers do not claim that D is an optimised production route.

## Held-out

Scoreboard: `evidenceops_offline`. Split: held-out. Mode: mock.

**120/120** held-out scenarios passed.

Held-out results are reported separately from development results.

## Hermes

Model-backed Hermes remains blocked. A blocked run is not a pass.
