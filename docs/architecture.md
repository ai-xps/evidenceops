# Architecture

EvidenceOps is one FastAPI service with one LangGraph `StateGraph`.

```mermaid
flowchart TD
  client[Analyst or reviewer] --> api[FastAPI]
  api --> tasks[TaskService]
  tasks --> graph[LangGraph controller]
  graph --> gateway[Policy gateway]
  gateway --> hip[HIP adapter]
  gateway --> ctkg[CTKG adapter]
  gateway --> assessor[Reference, native-model, or Hermes assessor]
  graph --> db[(Postgres or SQLite)]
  graph --> review[Human review interrupt]
  graph --> workers[Native or Hermes role workers]
```

The coordinator retains control. Role workers return structured results. They do not own the workflow. Default assessor is the reference synthetic implementation.

HIP `POST /retrieve` is the preferred citation route. The writer is not called. If `/retrieve` is absent, the adapter falls back to `POST /ask` and still ignores the generated answer. CTKG `POST /normalise` does not return candidates, so EvidenceOps stores `candidates=[]`.

Default terminology is CTKG. The featured opt-in path is `EVIDENCEOPS_TERMINOLOGY_MODE=snomed_uk`, which swaps the terminology adapter to local Snowstorm and still returns `TerminologyResolution` with `candidates=[]`. That path reads a local ACS map and never falls back to CTKG. RF2 stays outside this repository. `/health/ready` is mode-aware. See [SNOMED_UK.md](SNOMED_UK.md). AWS staging, if later approved, still defaults to CTKG. See [AWS_STAGING.md](AWS_STAGING.md).

Default mode is mock adapters and synthetic SYN-042 fixtures.

Human review stores one decision per review. The unique constraint `uq_review_one_decision` is the durable control. If two reviewers submit conflicting decisions together, the losing request returns HTTP 409 and the stored row stays single. Same-reviewer retries of the same decision remain idempotent. The reviewer decision is committed before graph resume. A resume crash leaves `resume_status=pending` and the stored decision in place so a later process can reconcile. `request_more_information` keeps the task in `awaiting_information`; it is not treated as approval.
