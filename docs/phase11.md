# Phase 11 — model portability and evaluation

Local Ollama remains the default. The API selects the provider server-side, not from untrusted browser input. Both providers receive the exact same system instruction, question and selected evidence. The verifier only accepts quote IDs and exact source substrings; malformed output and truncated Bedrock or Ollama completions abstain. This validates source membership, not relevance or factual truth.

## Local use
Follow Phase 03 and Phase 06, start Ollama on localhost and pull the configured model. Keep POLICYGUARD_LLM_PROVIDER=ollama. POST /v2/answer with your demo key and a question. Successful inference responses (including abstention) include provider, model, observed adapter latency in milliseconds, input tokens, output tokens; counts may be null when not reported. No inference metadata if retrieval was empty. No payload text is logged by this adapter. This does not constitute durable monitoring.

## Cloud opt-in
Do not enable until the AWS account's plan, credits, expiry, region, model availability, model terms, data handling and pricing have been verified and the user explicitly approves. See [Bedrock Converse](https://docs.aws.amazon.com/boto3/latest/reference/services/bedrock-runtime/client/converse.html), [model access](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html), and [pricing](https://aws.amazon.com/bedrock/pricing/). Calling certain third-party models can initiate a subscription. Use fictional data only. Verify model support for system prompts and Converse before use. Use temporary credentials via the SDK credential chain, not hard-coded keys. Scope runtime permissions to the approved inference target and project as applicable; do not grant administrator or marketplace subscription permissions to the app role.

```bash
pip install -r requirements-aws.txt
export AWS_REGION=your-approved-region
export POLICYGUARD_BEDROCK_MODEL=your-approved-model-or-inference-profile
export POLICYGUARD_LLM_PROVIDER=bedrock
export POLICYGUARD_BEDROCK_ENABLED=yes
```

Restart the backend. Both flags are required. There is no automatic cloud fallback or automatic retry (one SDK attempt). Each request caps the serialized question/evidence at 32,000 UTF-8 bytes and output at 500 tokens. These limits are not a hard spending cap; input tokens depend on tokenizer and model, calls can accumulate, rejected requests may cost money, credits and rates may vary, and Bedrock receives evidence and the question. No real AWS request was made in development. Return the provider setting to ollama and enabled to no to stop cloud inference.

## Comparative evaluation

Run from the repository root:

```bash
python -m evaluations.model_compare --provider ollama
# Only after separate approval; six potentially chargeable calls:
python -m evaluations.model_compare --provider bedrock --confirm-cloud
```

Supply both --input-usd-per-million and --output-usd-per-million only after checking the selected model, region and pricing. Rates are operator-entered, not hardcoded, and estimates are not bills (no cache, provisioned throughput, taxes, discounts, or other fees included). Unknown token counts result in unknown cost.

The runner uses six hand-labelled fictional questions and three identical evidence passages, including irrelevant evidence and an embedded instruction. Strict exact expected excerpt matching and unanswerable abstention are measured separately. The strict metric penalizes additional valid context or partial quotes, and this tiny dataset does not establish general quality. Retrieval, reranking and embeddings are intentionally held fixed to isolate generation. Run both with the same dataset, save their JSON separately, and compare the observed values. No live model benchmark results are claimed. Tests use mocked Ollama and Botocore Stubber for Bedrock, not live inference. Continuous cost limits, durable telemetry, production auth, and Terraform provisioning are pending.
