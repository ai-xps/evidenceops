# AWS staging prepare track

Teaching and portfolio use only. Not clinically validated. Not for patient care.

This page is the `eu-west-2` prepare track. Local Compose, HIP, CTKG, and opt-in Snowstorm remain the runnable system. AWS work here is a staging sketch plus `terraform validate`. Current spend is `$0`. No apply.

## Intended topology

| Piece | Intended later shape | Created now |
| --- | --- | --- |
| Region | `eu-west-2` | documented only |
| API | EvidenceOps service | no |
| Database | Postgres | no |
| Logs | CloudWatch log group | gated, count 0 |
| IAM | least-privilege task role | gated, count 0 |
| Terminology | synthetic CTKG default | local only |
| SNOMED CT | not hosted | local Snowstorm only |

`infra/terraform` keeps `enable_paid_resources=false`. `terraform validate` must not create resources.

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
