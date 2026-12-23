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
