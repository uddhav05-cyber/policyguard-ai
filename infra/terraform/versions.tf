terraform {
  required_version = ">= 1.7, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region              = var.aws_region
  allowed_account_ids = var.enable_resources && var.aws_account_id != null ? [var.aws_account_id] : null
  default_tags {
    tags = {
      Project     = "PolicyGuard"
      Environment = "student-demo"
      ManagedBy   = "Terraform"
    }
  }
}
