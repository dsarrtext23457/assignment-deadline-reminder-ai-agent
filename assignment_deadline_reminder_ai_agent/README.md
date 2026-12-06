# Assignment Deadline Reminder AI Agent

A beginner-friendly student project with a Streamlit web dashboard, Telegram bot notifications, SQLite storage, and optional Google Gemini AI assistance.

## Features

- Add, edit (via completion/reopen and fields in database), search, filter, and delete assignments from the web app.
- Add/list/complete/delete assignments using Telegram commands.
- Automatic Telegram reminders approximately 24 hours before, 3 hours before, at the deadline, and once daily while overdue.
- AI-assisted extraction of assignment details from natural-language text.
- AI study plan and prioritization.
- Works without Gemini API key using rule-based fallback for study planning.

## Requirements

- Python 3.10+ (Python 3.12 recommended)
- Telegram account and bot token from `@BotFather`
- Optional Gemini API key from https://aistudio.google.com/apikey
- Internet connection for Telegram and Gemini features

## 1. Setup

Copy `.env.example` to `.env` and fill in your Telegram token. Gemini key is optional.

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and enter your credentials.

## 2. Run the Telegram bot

```powershell
python bot.py
```

Open Telegram, find your bot, and send `/start`. Then send `/myid`.

## 3. Run the web dashboard

Open a second terminal in the same project directory:

```powershell
.venv\Scripts\Activate.ps1
streamlit run app.py
```

Open the local URL shown by Streamlit, normally http://localhost:8501.

In the web app sidebar, paste the Telegram Chat ID returned by `/myid` and save it. Add assignments. The bot process must remain running to send scheduled notifications.

## Telegram commands

- `/start` — connect the chat to the dashboard
- `/myid` — show Telegram Chat ID
- `/add Title | Subject | YYYY-MM-DD HH:MM | Priority`
- `/list` — show pending assignments
- `/done ID` — mark complete
- `/delete ID` — delete
- `/help` — command guide

Example:

```text
/add DBMS Lab Report | DBMS | 2026-12-20 23:59 | High
```

## 4. Docker

Docker Desktop must be installed and running.

```powershell
docker compose up -d --build
docker compose logs -f
```

Web dashboard: http://localhost:8501

Both containers share a persistent Docker volume for the SQLite database. The Telegram bot service must be running for notifications.

Stop:

```powershell
docker compose down
```

Stop and remove stored database volume (DELETES saved assignments):

```powershell
docker compose down -v
```

## 5. GitHub safety

Never commit `.env`. `.gitignore` excludes it. Do not share bot tokens or API keys in screenshots or source code.

## Reminder timing note

The scheduler checks once per minute. Reminder delivery is approximate, not guaranteed to the exact second. The 24-hour and 3-hour reminders use a small time window; if the bot is offline during that window, that reminder can be missed. The due reminder and daily overdue reminder are similarly scheduler-dependent.

## Project architecture

- `app.py`: Streamlit dashboard
- `bot.py`: Telegram bot and reminder scheduler
- `database.py`: SQLite database access
- `ai_assistant.py`: optional Gemini integration and fallback logic
- `data/`: local database directory

## Important project scope

This is a single-student/demo application. It uses one shared configured Telegram chat ID for web-created assignments. For a multi-user production system, add user authentication and a per-user Telegram account mapping.
