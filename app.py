"""
app.py
~~~~~~
Application factory.  Everything else lives in the modules below:

    config.py       – Flask configuration
    extensions.py   – Extension instances (db, bcrypt, login_manager, migrate)
    models.py       – SQLAlchemy models
    helpers.py      – Utility functions & DB seeders
    routes.py       – main_bp  (auth, pages, read-only API)
    admin_routes.py – admin_bp (write / admin-only API)
"""

import os
from flask import Flask

from config import Config
from extensions import db, bcrypt, login_manager, migrate
from routes import main_bp
from admin_routes import admin_bp


def _upgrade_sqlite_reminders(connection, columns):
    column_names = {column['name'] for column in columns}
    table_sql = connection.exec_driver_sql(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='reminder'"
    ).scalar() or ''
    needs_upgrade = (
        'reminder_date' not in column_names
        or 'reminder_time' not in column_names
        or 'cohort' not in column_names
        or any(column['name'] in {'course_id', 'class_session_id'} and column['nullable'] is False for column in columns)
        or 'reminder_time is not null' in table_sql.lower()
    )
    if not needs_upgrade:
        return

    date_expr = "COALESCE(r.reminder_date, cs.date, date(r.created_at), date('now'))" if 'reminder_date' in column_names else "COALESCE(cs.date, date(r.created_at), date('now'))"
    time_expr = 'r.reminder_time' if 'reminder_time' in column_names else 'NULL'
    course_expr = 'r.course_id' if 'course_id' in column_names else 'NULL'
    class_expr = 'r.class_session_id' if 'class_session_id' in column_names else 'NULL'
    remarks_expr = "COALESCE(r.remarks, '')" if 'remarks' in column_names else "''"
    public_expr = 'COALESCE(r.is_public, 0)' if 'is_public' in column_names else '0'
    cohort_expr = (
        "COALESCE(NULLIF(r.cohort, ''), cs.cohort, c.cohort, u.pgp_cohort, 'PGP1')"
        if 'cohort' in column_names
        else "COALESCE(cs.cohort, c.cohort, u.pgp_cohort, 'PGP1')"
    )
    created_expr = 'COALESCE(r.created_at, CURRENT_TIMESTAMP)' if 'created_at' in column_names else 'CURRENT_TIMESTAMP'

    connection.exec_driver_sql('DROP TABLE IF EXISTS reminder__upgrade')
    connection.exec_driver_sql('''
        CREATE TABLE reminder__upgrade (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
            course_id INTEGER REFERENCES course(id) ON DELETE CASCADE,
            class_session_id INTEGER REFERENCES class_session(id) ON DELETE CASCADE,
            reminder_date DATE NOT NULL,
            reminder_time TIME,
            reminder_type VARCHAR(20) NOT NULL,
            remarks TEXT NOT NULL DEFAULT '',
            is_public BOOLEAN NOT NULL DEFAULT 0,
            cohort VARCHAR(4) NOT NULL DEFAULT 'PGP1',
            created_at DATETIME NOT NULL,
            CONSTRAINT reminder_class_or_standalone_check CHECK (
                (class_session_id IS NOT NULL AND course_id IS NOT NULL)
                OR (class_session_id IS NULL AND course_id IS NULL)
            )
        )
    ''')
    connection.exec_driver_sql(f'''
        INSERT INTO reminder__upgrade (
            id, user_id, course_id, class_session_id, reminder_date,
            reminder_time, reminder_type, remarks, is_public, cohort, created_at
        )
        SELECT r.id, r.user_id, {course_expr}, {class_expr}, {date_expr},
               {time_expr}, r.reminder_type, {remarks_expr}, {public_expr}, {cohort_expr}, {created_expr}
        FROM reminder AS r
        LEFT JOIN class_session AS cs ON cs.id = {class_expr}
        LEFT JOIN course AS c ON c.id = {course_expr}
        LEFT JOIN user AS u ON u.id = r.user_id
    ''')
    connection.exec_driver_sql('DROP TABLE reminder')
    connection.exec_driver_sql('ALTER TABLE reminder__upgrade RENAME TO reminder')
    connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_reminder_user_id ON reminder(user_id)')
    connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_reminder_class_session_id ON reminder(class_session_id)')
    connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_reminder_public ON reminder(is_public)')
    connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_reminder_cohort ON reminder(cohort)')


