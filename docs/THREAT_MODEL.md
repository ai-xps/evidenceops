# Threat model for prepare-only AWS staging

Synthetic teaching service. Not clinically validated. Not for patient care. No AWS resources exist yet.

## Assets

- Synthetic task, review, and audit rows
- Local operator tokens
- Future RDS credentials in Secrets Manager
- Container image
- Terraform state, if a remote backend is later approved

Licensed SNOMED RF2 is out of scope for AWS and stays local.

## Trust boundaries

| Boundary | Risk | Current control |
| --- | --- | --- |
| Public internet to ALB | Unapproved exposure | No apply; public hostname not approved |
| ALB to Fargate | Direct task access | Tasks sketched in private subnets; API security group accepts ALB only |
| Fargate to RDS | Public database | RDS `publicly_accessible=false`; DB security group accepts API tasks only |
| CI to AWS | Long-lived keys | OIDC intended; release workflow never applies |
| Image and logs | Secret leakage | Secrets stay in environment or Secrets Manager; `/metrics` redacts tokens |
| Terminology | Licence breach | Default CTKG; RF2 not uploaded |

## Residual risks

- HTTP listener remains until an approved TLS certificate and domain exist.
- Interface VPC endpoints still allow AWS API egress from private subnets.
- Local tokens are teaching credentials, not production identity.
- An approved apply still needs account, spend cap, window, and teardown.
