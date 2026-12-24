output "archive_bucket" {
  description = "Configured archive bucket name, null when disabled."
  value       = var.enable_resources ? var.bucket_name : null
}

output "archive_writer_policy_arn" {
  value = try(aws_iam_policy.archive_writer[0].arn, null)
}

output "bedrock_invoke_policy_arn" {
  value = try(aws_iam_policy.bedrock_invoke[0].arn, null)
}
