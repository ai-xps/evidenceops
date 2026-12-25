output "prepare_only" {
  description = "Confirms this stack is documentation of intended staging shape, not a live deployment."
  value       = true
}

output "aws_region" {
  description = "Intended staging region."
  value       = var.aws_region
}

output "enable_paid_resources" {
  description = "Paid resources stay disabled unless separately approved."
  value       = var.enable_paid_resources
}

output "terminology_mode" {
  description = "Default terminology for any later approved staging."
  value       = var.terminology_mode
}

output "snomed_in_cloud" {
  description = "Licensed SNOMED RF2 is not uploaded to AWS artefacts."
  value       = false
}

output "github_oidc_plan_role_arn" {
  description = "OIDC plan role ARN when paid resources are enabled. Empty while prepare-only."
  value       = var.enable_paid_resources ? aws_iam_role.github_plan[0].arn : ""
}

output "notes" {
  value = "No apply, no deploy, no paid resources. See docs/AWS_STAGING.md and docs/COST_MODEL.md."
}
