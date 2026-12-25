# ADR 0008: AWS staging shape

Date: 24 December 2026. Status: accepted for prepare-only work. Not applied.

## Context

The capability-uplift plan asks for one coherent EvidenceOps path on AWS in `eu-west-2`. Remote apply, spend, DNS, and public exposure still require explicit approval of account, region, resources, maximum spend, window, and teardown. Those approvals are not recorded. The AWS CLI is absent on the authoring machine.

## Decision

- Keep one service: EvidenceOps. No new project. No Kubernetes.
- Region remains `eu-west-2`.
- Compute is ECS Fargate, not EKS.
- Database is private RDS Postgres `db.t4g.micro`, encrypted, not publicly accessible.
- Ingress is an ALB. TLS and a public hostname wait for an approved domain. Until then the sketched listener is HTTP and public exposure stays unapproved.
- Networking uses private subnets plus VPC endpoints for ECR, CloudWatch Logs, Secrets Manager, and S3. A NAT Gateway is rejected for this teaching staging shape because its hourly charge is larger than the idle API.
- Secrets stay in Secrets Manager. Licensed SNOMED RF2 is not uploaded.
- Terraform stays `enable_paid_resources=false`. CI validates only. The release workflow never applies.
- GitHub OIDC is sketched in `infra/terraform/oidc.tf` behind `enable_paid_resources=false`. The later role is plan/read only. Long-lived AWS keys are not added to the repository. Apply still requires a separate approval.

## Consequences

Validate-only IaC can be reviewed now. An 8.5 AWS score still requires a genuine approved non-production deployment and independent demonstration. Until that evidence exists, the AWS/cloud score stays 7.5/10.
