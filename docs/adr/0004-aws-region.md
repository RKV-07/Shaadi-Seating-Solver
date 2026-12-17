# 0004. AWS region

- **Status:** Proposed (fill in after the Bedrock check in [Pre-event prep](../prep.md))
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
| Region chosen | |
| Claude model ID | |
| Invoked via | direct / inference profile `…` |
| Quota (requests/min, tokens/min) | |
| Checked on | |

## Consequences
- The CDK stack pins this region, and `cdk bootstrap` runs once in it.
- If Bedrock is only reachable through an inference profile, the API Lambda's IAM policy must allow the profile ARN and the underlying model ARNs in each destination region.
