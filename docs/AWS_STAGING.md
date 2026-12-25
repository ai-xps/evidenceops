# AWS staging prepare track

Teaching and portfolio use only. Not clinically validated. Not for patient care.

This page is the `eu-west-2` prepare track. Local Compose, HIP, CTKG, and opt-in Snowstorm remain the runnable system. AWS work here is a gated Terraform topology plus `terraform validate`. Current spend is `$0`. No apply. See [ADR 0008](adr/0008-aws-staging-shape.md) and [CAPABILITY_GATES.md](CAPABILITY_GATES.md).

## Intended topology

| Piece | Intended later shape | Created now |
| --- | --- | --- |
| Region | `eu-west-2` | documented only |
| Network | VPC, private subnets, VPC endpoints, no NAT | gated, count 0 |
| API | ECS Fargate behind an ALB | gated, count 0 |
| Database | private RDS Postgres | gated, count 0 |
| Images | ECR with scan on push | gated, count 0 |
| Secrets | Secrets Manager and KMS | gated, count 0 |
| Logs | CloudWatch log group | gated, count 0 |
| IAM | least-privilege task and execution roles | gated, count 0 |
| GitHub OIDC | plan role, no long-lived access keys | gated, count 0 |
| Terminology | synthetic CTKG default | local only |
| SNOMED CT | not hosted | local Snowstorm only |

`infra/terraform` keeps `enable_paid_resources=false`. `terraform validate` must not create resources.

```mermaid
flowchart LR
  User[Reviewer] --> ALB[ALB]
  ALB --> API[ECS Fargate EvidenceOps]
  API --> RDS[Private RDS Postgres]
  API --> VPCE[VPC endpoints]
  VPCE --> ECR[ECR]
  VPCE --> Logs[CloudWatch Logs]
  VPCE --> Secrets[Secrets Manager]
  CI[GitHub Actions OIDC] -.-> API
```

The diagram is the intended later shape. Nothing in it is created while `enable_paid_resources=false`. See [THREAT_MODEL.md](THREAT_MODEL.md).

## Licence boundary

- Default terminology stays synthetic CTKG.
- Licensed UK SNOMED CT RF2, the ACS map, and SCTIDs stay under `~/Documents/TRUD/`.
- RF2 is not uploaded to S3, ECR, public images, or Terraform state.
- A future AWS Snowstorm would need a separate licence review and an explicit apply approval.

## Validate

```bash
cd infra/terraform
terraform fmt -check
terraform init -backend=false
terraform validate
```

Do not run `terraform apply`.

## Cost

See [COST_MODEL.md](COST_MODEL.md). An `eu-west-2` Pricing Calculator estimate is required before any approved staging.
