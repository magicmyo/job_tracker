# Job Tracker

A simple, single-user personal job-application tracker. Log every application you send, advance it through stages (reply → interview → offer), and watch your pipeline on an analytics dashboard.

Built with **Django 5.2**, server-rendered templates, [Pico.css](https://picocss.com), and [Chart.js](https://www.chartjs.org). No frontend build step. SQLite database. No authentication.

> Written with [Claude Code](https://claude.com/claude-code).

---

## Features

- **Dashboard** — KPIs (total applied, reply rate, interview rate, avg response time), application funnel chart, status breakdown doughnut, and applications-per-week bar chart
- **Application list** — color-coded status badges, one-click status advance, edit and delete
- **CSV import / export** — bulk-import past applications or back up your data
- **Themes** — light, dark, and system (auto) color modes plus 11 visual themes (Glassmorphism, Neomorphism, Brutalism, Cyberpunk, and more)
- **PWA** — installable on desktop or mobile, works offline

---

## Screenshots

### Dashboard
![Dashboard](docs/screenshots/job1.png)
*KPIs, application funnel, status breakdown, and applications-per-week.*

### Applications
![Applications](docs/screenshots/job2.png)
*Full application list with status badges, one-click advance, and CSV import/export.*

### Add application
![Add application](docs/screenshots/job3.png)
*Quick form to log a new application — company, position, URL, date, and notes.*

### Settings
![Settings](docs/screenshots/job4.png)
*Light/dark/system color mode and 11 visual themes.*

---

## Setup

Requires **Python 3.10+**.

### Windows (PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
.\venv\Scripts\python manage.py migrate
.\venv\Scripts\python manage.py runserver
```

Open http://localhost:8000 in your browser.

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://localhost:8000 in your browser.

---

## Running tests

```powershell
.\venv\Scripts\python manage.py test tracker
```

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Django 5.2 |
| Database | SQLite (built-in) |
| Styling | Pico.css (CDN) |
| Charts | Chart.js (CDN) |
