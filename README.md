# Shaadi Seating

> *“Seat everyone warm, and keep the peace.”*: Winter Hacks 2026 (AWS × WeMakeDevs)

Seat every wedding guest in minutes. When last-minute chaos hits, fix the plan by moving
**as few guests as possible**, and show exactly what changed.

- Idea overview: [`shaadi-seating-overview.pdf`](shaadi-seating-overview.pdf), built by `make_overview_pdf.py`
- Architecture and design docs: [`docs/`](docs/index.md). Start at the overview map.

> ⏰ Clock rule: no application code before **17 Dec 2026, 8 AM IST**. Docs and planning only until then.

---

## Environment setup

| Tool | Install | Check |
|------|---------|-------|
| AWS CLI v2 | [official zip installer](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) (`./aws/install -i ~/.local/aws-cli -b ~/.local/bin` for no sudo) | `aws --version` |
| AWS CDK CLI | `npm install -g aws-cdk` | `cdk --version` |
| Python 3.12 (Lambda runtime) | `uv python install 3.12` | `uv run --no-project --python 3.12 python -V` |
| Docker | `sudo apt install docker.io && sudo usermod -aG docker $USER` | `docker run hello-world` |

Log in to AWS with SSO (no long-lived keys):

```bash
aws configure sso                       # profile name: winterh
aws sts get-caller-identity --profile winterh
```

The full pre-event checklist (account, budgets, Bedrock access, region) is in
[`docs/prep.md`](docs/prep.md).

---

## Reading the docs

The docs are plain Markdown with [Mermaid](https://mermaid.js.org/) diagrams, so you can read
them in three ways:

1. **On GitHub:** open `docs/index.md`. Mermaid diagrams render natively.
2. **In your editor:** any Markdown preview with Mermaid support (VS Code: *Markdown Preview Mermaid Support*).
3. **As a local site** with search, navigation and dark mode, using
   [MkDocs Material](https://squidfunk.github.io/mkdocs-material/) (instructions below).

### Serve the docs locally

Requires Python 3.9+.

```bash
# one-time setup
python3 -m venv .venv
source .venv/bin/activate          # fish: source .venv/bin/activate.fish
pip install -r requirements-docs.txt

# live-reloading preview → http://127.0.0.1:8000
mkdocs serve

# use another port, or expose it on your LAN for teammates
mkdocs serve -a 0.0.0.0:8001
```

Edit any file in `docs/` and the browser reloads automatically.

### Build and check

```bash
mkdocs build          # static site in ./site/ (strict mode: fails on broken links/nav)
```

Optional: publish to GitHub Pages with `mkdocs gh-deploy` (pushes `site/` to the `gh-pages` branch).

---

## How the docs are organised

```
docs/
  index.md                 # one-page architecture map: start here
  architecture/
    01-context.md          # who uses it, what is outside the system
    02-containers.md       # deployable pieces on AWS
    03-seating-engine.md   # solver model, re-plan, explanations
    04-data-model.md       # entities and DynamoDB keys
    05-api.md              # endpoints and payloads
    06-flows.md            # sequence diagrams: first plan, re-plan, publish
  adr/                     # Architecture Decision Records (one per decision)
  team.md                  # work streams, owners, interfaces
mkdocs.yml                 # site config + navigation
```

### Contributing to the docs

- **Changing a design?** Update the relevant `architecture/` page *and* add an ADR in `docs/adr/`
  (copy the template in `docs/adr/index.md`, take the next number, and add it to `nav` in `mkdocs.yml`).
- **Diagrams** go in a ```` ```mermaid ```` fenced block, never as images, so they stay diffable.
- Run `mkdocs build` before pushing. Strict mode catches broken links.
