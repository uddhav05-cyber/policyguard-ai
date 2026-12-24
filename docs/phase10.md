# Phase 10 — optional AWS S3 source archive

PolicyGuard still runs locally by default. An optional S3 adapter archives original text bytes or PDFs after validating them and before indexing extracted text into PostgreSQL. Neither S3 nor Bedrock is required for local development.

## Flow

1. API authenticates the demo tenant; validates source and size (PDF max 10 MB / 100 pages).
2. With archive mode enabled, PUT to `policyguard/<server-selected tenant>/<SHA-256 of raw bytes>.<txt|pdf>`.
3. The single encrypted conditional PUT includes a SHA-256 checksum and the expected AWS account owner. An existing key (HTTP 412 PreconditionFailed) is treated as a duplicate. Other AWS errors fail the upload with HTTP 503, without indexing.
4. Existing pgvector ingestion proceeds after successful archival. The API response includes archive key, raw-byte digest and whether S3 created the object. With the archive disabled, the existing API response is unchanged.

The raw-byte S3 hash and the extracted-pages PostgreSQL digest are different by design. Two different PDFs can produce identical extracted text. The archive reference is currently returned to the caller, not persisted in PostgreSQL. S3 and PostgreSQL do not share a transaction: an index failure can leave an archived object; repeat submission is safe with respect to overwriting that same key. A 412 does not independently verify the existing object's bytes; only use a dedicated bucket/prefix with controlled writers. Archive read, reconciliation, deletion and retention are future work. Source deletion must eventually cover both stores; do not use confidential material.

## Budget gate — do not create resources yet

- Confirm the AWS account's plan, remaining credits, expiry, selected region and service eligibility in the Billing console before enabling archival. A paid plan can incur charges; free-plan eligibility and eligible services depend on the account. See [Free Tier FAQ](https://aws.amazon.com/free/free-tier-faqs/) and [S3 pricing](https://aws.amazon.com/s3/pricing/).
- Set a low budget alert, watch actual and forecast costs, and agree on a cleanup date. Alerts are not a hard usage limit. Duplicate PUT attempts and retry requests may still count toward charges.
- No AWS credentials, resources, real API requests, or Terraform apply are needed for local tests.

## After explicit approval, configure a dedicated general-purpose demo bucket

Use Block Public Access (all four settings), bucket-owner-enforced object ownership, SSE-S3 encryption, disabled ACLs, no public policies, and TLS-only access. Do not enable paid optional features by default. Choose a unique bucket name and region after confirming eligibility. Review AWS [Block Public Access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html) and [conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html).

Review `infra/s3-app-policy.example.json`; replace its bucket placeholder and attach the restricted identity policy to a dedicated app role, not a broad administrator principal. This example allows only conditional encrypted writes under alpha/beta. It does not create a role, bucket, or bucket policy, and does not override other permissions. The demo app role can write both tenant prefixes; application authorization selects the tenant, not IAM identity per tenant. Production requires verified tenant membership and stronger authorization.

Use temporary credentials via the [SDK credential chain](https://docs.aws.amazon.com/boto3/latest/guide/credentials.html) (e.g. IAM Identity Center or workload role). Never paste credentials into the frontend, chat, .env, GitHub or a public repository. The backend requires:

```bash
pip install -r requirements-aws.txt
export POLICYGUARD_ARCHIVE_MODE=s3
export POLICYGUARD_S3_BUCKET=your-dedicated-private-bucket
export POLICYGUARD_S3_OWNER=your-12-digit-account-ID
export AWS_REGION=ap-south-1
```

Then restart the local advanced backend. This is an opt-in that makes real chargeable AWS requests. Set `POLICYGUARD_ARCHIVE_MODE=off` to disable future archive writes. This does not delete existing objects. Use the AWS Console to review and explicitly clean up the demo bucket after testing, including versions if enabled. Do not expose demo authentication publicly.

## Verification and limitations

`python -m pytest tests/test_archive.py -q` after installing requirements-dev and requirements-aws. Botocore Stubber validates request parameters and error handling without network calls. API tests use dependency-injected fake index/archive. Local syntax compilation and TestClient smoke checks passed in the development environment, which lacks boto3 and pytest. The CI suite installs boto3 and tests the updated FastAPI/Starlette dependency constraints; check the actual run for results. No live S3 integration, Terraform provisioning, Bedrock inference, IAM policy enforcement, or cost claims have been validated.