def _upgrade_postgres_reminders(connection, columns):
    column_names = {column['name'] for column in columns}
    constraint_sql = connection.exec_driver_sql('''
        SELECT pg_get_constraintdef(oid)
        FROM pg_constraint
        WHERE conrelid = 'reminder'::regclass
          AND conname = 'reminder_class_or_standalone_check'
    ''').scalar() or ''
    needs_upgrade = (
        'reminder_date' not in column_names
        or 'reminder_time' not in column_names
        or 'cohort' not in column_names
        or any(column['name'] in {'course_id', 'class_session_id'} and column['nullable'] is False for column in columns)
        or not constraint_sql
        or 'reminder_time is not null' in constraint_sql.lower()
    )
    if not needs_upgrade:
        return

    if 'reminder_date' not in column_names:
        connection.exec_driver_sql('ALTER TABLE reminder ADD COLUMN reminder_date DATE')
    if 'reminder_time' not in column_names:
        connection.exec_driver_sql('ALTER TABLE reminder ADD COLUMN reminder_time TIME')
    if 'cohort' not in column_names:
        connection.exec_driver_sql("ALTER TABLE reminder ADD COLUMN cohort VARCHAR(4) NOT NULL DEFAULT 'PGP1'")
        connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_reminder_cohort ON reminder(cohort)')
        connection.exec_driver_sql('''
            UPDATE reminder AS r
            SET cohort = COALESCE(
                (SELECT cs.cohort FROM class_session AS cs WHERE cs.id = r.class_session_id),
                (SELECT c.cohort FROM course AS c WHERE c.id = r.course_id),
                (SELECT u.pgp_cohort FROM "user" AS u WHERE u.id = r.user_id),
                'PGP1'
            )
        ''')
    connection.exec_driver_sql('''
        UPDATE reminder AS r
        SET reminder_date = COALESCE(r.reminder_date, cs.date, r.created_at::date, CURRENT_DATE)
        FROM class_session AS cs
        WHERE r.class_session_id = cs.id AND r.reminder_date IS NULL
    ''')
    connection.exec_driver_sql('''
        UPDATE reminder SET reminder_date = COALESCE(reminder_date, created_at::date, CURRENT_DATE)
        WHERE reminder_date IS NULL
    ''')
    connection.exec_driver_sql('ALTER TABLE reminder ALTER COLUMN reminder_date SET NOT NULL')
    connection.exec_driver_sql('ALTER TABLE reminder ALTER COLUMN course_id DROP NOT NULL')
    connection.exec_driver_sql('ALTER TABLE reminder ALTER COLUMN class_session_id DROP NOT NULL')
    connection.exec_driver_sql('ALTER TABLE reminder DROP CONSTRAINT IF EXISTS reminder_class_or_standalone_check')
    connection.exec_driver_sql('''
        ALTER TABLE reminder ADD CONSTRAINT reminder_class_or_standalone_check CHECK (
            (class_session_id IS NOT NULL AND course_id IS NOT NULL)
            OR (class_session_id IS NULL AND course_id IS NULL)
        )
    ''')


