# Mock provider + plan-only runs ensure CI never contacts AWS.
mock_provider "aws" {}

run "disabled_by_default" {
  command = plan

  assert {
    condition     = length(aws_s3_bucket.archive) == 0 && length(aws_s3_bucket_policy.archive) == 0 && length(aws_iam_policy.archive_writer) == 0 && length(aws_iam_policy.bedrock_invoke) == 0
    error_message = "Default must plan no bucket or IAM policies."
  }
}

run "enabled_requires_account_and_name" {
  command = plan
  variables {
    enable_resources = true
  }
  expect_failures = [aws_s3_bucket.archive]
}

run "private_archive_plan" {
  command = plan
  variables {
    enable_resources = true
    aws_account_id   = "123456789012"
    bucket_name      = "policyguard-fictional-test"
  }

  assert {
    condition     = !aws_s3_bucket.archive[0].force_destroy
    error_message = "Destroy must not silently empty the bucket."
  }
  assert {
    condition     = aws_s3_bucket_public_access_block.archive[0].block_public_acls && aws_s3_bucket_public_access_block.archive[0].block_public_policy && aws_s3_bucket_public_access_block.archive[0].ignore_public_acls && aws_s3_bucket_public_access_block.archive[0].restrict_public_buckets
    error_message = "All four public access blocks are required."
  }
  assert {
    condition     = one(aws_s3_bucket_ownership_controls.archive[0].rule).object_ownership == "BucketOwnerEnforced"
    error_message = "Object ownership must disable ACLs."
  }
  assert {
    condition     = one(one(aws_s3_bucket_server_side_encryption_configuration.archive[0].rule).apply_server_side_encryption_by_default).sse_algorithm == "AES256"
    error_message = "Default encryption must use SSE-S3."
  }
  assert {
    condition     = alltrue([for s in jsondecode(aws_s3_bucket_policy.archive[0].policy).Statement : s.Effect == "Deny"]) && length(jsondecode(aws_s3_bucket_policy.archive[0].policy).Statement) == 3
    error_message = "Expected three explicit bucket denies and no public grants."
  }
  assert {
    condition     = jsondecode(aws_iam_policy.archive_writer[0].policy).Statement[0].Action == "s3:PutObject" && length(jsondecode(aws_iam_policy.archive_writer[0].policy).Statement[0].Resource) == 2
    error_message = "Writer must only have PutObject in two demo prefixes."
  }
  assert {
    condition     = length(aws_iam_policy.bedrock_invoke) == 0
    error_message = "Bedrock policy must remain absent by default."
  }
}

run "explicit_bedrock_resources" {
  command = plan
  variables {
    enable_resources             = true
    aws_account_id               = "123456789012"
    bucket_name                  = "policyguard-fictional-test"
    bedrock_invoke_resource_arns = ["arn:aws:bedrock:us-east-1::foundation-model/amazon.nova-micro-v1:0"]
  }

  assert {
    condition     = jsondecode(aws_iam_policy.bedrock_invoke[0].policy).Statement[0].Action == "bedrock:InvokeModel" && length(jsondecode(aws_iam_policy.bedrock_invoke[0].policy).Statement[0].Resource) == 1
    error_message = "Only exact approved Bedrock target should be allowed."
  }
}

run "reject_wildcard_bedrock_target" {
  command = plan
  variables {
    bedrock_invoke_resource_arns = ["arn:aws:bedrock:us-east-1::foundation-model/*"]
  }
  expect_failures = [var.bedrock_invoke_resource_arns]
}
