locals {
  bucket_arn  = "arn:aws:s3:::${var.bucket_name}"
  source_arns = [
    "${local.bucket_arn}/policyguard/alpha/*",
    "${local.bucket_arn}/policyguard/beta/*",
  ]
}

resource "aws_s3_bucket" "archive" {
  count         = var.enable_resources ? 1 : 0
  bucket        = var.bucket_name
  force_destroy = false

  lifecycle {
    precondition {
      condition     = var.aws_account_id != null && var.bucket_name != "policyguard-not-provisioned"
      error_message = "Set the approved account ID and a unique bucket name before enabling resources."
    }
  }
}

resource "aws_s3_bucket_public_access_block" "archive" {
  count                   = var.enable_resources ? 1 : 0
  bucket                  = aws_s3_bucket.archive[0].id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "archive" {
  count  = var.enable_resources ? 1 : 0
  bucket = aws_s3_bucket.archive[0].id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "archive" {
  count  = var.enable_resources ? 1 : 0
  bucket = aws_s3_bucket.archive[0].id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_policy" "archive" {
  count  = var.enable_resources ? 1 : 0
  bucket = aws_s3_bucket.archive[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "DenyInsecureTransport"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"
        Resource  = [local.bucket_arn, "${local.bucket_arn}/*"]
        Condition = { Bool = { "aws:SecureTransport" = "false" } }
      },
      {
        Sid       = "RequireConditionalSourceWrites"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"
        Resource  = local.source_arns
        Condition = { StringNotEquals = { "s3:if-none-match" = "*" } }
      },
      {
        Sid       = "RequireExplicitSseS3"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"
        Resource  = local.source_arns
        Condition = { StringNotEquals = { "s3:x-amz-server-side-encryption" = "AES256" } }
      },
    ]
  })
  depends_on = [aws_s3_bucket_public_access_block.archive, aws_s3_bucket_ownership_controls.archive, aws_s3_bucket_server_side_encryption_configuration.archive]
}

resource "aws_iam_policy" "archive_writer" {
  count = var.enable_resources ? 1 : 0
  name  = "${var.bucket_name}-writer"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "WriteDemoSourcesOnly"
      Effect   = "Allow"
      Action   = "s3:PutObject"
      Resource = local.source_arns
      Condition = {
        StringEquals = {
          "s3:x-amz-server-side-encryption" = "AES256"
          "s3:if-none-match"                = "*"
        }
        Bool = { "aws:SecureTransport" = "true" }
      }
    }]
  })
}

# No role/user is created or attached. Review inference target/project resources.
resource "aws_iam_policy" "bedrock_invoke" {
  count = var.enable_resources && length(var.bedrock_invoke_resource_arns) > 0 ? 1 : 0
  name  = "${var.bucket_name}-bedrock"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "ApprovedConverseTargets"
      Effect   = "Allow"
      Action   = "bedrock:InvokeModel"
      Resource = sort(tolist(var.bedrock_invoke_resource_arns))
    }]
  })
}
