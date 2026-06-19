# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A single-user personal job-application tracker. Django 5.2 with server-rendered templates — no frontend build step, no authentication. Pico.css and Chart.js are loaded from CDN. SQLite database.

## Commands

```powershell
.\venv\Scripts\python manage.py runserver          # dev server at http://localhost:8000
.\venv\Scripts\python manage.py test tracker       # run all tests
.\venv\Scripts\python manage.py test tracker.tests.AdvanceTests              # one test class
.\venv\Scripts\python manage.py test tracker.tests.AdvanceTests.test_response_days  # one test
.\venv\Scripts\python manage.py makemigrations
.\venv\Scripts\python manage.py migrate
```

Fresh setup: `python -m venv venv` → `.\venv\Scripts\pip install -r requirements.txt` → `migrate`.

## Architecture

Single app `tracker`; project config in `config/` (single `settings.py`). All routes live in `tracker/urls.py`, included at root.

### Core model semantics (tracker/models.py)

`Application` has both a `status` field (applied/reply/interview/offer/rejected/no_response) **and** a nullable date per stage (`reply_date`, `interview_date`, `offer_date`, `rejected_date`). This duality is intentional:

- `status` is the current state, used for list display and the status doughnut.
- Stage dates drive the dashboard funnel and KPIs. **Funnel counts are cumulative by date presence, not status** — an application rejected after an interview still counts in the applied/reply/interview bars.
- `advance()` moves status one step forward (applied→reply→interview→offer) and stamps the matching date with today, but never overwrites an existing date. `set_terminal_status()` handles rejected/no_response.
- Avg response time KPI = mean of `(reply_date - applied_date)` over apps with a reply, computed in Python (not SQL) to avoid SQLite date-arithmetic quirks.

### Views (tracker/views.py)

- CRUD via generic CBVs. Create and Update use **different forms** (`forms.py`): the create form is deliberately short (company, position, url, applied_date, notes); the update form exposes all stage dates so the user can backfill/correct them.
- `advance_status` / `set_status` are POST-only FBVs behind the one-click buttons on the list page. `set_status` only accepts rejected/no_response.
- `dashboard` aggregates server-side and passes JSON to Chart.js via `{{ data|json_script }}` in `dashboard.html`; the funnel is a horizontal bar chart (Chart.js has no native funnel type).

### Templates

`tracker/templates/tracker/` — `base.html` (nav, Pico.css, status-badge styles) extended by list/form/delete/dashboard pages. Chart.js is loaded only on the dashboard via the `extra_head` block.
