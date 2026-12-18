"""
admin_routes.py
~~~~~~~~~~~~~~~
Admin Blueprint: all write/mutation API endpoints.
Every route here enforces current_user.is_admin.
"""

import io
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import Blueprint, request, jsonify, redirect, url_for, session, flash
from flask_login import login_required, current_user

from extensions import db
from models import Course, ClassSession, TimeSlot, User, Notification, GoogleOAuthCredential
from helpers import (
    GOOGLE_OAUTH_SCOPES,
    _provider_for_cohort,
    get_effective_allowed_domain,
    get_google_oauth_credential,
    get_or_create_google_oauth_credential,
    import_excel,
    normalize_domain,
    parse_session_time_range,
    resolve_sync_source,
)

admin_bp = Blueprint('admin', __name__)


def _require_admin():
    """Return a 403 response if current user is not an admin, else None."""
    if not current_user.is_admin:
        return jsonify({'error': 'Admin only'}), 403
    return None


# ─── Session CRUD ─────────────────────────────────────────────────────────────

@admin_bp.route('/api/sessions', methods=['POST'])
@login_required
def create_session():
    err = _require_admin()
    if err:
        return err
    data = request.get_json() or {}
    try:
        from datetime import date
        date_val = date.fromisoformat(data['date'])
    except (KeyError, ValueError):
        return jsonify({'error': 'Invalid date'}), 400

    cohort = str(data.get('cohort') or 'PGP1').strip().upper()
    if cohort not in ('PGP1', 'PGP2'):
        return jsonify({'error': 'Cohort must be PGP1 or PGP2'}), 400

    try:
        slot = int(data.get('slot', 1))
    except (TypeError, ValueError):
        return jsonify({'error': 'Invalid slot'}), 400

    if not TimeSlot.query.filter_by(slot_number=slot, cohort=cohort).first():
        return jsonify({'error': f'Invalid slot {slot} for {cohort}'}), 400

    existing = ClassSession.query.filter_by(date=date_val, slot=slot, cohort=cohort).first()
    if existing:
        return jsonify({'error': f'Session already exists for this date, slot, and {cohort}'}), 409

    subject_raw = data.get('subject_raw', '')
    parsed_start, parsed_end = parse_session_time_range(subject_raw)
    explicit_start = str(data.get('start_time') or '').strip() or None
    explicit_end = str(data.get('end_time') or '').strip() or None
    start_time = explicit_start if (explicit_start and explicit_end) else parsed_start
    end_time = explicit_end if (explicit_start and explicit_end) else parsed_end

    session_obj = ClassSession(
        date=date_val,
        day_name=date_val.strftime('%A'),
        slot=slot,
        cohort=cohort,
        subject_raw=subject_raw,
        start_time=start_time,
        end_time=end_time,
        course_id=data.get('course_id') or None,
        is_special=data.get('is_special', False),
        notes=data.get('notes', ''),
    )
    db.session.add(session_obj)
    db.session.commit()
    return jsonify(session_obj.to_dict()), 201


