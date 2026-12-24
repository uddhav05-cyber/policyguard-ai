variable "enable_resources" {
  description = "Explicit approval gate. Switching off after deployment plans deletion; review before applying."
  type        = bool
  default     = false
}

variable "aws_region" {
  description = "Budget-approved AWS region."
  type        = string
  default     = "ap-south-1"
}

variable "aws_account_id" {
  description = "Expected AWS account ID; required when enabling resources."
  type        = string
  default     = null
  validation {
    condition     = var.aws_account_id == null || can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "Provide a 12-digit AWS account ID."
  }
}

variable "bucket_name" {
  description = "Unique private general-purpose bucket name. Change before deployment."
  type        = string
  default     = "policyguard-not-provisioned"
  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", var.bucket_name))
    error_message = "Use 3-63 lowercase letters, numbers, and hyphens."
  }
}

variable "bedrock_invoke_resource_arns" {
  description = "Exact reviewed Bedrock inference target/project ARNs. Empty disables Bedrock IAM policy."
  type        = set(string)
  default     = []
  validation {
    condition = alltrue([
      for arn in var.bedrock_invoke_resource_arns :
      can(regex("^arn:aws:bedrock:[a-z0-9-]+:([0-9]{12})?:(foundation-model|inference-profile|application-inference-profile|project)/[A-Za-z0-9._:/-]+$", arn))
    ])
    error_message = "Use exact Bedrock resource ARNs, never wildcards."
  }
}
