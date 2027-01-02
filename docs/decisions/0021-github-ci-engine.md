# 21. GitHub CI for the engine; test the workflow before a PR

Date: 2026-12-29
Status: Accepted. The first workflow merged in PR #13.

## Context

Architecture part 9 is CI: "GitHub Actions + uv docs". The repo had no
`.github/workflows/`. The engine already has one check line, run from
`engine/`:

```bash
uv run ruff check . && uv run ruff format --check . && uv run pyright && uv run pytest
```

Decision 3 requires both tests and type checking: "Tests and type checking
complement each other." A passing pytest run is not enough: `test_config.py`
imported `LadderRules` from `talk_engine.config` after that class moved to
`ladder.py`. Pytest passed; pyright reported `reportPrivateImportUsage`.

GitHub's CI page: "You can build and test updates locally before pushing
code to a repository, or you can use a CI server."
(`https://docs.github.com/en/actions/get-started/continuous-integration`)

## Decision

1. **GitHub Actions** runs CI. The first slice checks only the engine, not
   Next.js.
2. The workflow lives at `.github/workflows/engine.yml`. It runs on pull
   requests targeting `main`, and on pushes to `main`.
3. The job token is read-only: `permissions: contents: read`. The trigger is
   `pull_request`, not `pull_request_target`.
4. Actions are pinned to a full commit SHA. uv is installed with
   `astral-sh/setup-uv`. Python comes from `engine/.python-version`.
   Dependencies come from `uv sync --locked`.
5. CI runs the same four checks as the laptop: Ruff lint, Ruff format,
   pyright, pytest. Keep both pytest and pyright.
6. Before opening a PR, test in this order:
   1. Run the check line on the laptop.
   2. Run `actionlint` on the workflow YAML.
   3. Run `act pull_request` to rehearse the workflow in Docker.
   4. Push and open the PR. Only GitHub proves the real runner.

## Consequences

- A local pass is not a GitHub pass. PR #13 proved the real runner:
  ruff, format, pyright, and 230 pytest runs passed.
- `actionlint` and `act` were not installed or run for this first slice.
- CI reports on the PR. It is not yet a required status check, so a red
  run does not block merge.
- Next.js, deploy, and secrets stay out of this first workflow.
- SHA pins and `ubuntu-latest` will need later updates.
