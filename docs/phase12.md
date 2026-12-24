# Phase 12 — Terraform preparation (no cloud provisioning)

The module in `infra/terraform` declares a dedicated general-purpose S3 archive bucket, public-access blocking, bucket-owner-enforced ownership, SSE-S3 encryption, transport and conditional-write denies, and a write-only IAM policy for the two fixed demo tenant prefixes. An optional second policy grants only bedrock:InvokeModel on explicitly supplied exact Bedrock ARNs. It does not create IAM users, IAM roles, attachments, model subscriptions or credentials. The entire module defaults to zero managed resources. No resource was deployed.

## Credential-free checks

With Terraform >=1.7 and provider download access:

```bash
cd infra/terraform
terraform fmt -check -recursive
terraform init -backend=false -input=false
terraform validate
terraform test -no-color
```

Tests use mock_provider and command=plan only, testing disabled defaults, account/name preconditions, access blocks, ownership, encryption, bucket denies, IAM permissions, and wildcard rejection. No actual AWS API calls are intended during the tests. CI installs Terraform and validates the real AWS provider schema. Mock tests do not prove live AWS IAM enforcement. See [Terraform provider mocking](https://developer.hashicorp.com/terraform/language/tests/mocking).

## Deployment gate (not yet authorized)

1. Verify AWS account plan, service eligibility, available credits, expiry, region and pricing (see phase10 and phase11). Establish a low billing alert, verify alert delivery and set a cleanup date. Alerts do not cap costs. Do not enable cloud features until approved.
2. Use a dedicated deployment identity with temporary credentials; verify the account with AWS CLI. Never put credentials in Git, chat, browser or tfvars. Create a local terraform.tfvars from the example, supply the expected 12-digit account ID and unique bucket name. Keep enable_resources=false until approved, then enable it only for an explicitly reviewed plan.
3. Run terraform init and terraform plan -out=reviewed.tfplan with approved account settings; inspect every resource and cost implication. A real plan can query AWS using credentials (unlike the tests). There is no CI apply. Do not apply until explicit approval. No EC2, RDS, NAT gateway, load balancer, CloudWatch logs, GPU, or managed vector database are created by this module.
4. After an approved apply, attach the resulting policy ARN(s) to a dedicated existing workload identity after checking effective permissions; the module deliberately does not choose a role trust policy or attach permissions automatically. Supply S3/Bedrock environment settings described in phases 10 and 11. Neither AWS feature auto-enables. Test fictional data only. Bedrock optional policy must list all approved inference target and project resources required for the specific model/profile and region, including destination resources where applicable. The policy is not evidence that subscription or model access is available.
5. Store state and saved plans securely, never commit them; the example uses local state only. For a real team, use an approved encrypted remote backend with locking and restricted access. Switching enable_resources to false after deployment plans deletion, not a temporary pause. Disable application cloud flags first, review the destroy plan, explicitly remove approved demo objects and detach policies as needed. The bucket has force_destroy=false, so nonempty data cannot be automatically emptied on deletion. Verify actual AWS cleanup and billing.

This module provisions storage and IAM policies only, not a hosted compute service, PostgreSQL, or a public app. Application tenant separation is not independent IAM isolation. No budget, runtime role, production auth, or infrastructure deployment is claimed.
