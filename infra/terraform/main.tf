# Prepare-only staging sketch for EvidenceOps.
# Do not apply from CI. AWS CLI is absent on the authoring machine.
# This file exists so terraform fmt/validate can run without creating paid resources.

locals {
  tags = {
    Project     = var.project
    Environment = var.environment
    ClinicalUse = "false"
    Synthetic   = "true"
  }
}

# Intentionally empty of managed resources. Adding App Runner, RDS, or IAM
# without an authorised apply gate would violate the prepare-only constraint.
