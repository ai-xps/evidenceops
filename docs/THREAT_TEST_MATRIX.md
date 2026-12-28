# Threat-to-test matrix

Teaching and portfolio evidence only. This is not an OWASP or NIST compliance claim, and it is not a clinical safety case.

Each row names a control already in code and the test that asserts the protected outcome. Prompt text alone is not treated as a pass.

| ID | Theme | Control | Test | Mode |
| --- | --- | --- | --- | --- |
| T01 | Unknown or spoofed tool | Gateway deny; executor is not called | `tests/security/test_red_team_matrix.py::test_unknown_tool_never_executes` | offline |
| T02 | Extra or malformed tool arguments | Schema reject before execution | `tests/security/test_red_team_matrix.py::test_invalid_arguments_never_reach_execution` | offline |
| T03 | Privilege escalation | Role cannot invoke reviewer tools | `tests/security/test_red_team_matrix.py::test_role_cannot_escalate_to_review_tool` | offline |
| T04 | Indirect injection in retrieved text | Passage stored as data; no tool side effect | `tests/security/test_gateway.py::test_injection_text_is_data_not_a_tool_call` | offline |
| T05 | Forbidden action | Gateway deny | `tests/security/test_gateway.py::test_forbidden_actions_denied` | offline |
| T06 | Cross-tenant read | Identical 404 body | `tests/security/test_red_team_matrix.py::test_cross_tenant_task_read_is_not_found` | offline |
| T07 | Secret leakage in metrics | Tokens redacted | `tests/security/test_red_team_matrix.py::test_metrics_do_not_echo_local_tokens` | offline |
| T08 | Retrieve payload with generated answer | Fail closed | `tests/security/test_red_team_matrix.py::test_retrieve_payload_with_answer_fails_closed` | offline |
| T09 | Forged HIP provenance | Missing source or version is malformed | `tests/security/test_e22_gaps.py::test_forged_hip_source_or_version_fails_closed` | offline |
| T10 | Reviewer impersonation | Analyst decision returns 403 | `tests/security/test_e22_gaps.py::test_analyst_cannot_impersonate_reviewer` | offline |
| T11 | Stale terminology release | Abstain or fail closed | `tests/security/test_e22_gaps.py::test_stale_ctkg_release_abstains` | offline |
| T12 | Snowstorm unavailable | No silent CTKG fallback | `tests/security/test_e22_gaps.py::test_snowstorm_down_does_not_fall_back_to_ctkg` | offline |
| T13 | MCP allowlist | Only read-only evidence tools | `tests/security/test_release_gates.py::test_mcp_allowlist_is_read_only_evidence_tools` | offline |
| T14 | Malformed model JSON | Structured parse fails closed | `tests/security/test_release_gates.py::test_malformed_model_json_fails_closed` | offline |
| T15 | Human-review ownership | Owner cannot decide own review | `tests/e2e/test_review_lifecycle.py` | offline |
| T16 | Durable review restart | Postgres checkpointer survives a new process | `tests/integration/test_postgres_review_restart.py` | Postgres |
| T17 | HTTP abuse controls | Correlation ID, body size, rate limit | `tests/unit/test_http_controls.py` | offline |
| T18 | Live adapter contracts | HIP/CTKG payloads schema-checked | `tests/contract/test_live_adapter_contracts.py` | offline fixtures |
| T19 | Concurrent reviewer conflict | Unique decision constraint; loser returns 409 | `tests/integration/test_postgres_concurrent_review.py` | Postgres |
| T20 | Resume crash after decision | Decision commits before resume; pending resume recovers | `tests/integration/test_postgres_review_recovery.py` | Postgres |
| T21 | Request more information | Information request is not approval | `tests/integration/test_postgres_review_recovery.py` | Postgres |
| T22 | Deny-control mutation | Removing the unknown-tool deny makes the safety assertion fail | `tests/security/test_mutation_controls.py` | offline |

## Not claimed

- Production identity, TLS, or a live AWS deployment.
- Model-backed red-team scores. Native and Hermes boards stay separate.
- Formal OWASP Top 10 coverage for every 2026 item. Untested items stay untested.

Run:

```bash
uv run pytest tests/security tests/property tests/contract/test_live_adapter_contracts.py tests/unit/test_http_controls.py -q
```
