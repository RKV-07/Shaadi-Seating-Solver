# Deploy to AWS

This guide puts the API in your own AWS account. You end up with a public URL, backed by one Lambda
function and one DynamoDB table.

!!! warning "Not yet tested on AWS"
    The stack generates correctly and its package runs on a laptop, but we have not completed a first
    deployment. Expect to fix something small.

## Before you begin

You need:

- An AWS account, and an IAM user with console access, `AdministratorAccess` and MFA. Don't use root.
- AWS CLI 2.32 or newer, Node.js and [uv](https://docs.astral.sh/uv/)
- The CDK command line: `npm install -g aws-cdk`
- A budget alert, set under **Billing and Cost Management → Budgets**

Docker is not required.

!!! danger "Free plan accounts"
    Don't enable IAM Identity Center or AWS Organizations. According to the
    [AWS Free Tier terms](https://aws.amazon.com/free/terms/), joining an organization moves the account to
    the Paid plan and ends its free credits.

## 1. Sign in

=== "Bash or Zsh"

    ```bash
    aws login --profile winterh
    export AWS_PROFILE=winterh
    aws sts get-caller-identity
    ```

=== "Fish"

    ```fish
    aws login --profile winterh
    set -x AWS_PROFILE winterh
    aws sts get-caller-identity
    ```

Choose `ap-south-1` (Mumbai) when asked for a region. The last command should show your IAM user. The sign-in
is temporary, so you will need to repeat it from time to time.

## 2. Prepare the account

```bash
cd infra
cdk bootstrap
```

You do this once per account and region. It creates the storage and roles that CDK uses to upload code.

## 3. Review and deploy

```bash
cdk diff
cdk deploy
```

`cdk diff` lists what will change. `cdk deploy` then asks you to approve the permissions before it creates
anything. Both commands first run `build.sh`, which packages the code and its libraries.

## 4. Check that it works

Use the two values printed at the end of the deployment:

```bash
curl <ApiUrl>/health
aws logs tail <LogGroupName>
```

The first command returns `{"ok": true}`. The second shows the request in the logs. You can now follow the
[quickstart](../quickstart.md) from step 2 with `API=<ApiUrl>`.

## Update

Change the code and run `cdk deploy` again. Saved weddings are kept.

## Remove everything

```bash
cdk destroy
```

!!! danger
    This also deletes the database and every saved wedding. There is no undo.

## Costs

Nothing here runs while idle: Lambda, API Gateway and DynamoDB charge for what you use, and the request
limit in the stack keeps accidental traffic in check. Check **Billing → Bills** the day after you deploy.
