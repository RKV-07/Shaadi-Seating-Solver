# Pre-event prep (before 17 Dec, 8 AM IST)

!!! warning "Partly out of date"
    This is the checklist from before the event. Two things changed: **Docker is no longer needed**
    ([ADR 0005](adr/0005-one-lambda.md)), and you should **not** enable IAM Identity Center on a Free
    plan account, because it can end the free credits. Follow the deploy steps in the README instead.

The rules allow *"learning, planning and practice"* before the start, but **no project code**.
Account setup and tool installs are fine.

## Tools (only what was missing on the dev machine)

- [x] **AWS CLI v2**: installed to `~/.local` (`aws --version` → 2.43.x)
- [x] **AWS CDK CLI**: `npm install -g aws-cdk` (`cdk --version` → 2.1150.x)
- [x] **Python 3.12** (matches the Lambda runtime): `uv python install 3.12`
- [ ] **Docker**, needed for the OR-Tools container-image Lambda. Requires sudo:
  ```bash
  sudo apt install docker.io
  sudo usermod -aG docker $USER     # then log out and back in
  docker run hello-world
  ```
- Already present: python3 3.11, node 26, git, gh, uv, OBS, Kdenlive, Shotcut.
- Deferred to 17 Dec: `ortools`, `boto3` (project venv).

## AWS account

- [ ] Sign in or sign up, and claim the Free Tier credits (request Winter Hacks credits through the WeMakeDevs form if needed)
- [ ] Root user: MFA on, then stop using root
- [ ] Billing → Budgets: monthly cost budget, alerts at **$5 / $20 / $50**, plus Free Tier usage alerts
- [ ] IAM Identity Center: a user per teammate, a group with `AdministratorAccess`, MFA on
- [ ] CLI login: `aws configure sso` → profile `winterh` → `aws sts get-caller-identity --profile winterh`
- [ ] Once the region is chosen: `cdk bootstrap aws://<ACCOUNT_ID>/<REGION> --profile winterh`
- [ ] Never create long-lived access keys. SSO only.

## Bedrock access

- [ ] Bedrock → Model catalog → the Claude model. Submit Anthropic's one-time use-case form if prompted
- [ ] On the Free *plan*, if Bedrock is blocked, upgrade to the Paid plan (credits still apply)
- [ ] `aws bedrock list-foundation-models --by-provider anthropic --region <REGION> --profile winterh`
- [ ] One test prompt in the Bedrock console playground
- [ ] Note the model ID, and whether it goes **direct or through a cross-region inference profile**
- [ ] Service Quotas: check the model's requests/tokens per minute, and request an increase now if it's low

## Region

- [ ] Apply the rule in [ADR 0004](adr/0004-aws-region.md) and fill in its table
