output "prepare_only" {
  description = "Confirms this stack is documentation of intended staging shape, not a live deployment."
  value       = true
}

output "notes" {
  value = "No apply, no deploy, no paid resources. See docs/operations.md."
}
