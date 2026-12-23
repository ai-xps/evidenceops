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
  gateway --> assessor[Reference claim assessor]
  graph --> db[(Postgres or SQLite)]
  graph --> review[Human review interrupt]
```

The coordinator retains control. Role workers return structured results. They do not own the workflow.

HIP `POST /ask` is used only for citations. The generated answer is ignored. CTKG `POST /normalise` does not return candidates, so EvidenceOps stores `candidates=[]`.

Default mode is mock adapters and synthetic SYN-042 fixtures.
