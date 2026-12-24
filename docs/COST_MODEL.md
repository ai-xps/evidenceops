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

Planning figures below use public list-price notes collected on 24 December 2026. They are not an AWS Pricing Calculator export and not a quote. A month is treated as 730 hours. VAT and data transfer are excluded.

| Resource | Public list-price note | 730-hour sketch |
| --- | --- | --- |
| ALB | about `$0.0265`/hour plus LCU | about `$19` plus LCU |
| Fargate 0.5 vCPU / 1 GB | `$0.04656`/vCPU-hour and `$0.00511`/GB-hour | about `$21` |
| RDS `db.t4g.micro` Single-AZ | `$0.018`/hour | about `$13` plus storage |
| NAT Gateway | `$0.05`/hour plus `$0.05`/GB | about `$36.50` before traffic |
| Interface VPC endpoint | `$0.011`/hour per AZ | about `$8` per endpoint per AZ |
| S3 gateway endpoint | no hourly charge | `$0` |

Decision: reject a NAT Gateway for this idle teaching staging shape. Four interface endpoints in two AZs would be about `$64`/month before traffic. One AZ would roughly halve that endpoint charge. Either figure must be approved before apply.

Always-on sketch without NAT, before storage, logs, LCU, and transfer: roughly `$55` to `$120` per month depending on endpoint AZ count. This is a planning range, not a spend approval. An `eu-west-2` Pricing Calculator estimate is still required before any approved staging.

## Approval boundary

Stop before:

- paid provider calls
- AWS account upgrade
- Terraform apply
- deployment
- Nous or other metered Hermes inference, unless the operator explicitly accepts that backend and cost
