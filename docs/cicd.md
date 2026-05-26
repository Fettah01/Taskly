# CI/CD Pipeline

## Overview

TaskBot uses a two-stage CI/CD pipeline:

| Stage | Tool | Trigger |
|---|---|---|
| **Continuous Integration** | GitHub Actions | Every push / PR to `main` |
| **Continuous Deployment** | Railway (auto-deploy) | Every push to `main` |

```
Developer → git push → GitHub
                          │
                          ├─► GitHub Actions (CI)
                          │       └── pytest 345 tests + coverage report
                          │
                          └─► Railway (CD)
                                  └── redeploy worker process
```

---

## Continuous Integration — GitHub Actions

### Configuration file

`.github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.14"
          cache: "pip"

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run tests with coverage
        env:
          TELEGRAM_BOT_TOKEN: "fake_token_for_ci"
          GEMINI_API_KEY: "fake_key_for_ci"
        run: pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html

      - name: Upload coverage report
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: coverage-report
          path: htmlcov/
          retention-days: 14
```

### Pipeline steps

| Step | What it does |
|---|---|
| `checkout@v4` | Clones the repository at the triggering commit |
| `setup-python@v5` | Installs Python 3.14, caches pip packages across runs |
| `pip install` | Installs all dependencies from `requirements.txt` |
| `pytest` | Runs all 345 unit tests with `--cov=app` coverage |
| `upload-artifact@v4` | Saves the HTML coverage report for 14 days |

### Fake credentials

The test suite does not make live API calls. Fake values are injected as environment variables:

```
TELEGRAM_BOT_TOKEN: "fake_token_for_ci"
GEMINI_API_KEY:     "fake_key_for_ci"
```

All Telegram bot methods and Gemini API calls are mocked inside the tests with `unittest.mock.patch`, so no real tokens are ever needed during CI.

### Coverage artifact

After every run, an HTML coverage report is uploaded as a build artifact named `coverage-report`. It can be downloaded from the **Actions** tab on GitHub for up to 14 days.

## Continuous Deployment — Railway

### Platform

[Railway](https://railway.app) is a PaaS (Platform as a Service) that runs the bot as a **worker** process — no web server or HTTP port is needed because the bot communicates with Telegram via long-polling.

### Process declaration

`Procfile`:

```
worker: python run.py
```

Railway reads this file and starts `python run.py` as the process to manage.

### Deployment trigger

Railway is connected to the GitHub repository. Every push to `main` automatically triggers a new deployment:

1. Railway pulls the latest code from `main`
2. Installs Python dependencies (`requirements.txt`)
3. Restarts the worker process with the new code

There is no manual deploy step — merging to `main` is sufficient.

### Environment variables

Secrets are configured in the Railway project dashboard, never in code or `.env` files:

| Variable | Required | Description |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Yes | Telegram bot token from @BotFather |
| `GEMINI_API_KEY` | Yes | Google Gemini API key |
| `GEMINI_MODEL` | No | Model name (default: `gemini-2.5-flash`) |
| `DATABASE_PATH` | No | SQLite path (default: `data/taskbot.db`) |
| `DEFAULT_TIMEZONE` | No | Fallback timezone (default: `Asia/Tashkent`) |
| `DAILY_SUMMARY_HOUR` | No | Hour for morning digest (default: `9`) |

### SQLite persistence

Railway's filesystem is **ephemeral** — it resets on every redeploy. This means `data/taskbot.db` is wiped with each new deployment.

Options for persistent data:

| Option | How |
|---|---|
| **Railway volume** | Attach a persistent volume in the Railway dashboard, mount it at `/app/data` |
| **Hosted database** | Add Railway's PostgreSQL plugin and migrate `database.py` to use `asyncpg` instead of `aiosqlite` |

---

## Full Flow: Code Change to Production

```
1. Developer writes code and tests locally
       │
       ▼
2. git push origin main
       │
       ├─► GitHub Actions starts immediately
       │       ├── Runs pytest (345 tests)
       │       ├── Generates coverage report
       │       └── Uploads HTML artifact
       │
       └─► Railway detects push
               ├── Pulls latest code
               ├── Installs dependencies
               └── Restarts worker (python run.py)
                       └── Bot is live with new code
```

CI and deployment run in parallel. If tests fail in CI, the GitHub check is marked red — but Railway deploys anyway (Railway's deploy is independent of GitHub Actions). For stricter control, Railway can be configured to only deploy when CI passes by using Railway's API from a CI step.

---

## Current Test Metrics

| Metric | Value |
|---|---|
| Total tests | 345 |
| Pass rate | 100% |
| Overall coverage | 81% |
| Execution time | ~4.5 seconds |
| Python version (CI) | 3.14 |

See [`docs/testing/test_execution_results.md`](testing/test_execution_results.md) for full run history.
