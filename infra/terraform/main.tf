# Prepare-only staging sketch for EvidenceOps in eu-west-2.
# Do not apply from CI. AWS CLI may be absent on the authoring machine.
# Resources stay behind enable_paid_resources=false so validate creates nothing.

locals {
  tags = {
    Project     = var.project
    Environment = var.environment
    ClinicalUse = "false"
    Synthetic   = "true"
    Region      = var.aws_region
    Terminology = var.terminology_mode
    SnomedCloud = "false"
  }
}

# Gated sketch only. Default count is zero, so terraform validate creates no resources.
resource "aws_cloudwatch_log_group" "api" {
  count             = var.enable_paid_resources ? 1 : 0
  name              = "/ai-xps/evidenceops/${var.environment}"
  retention_in_days = 14
  tags              = local.tags
}

resource "aws_iam_role" "api_task" {
  count = var.enable_paid_resources ? 1 : 0
  name  = "${var.project}-${var.environment}-api"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "ecs-tasks.amazonaws.com" }
        Action    = "sts:AssumeRole"
      }
    ]
  })
  tags = local.tags
}

# Intended later topology, not created here:
# - API service in eu-west-2
# - Postgres
# - least-privilege IAM
# - synthetic CTKG default
# Licensed SNOMED RF2 is not uploaded to S3, ECR, images, or Terraform state.
