variable "project" {
  type        = string
  description = "Project name used only for tagging prepare-only resources."
  default     = "ai-xps-evidenceops"
}

variable "environment" {
  type        = string
  description = "Staging label. This stack is never applied from this repository's CI."
  default     = "staging"
}

variable "aws_region" {
  type        = string
  description = "Intended region. No resources are created until an authorised apply."
  default     = "eu-west-2"
}

variable "enable_paid_resources" {
  type        = bool
  description = "Must stay false. True would sketch paid staging resources and still requires a separate apply approval."
  default     = false
}

variable "terminology_mode" {
  type        = string
  description = "AWS staging, if later approved, still defaults to synthetic CTKG."
  default     = "ctkg"
}

variable "container_image" {
  type        = string
  description = "ECR image URI used only after an approved apply. Placeholder keeps validate working."
  default     = "public.ecr.aws/docker/library/python:3.12-slim"
}

variable "github_org" {
  type        = string
  description = "GitHub organisation allowed to assume the later OIDC plan role."
  default     = "ai-xps"
}

variable "github_repo" {
  type        = string
  description = "GitHub repository allowed to assume the later OIDC plan role."
  default     = "evidenceops"
}
