# IIM Sambalpur Timetable

A simple timetable application for IIM Sambalpur.

## Features
- View timetable information
- Admin interface for managing content
- Responsive web interface
- Per-user PGP 1 / PGP 2 timetable selection

## Timetable sync configuration
Set `GOOGLE_SHEET_SYNC_URL` to the PGP 1 sheet proxy URL and
`GOOGLE_SHEET_SYNC_URL_PGP2` to the PGP 2 sheet proxy URL. The daily sync and
`/api/cron/sync` import each configured cohort separately. Existing databases
are upgraded at app startup with cohort columns.

## Run locally
1. Install dependencies:
   ```bash
   pip install flask
   ```
2. Start the app:
   ```bash
   python app.py
   ```
3. Open http://127.0.0.1:5000/
