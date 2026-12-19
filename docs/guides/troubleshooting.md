# Troubleshooting

Find the message or symptom you are seeing.

## Using the API

### "Wrong or missing edit token" (401)

The token doesn't match the wedding, or the wedding doesn't exist. The API gives the same answer for both so
that nobody can search for weddings. If you are running locally, restarting the server erased the wedding:
create a new one. A lost token can't be recovered.

### "No plan is possible yet" (422)

Read `blockers` in the reply. Each entry describes something to change:

| Blocker | What to do |
|---------|------------|
| More guests than seats | Add a table or increase a capacity |
| A family is bigger than the biggest table | Split it into two family names in the guest list |
| Too many guests locked at a table | Unlock one of those families |
| Families don't fit without splitting one | Add a table, or a few seats to an existing one |

### A rule I care about was broken

Look at its `reason` in `ruleReport`. If the rule is soft, send it again with `"hard": true`. In a re-plan,
you can also send a lower `moveWeight`, which lets the engine move more people to keep soft rules.

### Too many people moved

Check that you sent `"mode": "replan"`. The `fresh` mode ignores where people sat, except for locked
families. If one family must stay put, lock it before re-planning.

### A lock had no effect

A lock holds a family at its table in the **current plan**. It does nothing before the first plan exists, or
if that table has since been removed.

### My other guests disappeared

`PUT /guests` replaces the whole list. Always send everyone, not only the new arrivals.

## Running locally

### "Address already in use"

Another program, possibly an earlier copy of the server, is using port 8080. Stop it and try again.

## Deploying

### CDK can't find credentials

Your sign-in may have expired. Run `aws login --profile winterh` again and check that `AWS_PROFILE` is set. If
the AWS CLI works but CDK doesn't, hand the credentials over directly:

=== "Bash or Zsh"

    ```bash
    eval "$(aws configure export-credentials --format env)"
    ```

=== "Fish"

    ```fish
    aws configure export-credentials --format fish | source
    ```

### "uv: command not found" during a CDK command

CDK runs `infra/build.sh`, which needs [uv](https://docs.astral.sh/uv/) to package the libraries. Install it
and open a new terminal.

### The API returns "Internal Server Error"

The code stopped unexpectedly. The details are in the logs: `aws logs tail <LogGroupName>`.

## Publishing the docs

### The deploy job fails but the build job passes

GitHub Pages is probably not enabled. See [the one-time setup](develop.md#how-the-docs-are-published).
