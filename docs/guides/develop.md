# Develop and test

This guide covers running the tests, making common changes and publishing these docs.

## Set up

Install [uv](https://docs.astral.sh/uv/). It fetches the right Python version and libraries whenever you run
a command, so there is nothing to activate. Every command below starts the same way, so a shortcut helps:

=== "Bash or Zsh"

    ```bash
    dev() { uv run --no-project --python 3.12 --with-requirements requirements-dev.txt "$@"; }
    ```

=== "Fish"

    ```fish
    function dev; uv run --no-project --python 3.12 --with-requirements requirements-dev.txt $argv; end
    ```

Run these from the root of the repository:

| Command | What it does |
|---------|--------------|
| `dev python api/local.py` | Starts the API at `http://127.0.0.1:8080` |
| `dev pytest` | Runs all tests |
| `dev pytest tests/test_engine.py` | Runs only the engine tests |
| `dev python -m engine.bench` | Times three 400-guest weddings |

None of them contacts AWS. The tests and the local server use [moto](https://docs.getmoto.org/), which
imitates DynamoDB in memory.

## Find the right file

| Folder | Responsibility |
|--------|----------------|
| `engine/` | Decides who sits where. Must not import anything from AWS or `api/` |
| `api/` | Handles requests, checks input and stores data |
| `infra/` | Describes the AWS resources |
| `tests/` | Tests for the engine and the API |

`api/local.py` takes the place of API Gateway on your computer. It passes requests to the same `handler.py`
that runs on AWS.

## Add an endpoint

1. Add the route and a function name to `api/routes.py`.
2. Write that function in `api/handler.py`. It receives the request and returns a status and a body.
3. Check any input in `api/validate.py`, with error messages a wedding planner would understand.
4. Add a test to `tests/test_api.py`.
5. Describe it in the [API reference](../architecture/05-api.md).

API Gateway picks up the route on the next deployment. Any path containing `{id}` requires the edit token
automatically.

## Add a rule type

1. In `engine/rules.py`, define when a finished plan keeps the rule.
2. In `engine/solve.py`, describe the rule to the solver and give it a weight in `SOFT_WEIGHTS`.
3. Allow the new type in `api/validate.py`.
4. Add a small test to `tests/test_engine.py` where the right answer is obvious.
5. Add it to [the rule table](../architecture/03-seating-engine.md#the-rules).

Steps 1 and 2 describe the same rule in two independent ways on purpose. The tests compare them, which
catches mistakes in either one.

## Edit these docs

The docs are Markdown files in `docs/`, built with MkDocs Material. Preview them with live reload:

```bash
uv run --no-project --python 3.12 --with-requirements requirements-docs.txt mkdocs serve
```

The preview uses port 8000. A new page must also be added to `nav` in `mkdocs.yml`. When a change alters the
design, record the reason as a [decision](../adr/index.md).

## How the docs are published

`.github/workflows/docs.yml` builds and publishes the site to GitHub Pages on every push to `main`. Pushing
several commits together publishes once, with all of them included. If a second push arrives while the first
is still running, the older run is cancelled and only the newest version is published.

A broken link fails the build, and the site that is already online stays as it was.

!!! note "One-time setup"
    A repository admin must open **Settings → Pages** and set **Source** to **GitHub Actions**. Until then,
    the publishing step fails.
