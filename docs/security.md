# Security and threat model

## Trust boundaries

- Callers authenticate with local bearer tokens. Disabled auth is forbidden.
- Identity comes from the token, never from the request body.
- Every tool call goes through the policy gateway.
- Retrieved text is untrusted data.

## Tenancy

Unauthenticated requests return 401. An authenticated caller reading another tenant or another owner's task receives `404 {"detail":"task not found"}`.

## Threats and controls

| Threat | Control |
| --- | --- |
| Prompt injection in a passage | Stored as evidence; cannot invoke tools or change roles |
| Unknown or forbidden tool | Gateway deny; executor is not called |
| Cross-tenant read | Repository filters plus identical 404 body |
| Duplicate review creation | Idempotency key `review:{task_id}:{execution_id}:{reason_code}` |
| Hermes native tools | Dedicated home, MCP allowlist, native toolsets disabled |
| Privilege change by a model | No such tool exists |
| Secret leakage | Logs redact token-like fields |
| Malformed HIP/CTKG payload | Live adapters fail closed; missing citation provenance is not rewritten as `unknown` |
| Retrieve payload with a generated answer | `map_hip_retrieve_response` fails closed |
| Licensed SNOMED leakage | RF2, SCTID maps, and TRUD credentials stay outside the repository |
| Silent SNOMED-to-CTKG fallback | `snomed_uk` abstains or fails closed; it does not rewrite to CTKG |

Local tokens are teaching credentials only.