def _upgrade_time_slots(connection, dialect_name, columns):
    column_names = {column['name'] for column in columns}
    if 'cohort' in column_names:
        return

    if dialect_name == 'sqlite':
        created_at_expr = 'created_at' if 'created_at' in column_names else 'NULL'
        connection.exec_driver_sql('DROP TABLE IF EXISTS time_slot__upgrade')
        connection.exec_driver_sql('''
            CREATE TABLE time_slot__upgrade (
                id INTEGER PRIMARY KEY,
                slot_number INTEGER NOT NULL,
                cohort VARCHAR(4) NOT NULL DEFAULT 'PGP1',
                label VARCHAR(50) NOT NULL,
                start_time VARCHAR(5) NOT NULL,
                end_time VARCHAR(5) NOT NULL,
                created_at DATETIME,
                CONSTRAINT uq_time_slot_number_cohort UNIQUE (slot_number, cohort)
            )
        ''')
        connection.exec_driver_sql(f'''
            INSERT INTO time_slot__upgrade (id, slot_number, cohort, label, start_time, end_time, created_at)
            SELECT id, slot_number, 'PGP1', label, start_time, end_time, {created_at_expr} FROM time_slot
        ''')
        connection.exec_driver_sql('DROP TABLE time_slot')
        connection.exec_driver_sql('ALTER TABLE time_slot__upgrade RENAME TO time_slot')
        connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_time_slot_cohort ON time_slot(cohort)')
    elif dialect_name == 'postgresql':
        connection.exec_driver_sql("ALTER TABLE time_slot ADD COLUMN IF NOT EXISTS cohort VARCHAR(4) NOT NULL DEFAULT 'PGP1'")
        connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_time_slot_cohort ON time_slot(cohort)')
        connection.exec_driver_sql('ALTER TABLE time_slot DROP CONSTRAINT IF EXISTS time_slot_slot_number_key')
        connection.exec_driver_sql('DROP INDEX IF EXISTS ix_time_slot_slot_number')
        connection.exec_driver_sql('''
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint WHERE conname = 'uq_time_slot_number_cohort'
                ) THEN
                    ALTER TABLE time_slot ADD CONSTRAINT uq_time_slot_number_cohort UNIQUE (slot_number, cohort);
                END IF;
            END $$;
        ''')


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # ── Initialise extensions ─────────────────────────────────────────────────
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    # Add the optional per-session interval fields to existing databases.
    # This is deliberately additive: slot and TimeSlot remain unchanged.
    with app.app_context():
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        from models import UserSelectedCourse, GoogleOAuthCredential
        if {'user', 'course'}.issubset(set(inspector.get_table_names())):
            UserSelectedCourse.__table__.create(bind=db.engine, checkfirst=True)
        if 'user' in inspector.get_table_names():
            GoogleOAuthCredential.__table__.create(bind=db.engine, checkfirst=True)
            if 'google_oauth_credential' in inspector.get_table_names():
                oauth_cols = inspector.get_columns('google_oauth_credential')
                oauth_col_names = {c['name'] for c in oauth_cols}
                with db.engine.begin() as connection:
                    if 'allowed_domain' not in oauth_col_names:
                        connection.exec_driver_sql('ALTER TABLE google_oauth_credential ADD COLUMN allowed_domain VARCHAR(120)')
                    if 'pgp1_sheet_source' not in oauth_col_names:
                        connection.exec_driver_sql('ALTER TABLE google_oauth_credential ADD COLUMN pgp1_sheet_source VARCHAR(500)')
                    if 'pgp2_sheet_source' not in oauth_col_names:
                        connection.exec_driver_sql('ALTER TABLE google_oauth_credential ADD COLUMN pgp2_sheet_source VARCHAR(500)')
                    if 'last_sync_at' not in oauth_col_names:
                        ts_type = 'TIMESTAMPTZ' if db.engine.dialect.name == 'postgresql' else 'DATETIME'
                        connection.exec_driver_sql(f'ALTER TABLE google_oauth_credential ADD COLUMN last_sync_at {ts_type}')
                    if 'pgp1_last_sync_status' not in oauth_col_names:
                        connection.exec_driver_sql('ALTER TABLE google_oauth_credential ADD COLUMN pgp1_last_sync_status VARCHAR(20)')
                    if 'pgp1_last_sync_message' not in oauth_col_names:
                        connection.exec_driver_sql('ALTER TABLE google_oauth_credential ADD COLUMN pgp1_last_sync_message TEXT')
                    if 'pgp2_last_sync_status' not in oauth_col_names:
                        connection.exec_driver_sql('ALTER TABLE google_oauth_credential ADD COLUMN pgp2_last_sync_status VARCHAR(20)')
                    if 'pgp2_last_sync_message' not in oauth_col_names:
                        connection.exec_driver_sql('ALTER TABLE google_oauth_credential ADD COLUMN pgp2_last_sync_message TEXT')
                    if db.engine.dialect.name == 'postgresql':
                        for col in oauth_cols:
                            if col['name'] in ('email', 'refresh_token') and col.get('nullable') is False:
                                connection.exec_driver_sql(
                                    f"ALTER TABLE google_oauth_credential ALTER COLUMN {col['name']} DROP NOT NULL"
                                )
        if 'user' in inspector.get_table_names():
            user_columns = {column['name'] for column in inspector.get_columns('user')}
            with db.engine.begin() as connection:
                if 'pgp_cohort' not in user_columns:
                    connection.exec_driver_sql("ALTER TABLE \"user\" ADD COLUMN pgp_cohort VARCHAR(4) NOT NULL DEFAULT 'PGP1'")
                if 'cohort_setup_complete' not in user_columns:
                    connection.exec_driver_sql('ALTER TABLE "user" ADD COLUMN cohort_setup_complete BOOLEAN NOT NULL DEFAULT FALSE')
        if 'course' in inspector.get_table_names():
            course_columns = {column['name'] for column in inspector.get_columns('course')}
            if 'cohort' not in course_columns:
                with db.engine.begin() as connection:
                    connection.exec_driver_sql("ALTER TABLE course ADD COLUMN cohort VARCHAR(4) NOT NULL DEFAULT 'PGP1'")
                    connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_course_cohort ON course (cohort)')
                    connection.exec_driver_sql(
                        "UPDATE course SET cohort = 'PGP2' "
                        "WHERE code LIKE 'MBA-BA6%' "
                        "OR (code NOT LIKE 'MBA-BA1%' AND code NOT LIKE 'MBA-BA2%' "
                        "AND id IN (SELECT DISTINCT course_id FROM class_session WHERE cohort = 'PGP2' AND course_id IS NOT NULL))"
                    )
        if 'class_session' in inspector.get_table_names():
            session_columns = {column['name'] for column in inspector.get_columns('class_session')}
            if 'cohort' not in session_columns:
                with db.engine.begin() as connection:
                    connection.exec_driver_sql("ALTER TABLE class_session ADD COLUMN cohort VARCHAR(4) NOT NULL DEFAULT 'PGP1'")
        if 'time_slot' in inspector.get_table_names():
            slot_columns = inspector.get_columns('time_slot')
            with db.engine.begin() as connection:
                _upgrade_time_slots(connection, db.engine.dialect.name, slot_columns)
            from helpers import seed_default_slots
            seed_default_slots()
        if 'class_session' in inspector.get_table_names():
            from models import Reminder
            Reminder.__table__.create(bind=db.engine, checkfirst=True)
            if 'reminder' in inspector.get_table_names():
                reminder_columns = inspector.get_columns('reminder')
                with db.engine.begin() as connection:
                    if db.engine.dialect.name == 'sqlite':
                        _upgrade_sqlite_reminders(connection, reminder_columns)
                    elif db.engine.dialect.name == 'postgresql':
                        _upgrade_postgres_reminders(connection, reminder_columns)
            columns = {column['name'] for column in inspector.get_columns('class_session')}
            with db.engine.begin() as connection:
                for column in ('start_time', 'end_time'):
                    if column not in columns:
                        connection.exec_driver_sql(
                            f'ALTER TABLE class_session ADD COLUMN {column} VARCHAR(5)'
                        )

    # ── Register blueprints ───────────────────────────────────────────────────
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)

    # ── Start Daily Morning Auto-Sync Scheduler ──────────────────────────────
    from helpers import start_morning_scheduler
    start_morning_scheduler(app)

    return app


# ─── Entry point ──────────────────────────────────────────────────────────────

app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'

    with app.app_context():
        # Import models so SQLAlchemy knows about all tables
        import models  # noqa: F401

        db.create_all()

        from helpers import create_default_admin, import_excel
        create_default_admin()

        # Auto-import Excel on first run
        excel_path = os.path.join(os.path.dirname(__file__), 'MBA BA 2026-28 Term II Schedule .xlsx')
        if os.path.exists(excel_path):
            from models import ClassSession
            if ClassSession.query.count() == 0:
                print('[INFO] Importing timetable from Excel...')
                import_excel(excel_path)
                print('[OK] Timetable imported successfully!')

    app.run(debug=debug, host='0.0.0.0', port=port)