@admin_bp.route('/api/sessions/<int:session_id>', methods=['PUT'])
@login_required
def update_session(session_id):
    err = _require_admin()
    if err:
        return err
    session_obj = db.session.get(ClassSession, session_id)
    if not session_obj:
        return jsonify({'error': 'Not found'}), 404
    data = request.get_json() or {}

    new_date = session_obj.date
    if 'date' in data:
        from datetime import date
        try:
            new_date = date.fromisoformat(data['date'])
        except ValueError:
            return jsonify({'error': 'Invalid date'}), 400

    new_cohort = str(data.get('cohort') or session_obj.cohort or 'PGP1').strip().upper()
    if new_cohort not in ('PGP1', 'PGP2'):
        return jsonify({'error': 'Cohort must be PGP1 or PGP2'}), 400

    new_slot = session_obj.slot
    if 'slot' in data:
        try:
            new_slot = int(data['slot'])
        except (TypeError, ValueError):
            return jsonify({'error': 'Invalid slot'}), 400

    if 'slot' in data or 'cohort' in data:
        if not TimeSlot.query.filter_by(slot_number=new_slot, cohort=new_cohort).first():
            return jsonify({'error': f'Invalid slot {new_slot} for {new_cohort}'}), 400

    if (
        new_date != session_obj.date
        or new_slot != session_obj.slot
        or new_cohort != (session_obj.cohort or 'PGP1')
    ):
        existing = ClassSession.query.filter_by(
            date=new_date, slot=new_slot, cohort=new_cohort
        ).first()
        if existing and existing.id != session_id:
            return jsonify({'error': f'Session already exists for this date, slot, and {new_cohort}'}), 409

        session_obj.date = new_date
        session_obj.day_name = new_date.strftime('%A')
        session_obj.slot = new_slot
        session_obj.cohort = new_cohort

    if 'subject_raw' in data:
        session_obj.subject_raw = data['subject_raw']
        session_obj.start_time, session_obj.end_time = parse_session_time_range(data['subject_raw'])
    if 'start_time' in data or 'end_time' in data:
        explicit_start = str(data.get('start_time') or '').strip() or None
        explicit_end = str(data.get('end_time') or '').strip() or None
        if explicit_start and explicit_end:
            session_obj.start_time = explicit_start
            session_obj.end_time = explicit_end
        elif explicit_start is None and explicit_end is None:
            session_obj.start_time, session_obj.end_time = parse_session_time_range(session_obj.subject_raw)
    if 'course_id' in data:
        session_obj.course_id = data['course_id'] or None
    if 'is_special' in data:
        session_obj.is_special = data['is_special']
    if 'notes' in data:
        session_obj.notes = data['notes']
    session_obj.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(session_obj.to_dict())


@admin_bp.route('/api/sessions/<int:session_id>', methods=['DELETE'])
@login_required
def delete_session(session_id):
    err = _require_admin()
    if err:
        return err
    session_obj = db.session.get(ClassSession, session_id)
    if not session_obj:
        return jsonify({'error': 'Not found'}), 404
    db.session.delete(session_obj)
    db.session.commit()
    return jsonify({'success': True})


# ─── Course CRUD ──────────────────────────────────────────────────────────────

@admin_bp.route('/api/courses', methods=['POST'])
@login_required
def create_course():
    err = _require_admin()
    if err:
        return err
    data = request.get_json() or {}
    cohort = (data.get('cohort') or 'PGP1').strip().upper()
    if cohort not in ('PGP1', 'PGP2'):
        return jsonify({'error': 'Invalid cohort. Must be PGP1 or PGP2.'}), 400
    course = Course(
        code=data.get('code', ''),
        name=data.get('name', ''),
        credits=data.get('credits', 3.0),
        area=data.get('area', ''),
        faculty=data.get('faculty', ''),
        short_name=data.get('short_name', ''),
        color=data.get('color', '#6366f1'),
        course_link=data.get('course_link', '') or None,
        cohort=cohort,
    )
    db.session.add(course)
    db.session.commit()
    return jsonify(course.to_dict()), 201


@admin_bp.route('/api/courses/<int:course_id>', methods=['PUT'])
@login_required
def update_course(course_id):
    err = _require_admin()
    if err:
        return err
    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({'error': 'Not found'}), 404
    data = request.get_json() or {}
    if 'cohort' in data:
        cohort = (data.get('cohort') or '').strip().upper()
        if cohort not in ('PGP1', 'PGP2'):
            return jsonify({'error': 'Invalid cohort. Must be PGP1 or PGP2.'}), 400
        course.cohort = cohort
    for field in ['code', 'name', 'credits', 'area', 'faculty', 'short_name', 'color']:
        if field in data:
            setattr(course, field, data[field])
    if 'course_link' in data:
        course.course_link = data['course_link'] or None
    db.session.commit()
    return jsonify(course.to_dict())


@admin_bp.route('/api/courses/<int:course_id>', methods=['DELETE'])
@login_required
def delete_course(course_id):
    err = _require_admin()
    if err:
        return err
    course = db.session.get(Course, course_id)
    if not course:
        return jsonify({'error': 'Not found'}), 404
    db.session.delete(course)
    db.session.commit()
    return jsonify({'success': True})


