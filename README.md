# TaskBot AI — Telegram Task Manager

A smart Telegram bot for personal task management, powered by **Google Gemini AI**.
Create tasks in plain English, get auto-categorization, priority prediction, deadline reminders, and a daily productivity digest — all without leaving Telegram.

---

## Features

| Feature | Description |
|---|---|
| **AI Task Creation** | Describe tasks in plain English — Gemini extracts title, deadline, category & priority automatically |
| **Auto-Categorization** | Classifies every task into: work / study / personal / health / finance / general |
| **Priority Prediction** | AI suggests high / medium / low based on urgency language and deadline proximity |
| **Smart Reminders** | Sends a notification 30 minutes before every task deadline |
| **Daily Digest** | Morning summary at 9 AM — top pending tasks + AI-generated motivational message |
| **Productivity Stats** | Completion rate, overdue count, top category, and personalized coaching |
| **Full Task CRUD** | Create, list, filter, view, edit, complete, and delete tasks |
| **Timezone-Aware Deadlines** | Deadlines stored in UTC, displayed in each user's configured timezone |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Bot Framework | python-telegram-bot 22.6 (async) |
| AI / NLP | Google Gemini API via `google-genai` |
| Database | SQLite via `aiosqlite` (async, local file) |
| Scheduler | APScheduler 3.x (AsyncIOScheduler) |
| Timezones | pytz |
| Config | python-dotenv |
| Testing | pytest + pytest-asyncio + pytest-cov |
| Deployment | Railway (PaaS) |
| CI/CD | GitHub Actions |

---

## Project Structure

```
taskbot/
├── run.py                   # Entry point — start the bot from here
├── requirements.txt
├── Procfile                 # Railway worker process declaration
├── .env.example             # Copy to .env and fill in your keys
├── .gitignore
│
├── .github/
│   └── workflows/
│       └── ci.yml           # GitHub Actions CI pipeline
│
├── config/
│   ├── __init__.py
│   └── settings.py          # Centralized env var loading
│
├── app/
│   ├── __init__.py
│   ├── main.py              # Registers all handlers, starts scheduler
│   │
│   ├── bot/
│   │   ├── __init__.py
│   │   ├── handlers.py      # Command handlers (/start, /mytasks, /done, /stats, …)
│   │   ├── conversations.py # ConversationHandlers for /addtask and /edittask flows
│   │   ├── keyboards.py     # ReplyKeyboard and InlineKeyboard builders
│   │   ├── constants.py     # Shared string constants, button label→DB value maps
│   │   ├── utils.py         # Message lifecycle helpers (_delete, _safe_edit)
│   │   └── reminders.py     # Deadline alerts & daily digest scheduler jobs
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── database.py      # Async SQLite CRUD layer
│   │   ├── formatters.py    # MarkdownV2 message formatting helpers
│   │   ├── utils.py         # Shared utilities (parse_deadline)
│   │   └── logger.py        # Logging configuration
│   │
│   └── services/
│       ├── __init__.py
│       └── ai_service.py    # Google Gemini integration
│
├── tests/                   # 345 automated tests — 92% app coverage
│   ├── conftest.py
│   ├── test_ai_service.py
│   ├── test_conversations.py
│   ├── test_database.py
│   ├── test_formatters.py
│   ├── test_handlers.py
│   ├── test_keyboards.py
│   └── test_reminders.py
│
├── docs/
│   ├── cicd.md              # CI/CD pipeline reference
│   └── testing/
│       ├── test_strategy&test_plan.md
│       ├── test_cases.md          # 75 manual test cases
│       └── test_execution_results.md
│
└── data/
    └── taskbot.db           # Auto-created on first run (gitignored)
```

---

## Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Required | Default | Description |
|---|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Yes | — | Get from [@BotFather](https://t.me/BotFather) on Telegram |
| `GEMINI_API_KEY` | Yes | — | Get free from [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) |
| `GEMINI_MODEL` | No | `gemini-2.5-flash` | Use `gemini-2.5-pro` for higher quality |
| `DATABASE_PATH` | No | `data/taskbot.db` | Path to SQLite file |
| `DEFAULT_TIMEZONE` | No | `Asia/Tashkent` | Fallback timezone for reminders |
| `DAILY_SUMMARY_HOUR` | No | `9` | Hour to send morning digest (24h format) |

**Example `.env`:**
```
TELEGRAM_BOT_TOKEN=<your-telegram-token>
GEMINI_API_KEY=<your-gemini-key>
GEMINI_MODEL=gemini-2.5-flash
DEFAULT_TIMEZONE=Asia/Tashkent
DAILY_SUMMARY_HOUR=9
```

---

## Installation & Running Locally

### Step 1 — Clone the repository

```bash
git clone <your-repo-url>
cd taskbot
```

### Step 2 — Get your API keys

**Telegram Bot Token:**
1. Open Telegram and search for **@BotFather**
2. Send `/newbot` and follow the prompts
3. Copy the token you receive

**Google Gemini API Key:**
1. Go to [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click **Create API Key** and copy it

### Step 3 — Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your API keys:

```
TELEGRAM_BOT_TOKEN=<your-telegram-token>
GEMINI_API_KEY=<your-gemini-key>
GEMINI_MODEL=gemini-2.5-flash
DATABASE_PATH=data/taskbot.db
DEFAULT_TIMEZONE=Asia/Tashkent
DAILY_SUMMARY_HOUR=9
```

⚠️ **Important:** Never commit the `.env` file to version control. It's already in `.gitignore`.

### Step 4 — Create and activate a Python virtual environment

On macOS / Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

**Why a virtual environment?** Modern Python installations (especially on macOS) prevent direct system-wide package installation. A virtual environment isolates your project dependencies and avoids permission issues.

### Step 5 — Install dependencies

With the virtual environment activated, install all required packages:

```bash
pip install -r requirements.txt
```

This installs:
- `python-telegram-bot` — Telegram bot framework
- `google-genai` — Google Gemini AI integration
- `aiosqlite` — Async SQLite database
- `apscheduler` — Task scheduling
- `python-dotenv` — Environment variable loading
- `pytz` — Timezone support
- Testing tools (pytest, pytest-asyncio, pytest-cov)

### Step 6 — Verify environment setup (optional)

To confirm that environment variables are loaded correctly:

```bash
python3 -c "from config.settings import TELEGRAM_BOT_TOKEN, GEMINI_API_KEY; print('Token:', TELEGRAM_BOT_TOKEN[:20] + '...' if TELEGRAM_BOT_TOKEN else 'NOT SET'); print('Gemini:', GEMINI_API_KEY[:20] + '...' if GEMINI_API_KEY else 'NOT SET')"
```

You should see both tokens loaded (first 20 characters followed by `...`).

### Step 7 — Run the bot

With the virtual environment still activated:

```bash
python3 run.py
```

You should see:
```
INFO | __main__ — TaskBot application started
INFO | app.main — Database initialised and bot commands registered.
INFO | app.main — Reminder scheduler started.
INFO | app.main — Bot is running. Press Ctrl+C to stop.
```

### Step 8 — Test the bot

1. Open Telegram
2. Search for your bot (use the username from @BotFather)
3. Send `/start` to register and see the main menu
4. Try `/help` to see all available commands

### Troubleshooting

#### `TELEGRAM_BOT_TOKEN is not set`
- Verify `.env` file exists in the project root
- Check that `.env` has valid token values (not empty)
- Make sure `config/settings.py` is loading from `.env` using `load_dotenv()`
- Restart the terminal and reactivate the virtual environment

#### `ModuleNotFoundError: No module named 'telegram'`
- Ensure virtual environment is activated: `source venv/bin/activate`
- Reinstall dependencies: `pip install -r requirements.txt`
- Verify pip install completed without errors

#### `No such file or directory: data/taskbot.db`
- This is normal on first run — the database is created automatically
- If the error persists, ensure the `data/` directory exists: `mkdir -p data/`

#### Permission issues on macOS/Linux
- Use a virtual environment (Step 4)
- Never use `sudo pip install` — it bypasses virtual environments
- If you see "externally-managed-environment" error, you must use a venv

---

## Bot Commands

### Task Creation
| Command | Description |
|---|---|
| `/addtask` | Step-by-step wizard — title → description → category → priority → deadline |
| `/addtask_ai` | Natural language input — AI parses everything automatically |

### Task Management
| Command | Description |
|---|---|
| `/mytasks` | List all your active tasks (tap any task to view full details) |
| `/mytasks pending` | Filter by status: `pending`, `done`, `in_progress` |
| `/mytasks work` | Filter by category: `work`, `study`, `personal`, `health`, `finance`, `general` |
| `/mytask <id>` | View full details for a single task — e.g. `/mytask 3` |
| `/done <id>` | Mark a task as completed — e.g. `/done 3` |
| `/edittask <id>` | Edit any field of a task — e.g. `/edittask 5` |
| `/deletetask <id>` | Delete a task with confirmation prompt — e.g. `/deletetask 2` |

### Insights & Settings
| Command | Description |
|---|---|
| `/stats` | Productivity dashboard — completion rate, overdue count, AI coaching message |
| `/settimezone <tz>` | Set your timezone — e.g. `/settimezone Asia/Tashkent` |
| `/start` | Register your account and see the welcome message |
| `/help` | Show the full command reference inside the bot |

---

## Task Detail View

When you tap a task in `/mytasks`, or use `/mytask <id>`, the bot shows a full task card with reply action buttons:

- **Done** — marks the task complete immediately
- **Edit** — opens the edit wizard (title, description, category, priority, deadline, status)
- **Delete** — prompts for confirmation before deleting

---

## AI Examples

Send any of these to `/addtask_ai`:

```
Submit the quarterly report by this Friday, it's urgent
→ Title:    Submit quarterly report
→ Category: work
→ Priority: high
→ Deadline: Friday 09:00
```

```
Buy groceries tomorrow at 5 PM
→ Title:    Buy groceries
→ Category: personal
→ Priority: medium
→ Deadline: tomorrow 17:00
```

```
Study for the math exam next Monday morning
→ Title:    Study for math exam
→ Category: study
→ Priority: high
→ Deadline: next Monday 09:00
```

```
Pay electricity bill sometime this week
→ Title:    Pay electricity bill
→ Category: finance
→ Priority: medium
→ Deadline: null
```

---

## Database Schema

The SQLite database is created automatically at `data/taskbot.db` on first run.

**`users` table**
```
user_id | username | full_name | timezone | language | created_at | last_active
```

**`tasks` table**
```
id | user_id | title | description | status | category | priority | deadline | created_at | updated_at | reminded_at
```

- `status`: `pending` | `in_progress` | `done` | `cancelled`
- `category`: `work` | `study` | `personal` | `health` | `finance` | `general`
- `priority`: `high` | `medium` | `low`
- `deadline`: stored as UTC ISO-8601 (`YYYY-MM-DDTHH:MM:SS`), displayed in the user's configured timezone

---

## Testing

### Automated tests

```bash
pytest tests/ -v --cov=app --cov-report=term-missing
```

| Metric | Value |
|---|---|
| Total tests | 345 |
| Pass rate | 100% |
| App coverage | 92% |
| Execution time | ~4.5 s |

### Manual tests

75 manual test cases covering all bot features end-to-end in Telegram.

| Metric | Value |
|---|---|
| Tests executed | 63 / 75 |
| Pass | 63 |
| Fail | 0 |
| Not Run | 12 (require live timing or multi-account setup) |

Full results: [`docs/testing/test_execution_results.md`](docs/testing/test_execution_results.md)

---

## CI/CD Pipeline

Every push to `main` triggers two parallel processes:

| Process | Tool | What happens |
|---|---|---|
| **CI** | GitHub Actions | Runs 345 tests, generates HTML coverage report, uploads artifact |
| **CD** | Railway | Pulls latest code, restarts the worker process automatically |

### GitHub Actions

Pipeline defined in `.github/workflows/ci.yml`. Steps:

1. Checkout code
2. Set up Python 3.14 (pip cache enabled)
3. `pip install -r requirements.txt`
4. `pytest tests/ -v --cov=app --cov-report=html` with fake API tokens
5. Upload HTML coverage report as artifact (retained 14 days)

### Railway Deployment

The bot runs as a **worker** process on [Railway](https://railway.app) — no HTTP server needed (Telegram uses long-polling).

- `Procfile` declares: `worker: python run.py`
- Railway auto-deploys on every push to `main`
- All secrets (`TELEGRAM_BOT_TOKEN`, `GEMINI_API_KEY`, etc.) are set in the Railway dashboard

> **SQLite note:** Railway's filesystem is ephemeral — the database resets on each redeploy. Attach a Railway persistent volume at `/app/data` for production use.

Full CI/CD reference: [`docs/cicd.md`](docs/cicd.md)

---

## Documentation

| Document | Description |
|---|---|
| [`docs/cicd.md`](docs/cicd.md) | CI/CD pipeline — GitHub Actions config, Railway setup, full deploy flow |
| [`docs/testing/test_strategy&test_plan.md`](docs/testing/test_strategy&test_plan.md) | Test strategy, scope, environments, and test plan |
| [`docs/testing/test_cases.md`](docs/testing/test_cases.md) | 75 manual test cases with steps, expected results, and status |
| [`docs/testing/test_execution_results.md`](docs/testing/test_execution_results.md) | Full test run history — 5 runs with coverage reports and bug log |

---

## Notes

- Each user's tasks are fully isolated by their Telegram `user_id`
- Deadline reminders fire **30 minutes before** the deadline, at most once per task
- The daily digest runs at 9 AM in each user's individual timezone
- The bot uses Telegram's **MarkdownV2** formatting throughout
- All Telegram API calls and Gemini API calls are mocked in tests — no live credentials needed to run the test suite
