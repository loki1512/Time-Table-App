import os
from pathlib import Path

# ── Load .env for local development ───────────────────────────────────────────
# python-dotenv loads the .env file only if it exists (local machine).
# On Render, no .env file is present — Render injects env vars directly,
# so DATABASE_URL will point to Supabase, not SQLite.
try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).parent / '.env'
    if _env_path.exists():
        load_dotenv(_env_path, override=False)   # override=False → Render's vars win
        print(f'[CONFIG] Loaded .env from {_env_path}')
except ImportError:
    pass  # python-dotenv not installed; fall back to pure env vars


class Config:
    """
    Single config class.  Environment determines which database is used:

        Local dev  → .env sets DATABASE_URL=sqlite:///timetable.db
        Render     → Dashboard sets DATABASE_URL=<supabase-postgres-uri>

    No code changes needed to switch — just the env var.
    """

    # ── Security ──────────────────────────────────────────────────────────────
    SECRET_KEY = os.environ.get('SECRET_KEY', 'iim-sambalpur-timetable-secret-2026')
    CRON_SECRET = os.environ.get('CRON_SECRET', 'iim-timetable-cron-secret-2026')

    # ── Web Push Notifications (VAPID) ─────────────────────────────────────────
    VAPID_PUBLIC_KEY = os.environ.get(
        'VAPID_PUBLIC_KEY',
        'BOcditSh3Ti6xtVAQr81sfsDxnxHxqoEcxj-dOUVIusTrOm2IKRnG__SksXI5kC-YnnfY4RR1Y6JSyhJVBpTgt8'
    )
    VAPID_PRIVATE_KEY = os.environ.get(
        'VAPID_PRIVATE_KEY',
        'JKKuNN43JMCmJys76-Mmv2YAiP0_jjTCNdNLyZA3IHU'
    )
    VAPID_CLAIM_EMAIL = os.environ.get('VAPID_CLAIM_EMAIL', 'admin@iimsambalpur.ac.in')

    # ── Google Sheets Sync ─────────────────────────────────────────────────────
    GOOGLE_SHEET_SYNC_URL = os.environ.get('GOOGLE_SHEET_SYNC_URL', '')
    GOOGLE_SHEET_SYNC_URL_PGP2 = os.environ.get('GOOGLE_SHEET_SYNC_URL_PGP2', '')

    # ── Google OAuth (Institution-only Sync) ──────────────────────────────────
    GOOGLE_OAUTH_CLIENT_ID = os.environ.get('GOOGLE_OAUTH_CLIENT_ID', '')
    GOOGLE_OAUTH_CLIENT_SECRET = os.environ.get('GOOGLE_OAUTH_CLIENT_SECRET', '')
    GOOGLE_OAUTH_ALLOWED_DOMAIN = os.environ.get('GOOGLE_OAUTH_ALLOWED_DOMAIN', 'iimsambalpur.ac.in')
    GOOGLE_OAUTH_REDIRECT_URI = os.environ.get('GOOGLE_OAUTH_REDIRECT_URI', '')

    # ── Database ───────────────────────────────────────────────────────────────
    _db_url = os.environ.get('DATABASE_URL', 'sqlite:///timetable.db')

    # Render / Heroku supply "postgres://" — SQLAlchemy requires "postgresql+psycopg://"
    # (psycopg v3 uses the +psycopg dialect prefix)
    if _db_url.startswith('postgres://'):
        _db_url = _db_url.replace('postgres://', 'postgresql+psycopg://', 1)
    elif _db_url.startswith('postgresql://'):
        _db_url = _db_url.replace('postgresql://', 'postgresql+psycopg://', 1)

    SQLALCHEMY_DATABASE_URI = _db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SEND_FILE_MAX_AGE_DEFAULT = 0  # Disable static file HTTP caching so updates load immediately

    # ── Engine options ─────────────────────────────────────────────────────────
    # SSL and pool settings only apply to PostgreSQL (Supabase).
    # SQLAlchemy ignores connect_args that don't apply to SQLite.
    _is_postgres = _db_url.startswith('postgresql')

    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        **({'pool_size': 5, 'max_overflow': 10, 'pool_recycle': 300,
            'connect_args': {'sslmode': 'require'}} if _is_postgres else {})
        # psycopg v3 accepts sslmode via connect_args the same as psycopg2
    }

    # ── Handy flag for runtime checks ─────────────────────────────────────────
    IS_LOCAL = not _is_postgres   # True locally (SQLite), False on Render (Postgres)