# ─── Time Slot CRUD ───────────────────────────────────────────────────────────

@admin_bp.route('/api/slots', methods=['POST'])
@login_required
def create_slot():
    err = _require_admin()
    if err:
        return err
    data = request.get_json() or {}
    slot_number = data.get('slot_number')
    if not slot_number or not isinstance(slot_number, int):
        return jsonify({'error': 'slot_number is required and must be an integer'}), 400
    cohort = str(data.get('cohort') or 'PGP1').strip().upper()
    if cohort not in ('PGP1', 'PGP2'):
        return jsonify({'error': 'Cohort must be PGP1 or PGP2'}), 400
    if TimeSlot.query.filter_by(slot_number=slot_number, cohort=cohort).first():
        return jsonify({'error': f'Slot number {slot_number} already exists for {cohort}'}), 409
    slot = TimeSlot(
        slot_number=slot_number,
        cohort=cohort,
        label=data.get('label', f'Slot {slot_number}'),
        start_time=data.get('start_time', '00:00'),
        end_time=data.get('end_time', '00:00'),
    )
    db.session.add(slot)
    db.session.commit()
    return jsonify(slot.to_dict()), 201


@admin_bp.route('/api/slots/<int:slot_id>', methods=['PUT'])
@login_required
def update_slot(slot_id):
    err = _require_admin()
    if err:
        return err
    slot = db.session.get(TimeSlot, slot_id)
    if not slot:
        return jsonify({'error': 'Not found'}), 404
    data = request.get_json() or {}
    for field in ['label', 'start_time', 'end_time']:
        if field in data:
            setattr(slot, field, data[field])
    target_cohort = str(data.get('cohort') or slot.cohort or 'PGP1').strip().upper()
    if target_cohort not in ('PGP1', 'PGP2'):
        return jsonify({'error': 'Cohort must be PGP1 or PGP2'}), 400
    new_num = int(data['slot_number']) if 'slot_number' in data else slot.slot_number
    if 'slot_number' in data or 'cohort' in data:
        existing = TimeSlot.query.filter_by(slot_number=new_num, cohort=target_cohort).first()
        if existing and existing.id != slot_id:
            return jsonify({'error': f'Slot number {new_num} already taken for {target_cohort}'}), 409
        slot.slot_number = new_num
        slot.cohort = target_cohort
    db.session.commit()
    return jsonify(slot.to_dict())


@admin_bp.route('/api/slots/<int:slot_id>', methods=['DELETE'])
@login_required
def delete_slot(slot_id):
    err = _require_admin()
    if err:
        return err
    slot = db.session.get(TimeSlot, slot_id)
    if not slot:
        return jsonify({'error': 'Not found'}), 404
    sessions_using = ClassSession.query.filter_by(
        slot=slot.slot_number, cohort=slot.cohort or 'PGP1'
    ).count()
    if sessions_using > 0:
        return jsonify({'error': f'Cannot delete: {sessions_using} session(s) use this slot. Remove them first.'}), 409
    db.session.delete(slot)
    db.session.commit()
    return jsonify({'success': True})


# ─── Admin Utility API ────────────────────────────────────────────────────────

@admin_bp.route('/api/admin/excel-files', methods=['GET'])
@login_required
def admin_excel_files():
    err = _require_admin()
    if err:
        return err
    base_dir = os.path.dirname(os.path.abspath(__file__))
    files = [f for f in os.listdir(base_dir) if f.endswith('.xlsx')]
    return jsonify(files)


