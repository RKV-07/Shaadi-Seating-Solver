# 0004. AWS region

- **Status:** Accepted: `ap-south-1`. Confirmed from Anthropic's Bedrock documentation; not yet tried on our account
- **Date:** 2026-12-11

## Context
Every backend piece (Lambda, ECR container images, DynamoDB, S3, Bedrock) should live in one
region, so there is no cross-region latency, cost or IAM complexity. The team is in India, but
Bedrock model availability differs by region.

## Decision rule
1. **`ap-south-1` (Mumbai)** if the Claude model can be invoked there, directly or through an APAC cross-region inference profile.
2. Otherwise **`us-east-1`**, which has the broadest Bedrock coverage. The extra latency doesn't matter for a recorded demo.

CloudFront is global, so the seat-finder page stays fast for guests either way.

## Check results (fill in)

| Item | Value |
|------|-------|
| Region chosen | `ap-south-1` (Mumbai) |
| Claude model ID | `anthropic.claude-opus-5-5` (model access must be switched on in the Bedrock console) |
| Invoked via | `bedrock-mantle` endpoint, **global** routing (Mumbai offers only global routing for Claude) |
| Quota (requests/min, tokens/min) | Default 2 million input tokens per minute; requests per minute set by AWS |
| Checked on | 2026-12-20, from the docs. Still to do: one real call after the first deploy |

## Consequences
- The CDK stack pins this region, and `cdk bootstrap` runs once in it.
- Global routing may process a request in another region; for a seating plan's family names this is acceptable.
- The Lambda's IAM policy allows `bedrock-mantle:CreateInference`. It is open to all resources until the model ARN is confirmed on the first deploy; narrow it then.
