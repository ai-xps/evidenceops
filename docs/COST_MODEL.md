# Cost model

Recorded 23 December 2026. These figures are planning notes, not quotes and not billing evidence.

## Recommended spend now

**£0 AWS. $0 paid model APIs.**

M0 used local Docker, local Postgres, local Ollama, and a local MLX probe. No Bedrock call, GPU rental, or AWS resource was created.

## Local path

| Component | Approach | Cloud cost |
| --- | --- | --- |
| API and database | Local process or Compose Postgres | $0 AWS |
| Orchestration | Local LangGraph | $0 AWS |
| Default inference | Deterministic mock | $0 |
| Optional native model | Local Ollama | $0 API; hardware/electricity excluded |
| Optional MLX | `mlx_lm.server` on port 8082, opt-in EvidenceOps provider | $0 API; hardware/electricity excluded |
| Hermes | Dedicated local worker on Ollama until Nous is re-authenticated | $0 API on the local path |
| CI | GitHub Actions within included quotas | verify the account plan; not measured here |

## AWS, deferred

AWS remains prepare-only in `eu-west-2`. Terraform must not be applied without explicit approval. See [AWS_STAGING.md](AWS_STAGING.md). Current spend is `$0`. Licensed SNOMED CT is not part of the AWS sketch.

Public AWS Free Tier advertising of up to $200 credits does not make Bedrock or all services free. This account's eligibility was not inspected because the AWS CLI is absent.

Illustrative planning ranges only, USD pre-tax, not calculator output:

| Mode | Planning range | Caveat |
| --- | --- | --- |
| Local Docker + local models | $0 AWS/API | hardware excluded |
| Bedrock smoke | only after a $1–$5 cap and approval | usage-priced |
| Always-on ECS + ALB + managed database | often tens to low hundreds USD/month | networking and logs extra |

No exact monthly cost is claimed. An `eu-west-2` Pricing Calculator estimate is required before any approved staging.

## Approval boundary

Stop before:

- paid provider calls
- AWS account upgrade
- Terraform apply
- deployment
- Nous or other metered Hermes inference, unless the operator explicitly accepts that backend and cost