@admin_bp.route('/api/admin/import-excel', methods=['POST'])
@login_required
def admin_import_excel():
    err = _require_admin()
    if err:
        return err
    req_data = request.get_json(silent=True) or {}
    filename = req_data.get('filename')
    if not filename:
        filename = 'MBA BA 2026-28 Term I Schedule .xlsx'
    cohort = (req_data.get('cohort') or 'PGP1').strip().upper()
    if cohort not in ('PGP1', 'PGP2'):
        return jsonify({'error': 'Invalid cohort. Must be PGP1 or PGP2.'}), 400
    filename = os.path.basename(filename)  # Prevent directory traversal
    excel_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    if not os.path.exists(excel_path):
        return jsonify({'error': 'Excel file not found'}), 404
    try:
        import_excel(excel_path, cohort=cohort)
        return jsonify({'success': True, 'message': f'"{filename}" imported for {cohort} successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/api/admin/upload-excel', methods=['POST'])
@login_required
def admin_upload_excel():
    """Accept a multipart .xlsx upload, parse it in memory — never saved to disk."""
    err = _require_admin()
    if err:
        return err

    if 'file' not in request.files:
        return jsonify({'error': 'No file part in request'}), 400

    uploaded = request.files['file']
    if uploaded.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not uploaded.filename.lower().endswith('.xlsx'):
        return jsonify({'error': 'Only .xlsx files are supported'}), 400

    cohort = (request.form.get('cohort') or 'PGP1').strip().upper()
    if cohort not in ('PGP1', 'PGP2'):
        return jsonify({'error': 'Invalid cohort. Must be PGP1 or PGP2.'}), 400

    try:
        # Read the upload into memory — no temp file written to disk
        stream = io.BytesIO(uploaded.read())
        import_excel(stream, cohort=cohort)
        return jsonify({'success': True, 'message': f'"{uploaded.filename}" imported for {cohort} successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/api/admin/sync-google-sheet', methods=['POST'])
@login_required
def admin_sync_google_sheet():
    """Fetch timetable from Google Drive (OAuth) or Apps Script Web App proxy."""
    from helpers import sync_from_google_sheet

    err = _require_admin()
    if err:
        return err

    req_data = request.get_json(silent=True) or {}
    sync_url = req_data.get('url', '').strip()
    cohort = req_data.get('cohort')
    if cohort is not None and cohort not in ('PGP1', 'PGP2'):
        return jsonify({'error': 'Invalid cohort'}), 400

    if cohort is None and not sync_url:
        results = []
        if resolve_sync_source(cohort='PGP1'):
            results.append(sync_from_google_sheet(cohort='PGP1'))
        if resolve_sync_source(cohort='PGP2'):
            results.append(sync_from_google_sheet(cohort='PGP2'))
        if results and all(success for success, _ in results):
            return jsonify({'success': True, 'message': 'Timetables synced for configured cohorts.'})
        failures = [msg for success, msg in results if not success]
        return jsonify({'error': '; '.join(failures) if failures else 'No cohort sync sources are configured.'}), 400

    success, msg = sync_from_google_sheet(sync_url, cohort=cohort or 'PGP1')
    if success:
        return jsonify({'success': True, 'message': msg})
    return jsonify({'error': msg}), 400


@admin_bp.route('/api/admin/sync-status', methods=['GET'])
@login_required
def admin_sync_status():
    """Return whether server has default/DB sync sources configured."""
    from config import Config
    err = _require_admin()
    if err:
        return err
    pgp1_src = resolve_sync_source(cohort='PGP1')
    pgp2_src = resolve_sync_source(cohort='PGP2')
    return jsonify({
        'configured': bool(pgp1_src or pgp2_src),
        'url': pgp1_src,
        'pgp1_configured': bool(pgp1_src),
        'pgp2_configured': bool(pgp2_src),
        'env_pgp1_configured': bool(Config.GOOGLE_SHEET_SYNC_URL),
        'env_pgp2_configured': bool(Config.GOOGLE_SHEET_SYNC_URL_PGP2),
    })


def _get_google_redirect_uri():
    """Build the OAuth callback URL, honoring proxy headers on Render."""
    from config import Config
    if Config.GOOGLE_OAUTH_REDIRECT_URI:
        return Config.GOOGLE_OAUTH_REDIRECT_URI.strip()
    proto = (request.headers.get('X-Forwarded-Proto') or request.scheme or 'http').split(',')[0].strip()
    host = (request.headers.get('X-Forwarded-Host') or request.host).split(',')[0].strip()
    return f'{proto}://{host}/api/admin/google-oauth/callback'


def _admin_import_redirect(**params):
    """Redirect back to the Admin Import & Sync page with optional query flags."""
    query = urlencode({'view': 'import', **{k: v for k, v in params.items() if v}})
    return redirect(f"{url_for('main.admin')}?{query}")


@admin_bp.route('/api/admin/google-oauth/status', methods=['GET'])
@login_required
def admin_google_oauth_status():
    """Return Google OAuth connection & sync configuration status."""
    from config import Config
    err = _require_admin()
    if err:
        return err

    try:
        cred = get_google_oauth_credential(cohort='PGP1', fallback=False)
        cred_pgp2 = get_google_oauth_credential(cohort='PGP2', fallback=False)
        status_data = cred.to_status_dict() if cred else {
            'connected': False,
            'email': '',
            'hosted_domain': '',
            'allowed_domain': '',
            'pgp1_sheet_source': '',
            'pgp2_sheet_source': '',
            'last_sync_at': None,
            'pgp1_last_sync_status': '',
            'pgp1_last_sync_message': '',
            'pgp2_last_sync_status': '',
            'pgp2_last_sync_message': '',
            'scopes': '',
            'updated_at': None,
        }
        allowed_domain = get_effective_allowed_domain(cred)
    except Exception as exc:
        return jsonify({'error': f'Database schema error for Google OAuth: {exc}'}), 500

    pgp1_connected = bool(cred and cred.is_connected)
    pgp2_connected = bool(cred_pgp2 and cred_pgp2.is_connected)
    status_data.update({
        'connected': pgp1_connected or pgp2_connected,
        'pgp1_connected': pgp1_connected,
        'pgp1_email': cred.email if pgp1_connected else '',
        'pgp1_hosted_domain': cred.hosted_domain if pgp1_connected else '',
        'pgp2_connected': pgp2_connected,
        'pgp2_email': cred_pgp2.email if pgp2_connected else '',
        'pgp2_hosted_domain': cred_pgp2.hosted_domain if pgp2_connected else '',
        'pgp2_using_fallback': bool((not pgp2_connected) and pgp1_connected),
        'client_configured': bool(Config.GOOGLE_OAUTH_CLIENT_ID and Config.GOOGLE_OAUTH_CLIENT_SECRET),
        'allowed_domain': allowed_domain,
        'default_allowed_domain': normalize_domain(Config.GOOGLE_OAUTH_ALLOWED_DOMAIN),
        'env_pgp1_configured': bool(Config.GOOGLE_SHEET_SYNC_URL),
        'env_pgp2_configured': bool(Config.GOOGLE_SHEET_SYNC_URL_PGP2),
        'redirect_uri': _get_google_redirect_uri(),
    })
    return jsonify(status_data)


@admin_bp.route('/api/admin/google-oauth/config', methods=['POST'])
@login_required
def admin_google_oauth_config():
    """Save allowed institution domain and PGP1/PGP2 Google Sheet sources."""
    err = _require_admin()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    cred = get_or_create_google_oauth_credential(provider='google')
    cred_pgp2 = get_google_oauth_credential(cohort='PGP2', fallback=False)

    if 'allowed_domain' in data:
        new_domain = normalize_domain(data.get('allowed_domain'))
        if new_domain:
            for active_cred in (cred, cred_pgp2):
                if active_cred and active_cred.is_connected:
                    email_lower = (active_cred.email or '').lower()
                    hd_lower = (active_cred.hosted_domain or '').lower()
                    if not email_lower.endswith(f'@{new_domain}') or (hd_lower and hd_lower != new_domain):
                        db.session.rollback()
                        return jsonify({
                            'error': f'Connected account ({active_cred.email}) does not match @{new_domain}. Disconnect it before changing the domain.'
                        }), 400
        cred.allowed_domain = new_domain

    if 'pgp1_sheet_source' in data:
        cred.pgp1_sheet_source = (data.get('pgp1_sheet_source') or '').strip() or None
    if 'pgp2_sheet_source' in data:
        cred.pgp2_sheet_source = (data.get('pgp2_sheet_source') or '').strip() or None

    cred.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Google sync settings saved.'})


@admin_bp.route('/api/admin/google-oauth/authorize', methods=['GET'])
@login_required
def admin_google_oauth_authorize():
    """Initiate Google OAuth 2.0 authorization code flow for PGP1 or PGP2."""
    from config import Config
    if not current_user.is_admin:
        flash('Admin access required', 'error')
        return redirect(url_for('main.index'))

    if not Config.GOOGLE_OAUTH_CLIENT_ID or not Config.GOOGLE_OAUTH_CLIENT_SECRET:
        return _admin_import_redirect(
            oauth_error='GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET must be set on the server first.'
        )

    target_cohort = (request.args.get('cohort') or 'PGP1').strip().upper()
    if target_cohort not in ('PGP1', 'PGP2'):
        target_cohort = 'PGP1'

    cred = get_google_oauth_credential(cohort='PGP1', fallback=False)
    allowed_domain = get_effective_allowed_domain(cred)

    state = secrets.token_urlsafe(32)
    session['google_oauth_state'] = state
    session['google_oauth_cohort'] = target_cohort

    params = {
        'client_id': Config.GOOGLE_OAUTH_CLIENT_ID,
        'redirect_uri': _get_google_redirect_uri(),
        'response_type': 'code',
        'scope': ' '.join(GOOGLE_OAUTH_SCOPES),
        'access_type': 'offline',
        'prompt': 'consent',
        'include_granted_scopes': 'true',
        'state': state,
    }
    if allowed_domain:
        params['hd'] = allowed_domain

    return redirect(f'https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}')


@admin_bp.route('/api/admin/google-oauth/callback', methods=['GET'])
@login_required
def admin_google_oauth_callback():
    """Handle Google OAuth callback, verify institution domain, and persist tokens."""
    from config import Config
    if not current_user.is_admin:
        flash('Admin access required', 'error')
        return redirect(url_for('main.index'))

    target_cohort = (session.pop('google_oauth_cohort', 'PGP1') or 'PGP1').strip().upper()
    if target_cohort not in ('PGP1', 'PGP2'):
        target_cohort = 'PGP1'

    oauth_error = request.args.get('error')
    if oauth_error:
        return _admin_import_redirect(oauth_error=f'Google sign-in canceled or failed: {oauth_error}')

    expected_state = session.pop('google_oauth_state', None)
    received_state = request.args.get('state')
    if not expected_state or not received_state or not secrets.compare_digest(expected_state, received_state):
        return _admin_import_redirect(oauth_error='Invalid OAuth state. Please try connecting again.')

    code = request.args.get('code', '').strip()
    if not code:
        return _admin_import_redirect(oauth_error='Missing authorization code from Google.')

    if not Config.GOOGLE_OAUTH_CLIENT_ID or not Config.GOOGLE_OAUTH_CLIENT_SECRET:
        return _admin_import_redirect(oauth_error='Server Google OAuth client credentials are missing.')

    try:
        token_payload = urlencode({
            'code': code,
            'client_id': Config.GOOGLE_OAUTH_CLIENT_ID,
            'client_secret': Config.GOOGLE_OAUTH_CLIENT_SECRET,
            'redirect_uri': _get_google_redirect_uri(),
            'grant_type': 'authorization_code',
        }).encode('utf-8')
        token_req = Request(
            'https://oauth2.googleapis.com/token',
            data=token_payload,
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            method='POST',
        )
        with urlopen(token_req, timeout=20) as resp:
            token_data = json.loads(resp.read().decode('utf-8'))
    except HTTPError as err:
        body = err.read().decode('utf-8', errors='ignore')
        return _admin_import_redirect(oauth_error=f'Token exchange failed ({err.code}): {body[:160]}')
    except Exception as err:
        return _admin_import_redirect(oauth_error=f'Token exchange error: {err}')

    access_token = token_data.get('access_token')
    refresh_token = token_data.get('refresh_token')
    if not access_token:
        return _admin_import_redirect(oauth_error='Google did not return an access token.')

    try:
        info_req = Request(
            'https://www.googleapis.com/oauth2/v2/userinfo',
            headers={'Authorization': f'Bearer {access_token}'},
        )
        with urlopen(info_req, timeout=20) as resp:
            user_info = json.loads(resp.read().decode('utf-8'))
    except Exception as err:
        return _admin_import_redirect(oauth_error=f'Failed to verify Google account profile: {err}')

    email = (user_info.get('email') or '').strip()
    verified_email = bool(user_info.get('verified_email', True))
    hosted_domain = normalize_domain(user_info.get('hd'))
    if not email or not verified_email:
        return _admin_import_redirect(oauth_error='A verified Google email address is required.')

    allowed_domain = get_effective_allowed_domain()
    if allowed_domain:
        email_domain = email.lower().rsplit('@', 1)[-1] if '@' in email else ''
        if email_domain != allowed_domain or (hosted_domain and hosted_domain != allowed_domain):
            return _admin_import_redirect(
                oauth_error=f'Access restricted: "{email}" is not in institution domain @{allowed_domain}.'
            )

    provider = _provider_for_cohort(target_cohort)
    cred = get_or_create_google_oauth_credential(provider=provider)
    if not refresh_token and not cred.refresh_token:
        db.session.rollback()
        return _admin_import_redirect(
            oauth_error='Google did not return a refresh token. Revoke app access in your Google Account and reconnect.'
        )

    now_utc = datetime.now(timezone.utc)
    expires_in = int(token_data.get('expires_in', 3600))
    cred.email = email
    cred.hosted_domain = hosted_domain or (email.lower().rsplit('@', 1)[-1] if '@' in email else '')
    cred.access_token = access_token
    if refresh_token:
        cred.refresh_token = refresh_token
    cred.token_expiry = now_utc + timedelta(seconds=expires_in)
    cred.scopes = token_data.get('scope') or ' '.join(GOOGLE_OAUTH_SCOPES)
    cred.connected_by_id = current_user.id
    cred.updated_at = now_utc
    db.session.commit()

    return _admin_import_redirect(oauth='connected', oauth_cohort=target_cohort)


@admin_bp.route('/api/admin/google-oauth/disconnect', methods=['POST'])
@login_required
def admin_google_oauth_disconnect():
    """Disconnect Google OAuth tokens for PGP1 or PGP2 while keeping saved sheet sources."""
    err = _require_admin()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    target_cohort = (data.get('cohort') or 'PGP1').strip().upper()
    if target_cohort not in ('PGP1', 'PGP2'):
        return jsonify({'error': 'Invalid cohort. Must be PGP1 or PGP2.'}), 400

    cred = get_google_oauth_credential(cohort=target_cohort, fallback=False)
    if cred:
        token_to_revoke = cred.refresh_token or cred.access_token
        if token_to_revoke:
            try:
                revoke_req = Request(
                    f'https://oauth2.googleapis.com/revoke?{urlencode({"token": token_to_revoke})}',
                    data=b'',
                    headers={'Content-Type': 'application/x-www-form-urlencoded'},
                    method='POST',
                )
                urlopen(revoke_req, timeout=10).close()
            except Exception:
                pass
        cred.email = None
        cred.hosted_domain = None
        cred.access_token = None
        cred.refresh_token = None
        cred.token_expiry = None
        cred.scopes = None
        cred.connected_by_id = None
        cred.updated_at = datetime.now(timezone.utc)
        db.session.commit()

    return jsonify({'success': True, 'message': f'{target_cohort} Google account disconnected.'})


@admin_bp.route('/api/admin/notification-subscribers-count', methods=['GET'])
@login_required
def admin_notification_subscribers_count():
    """Return the total number of users with active push notification subscriptions."""
    err = _require_admin()
    if err:
        return err
    count = Notification.query.filter(
        Notification.push_subscription.isnot(None),
        Notification.push_subscription != 'null',
        Notification.push_subscription != ''
    ).count()
    return jsonify({'count': count})


@admin_bp.route('/api/admin/broadcast-notification', methods=['POST'])
@login_required
def admin_broadcast_notification():
    """Send a custom push notification to all subscribed users."""
    from helpers import broadcast_push_notification
    err = _require_admin()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    body = (data.get('body') or '').strip()
    url = (data.get('url') or '/').strip()

    if not title or not body:
        return jsonify({'error': 'Title and Message are required.'}), 400

    result = broadcast_push_notification(title, body, url)
    if result.get('error'):
        return jsonify(result), 500
    return jsonify(result)


@admin_bp.route('/api/admin/users')
@login_required
def admin_users():
    err = _require_admin()
    if err:
        return err
    users = User.query.order_by(User.created_at).all()
    return jsonify([u.to_dict() for u in users])


@admin_bp.route('/api/admin/users', methods=['POST'])
@login_required
def create_user():
    """Create a new user. Only super-admin can create admins."""
    err = _require_admin()
    if err:
        return err
    data = request.get_json() or {}
    username = (data.get('username') or '').strip()
    email = (data.get('email') or '').strip()
    password = data.get('password', '')
    make_admin = bool(data.get('is_admin', False))

    if not username or not email or not password:
        return jsonify({'error': 'Username, email and password are required'}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'Username already taken'}), 409
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 409

    user = User(username=username, email=email, is_admin=make_admin)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify(user.to_dict()), 201


@admin_bp.route('/api/admin/users/<int:user_id>', methods=['PUT'])
@login_required
def update_user(user_id):
    """Edit username, email, is_admin. Role removal is super-admin only."""
    err = _require_admin()
    if err:
        return err
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    data = request.get_json() or {}

    # Role changes: any admin can grant admin role, but only super-admin can remove it
    if 'is_admin' in data:
        target_admin = bool(data['is_admin'])
        if user.is_admin and not target_admin:
            # Demoting an existing admin -> requires super-admin
            if not current_user.is_super_admin:
                return jsonify({'error': 'Only the super-admin can remove admin rights'}), 403
            if user.is_super_admin:
                return jsonify({'error': 'The super-admin account cannot be demoted'}), 403
        user.is_admin = target_admin

    if 'username' in data:
        new_name = data['username'].strip()
        if not new_name:
            return jsonify({'error': 'Username cannot be empty'}), 400
        clash = User.query.filter_by(username=new_name).first()
        if clash and clash.id != user_id:
            return jsonify({'error': 'Username already taken'}), 409
        # Protect the super-admin username from being changed
        if user.is_super_admin and new_name != 'admin':
            return jsonify({'error': "The 'admin' username cannot be changed"}), 403
        user.username = new_name

    if 'email' in data:
        new_email = data['email'].strip()
        if not new_email:
            return jsonify({'error': 'Email cannot be empty'}), 400
        clash = User.query.filter_by(email=new_email).first()
        if clash and clash.id != user_id:
            return jsonify({'error': 'Email already registered'}), 409
        user.email = new_email

    db.session.commit()
    return jsonify(user.to_dict())


@admin_bp.route('/api/admin/users/<int:user_id>/password', methods=['PUT'])
@login_required
def admin_change_password(user_id):
    """Admin changes any user's password. No current-password check needed."""
    err = _require_admin()
    if err:
        return err
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    data = request.get_json() or {}
    new_pw = data.get('password', '')
    if not new_pw or len(new_pw) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    user.set_password(new_pw)
    db.session.commit()
    return jsonify({'success': True})


@admin_bp.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
@login_required
def delete_user(user_id):
    """Delete a user. Only super-admin can delete users. Cannot delete yourself or the super-admin."""
    err = _require_admin()
    if err:
        return err
    if not current_user.is_super_admin:
        return jsonify({'error': 'Only the super-admin can delete users'}), 403
    if user_id == current_user.id:
        return jsonify({'error': 'You cannot delete your own account'}), 403
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    if user.is_super_admin:
        return jsonify({'error': 'The super-admin account cannot be deleted'}), 403
    # Clean up their notifications first
    from models import Notification
    Notification.query.filter_by(user_id=user_id).delete()
    db.session.delete(user)
    db.session.commit()
    return jsonify({'success': True})
