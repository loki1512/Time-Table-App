"""
helpers.py
~~~~~~~~~~
Pure utility functions and constants shared across the application.
No Flask routing lives here — this keeps helpers easy to test and
portable when migrating to Supabase (just swap the DB calls).
"""

import openpyxl
import re
from datetime import datetime

from extensions import db
from models import Course, ClassSession, TimeSlot, User


def parse_session_time_range(text):
    """Return (start, end) as HH:MM for a clear interval in session text.

    Unrecognized or ambiguous values return (None, None), allowing callers to
    retain the configured slot time.
    """
    if not text:
        return None, None
    value = str(text)
    # Accommodate the workbook's inconsistent "11:45 - Am to 01:15 Pm" form.
    value = re.sub(
        r'(\d{1,2}:\d{2})\s*[-–—]\s*(AM|PM)\s+to\s+(\d{1,2}:\d{2})\s*(AM|PM)',
        r'\1 \2 to \3 \4', value, flags=re.IGNORECASE,
    )
    match = re.search(
        r'(?<!\d)(\d{1,2}):(\d{2})\s*(AM|PM)?\s*'
        r'(?:-|–|—|\bto\b)\s*'
        r'(\d{1,2}):(\d{2})\s*(AM|PM)?(?!\d)',
        value, flags=re.IGNORECASE,
    )
    if not match:
        return None, None
    h1, m1, ap1, h2, m2, ap2 = match.groups()
    ap1, ap2 = (ap1 or ap2), (ap2 or ap1)

    def to_minutes(hour, minute, meridiem):
        hour, minute = int(hour), int(minute)
        if minute > 59:
            return None
        if meridiem:
            if not 1 <= hour <= 12:
                return None
            hour = hour % 12 + (12 if meridiem.upper() == 'PM' else 0)
        elif hour > 23:
            return None
        return hour * 60 + minute

    start = to_minutes(h1, m1, ap1)
    end = to_minutes(h2, m2, ap2)
    if start is None or end is None or end <= start:
        return None, None
    return f'{start // 60:02d}:{start % 60:02d}', f'{end // 60:02d}:{end % 60:02d}'

# ─── Last-sync timestamp (in-process, resets on server restart) ───────────────
_last_sync_time: datetime | None = None

def get_last_sync_time() -> datetime | None:
    return _last_sync_time

def _mark_synced():
    global _last_sync_time
    _last_sync_time = datetime.utcnow()

# ─── Constants ────────────────────────────────────────────────────────────────

DEFAULT_SLOTS = [
    {'slot_number': 1, 'label': '10:00 AM – 11:30 AM', 'start_time': '10:00', 'end_time': '11:30'},
    {'slot_number': 2, 'label': '12:00 PM – 01:30 PM', 'start_time': '12:00', 'end_time': '13:30'},
    {'slot_number': 3, 'label': '02:30 PM – 04:00 PM', 'start_time': '14:30', 'end_time': '16:00'},
    {'slot_number': 4, 'label': '04:30 PM – 06:00 PM', 'start_time': '16:30', 'end_time': '18:00'},
]

DEFAULT_SLOTS_PGP2 = DEFAULT_SLOTS + [
    {'slot_number': 5, 'label': '06:00 PM – 07:30 PM', 'start_time': '18:00', 'end_time': '19:30'},
]

COURSE_COLORS = [
    '#2952CC',  # IIM Royal Blue
    '#C9A227',  # IIM Gold
    '#1565C0',  # Deep Blue
    '#0891B2',  # Teal
    '#10b981',  # Emerald
    '#4F78E8',  # Light IIM Blue
    '#D97706',  # Amber-Gold
    '#0E7490',  # Dark Teal
]

COURSE_ABBR_MAP = {
    # Term I
    'FRA': 'FRA', 'MM': 'MM', 'DS': 'DS-I', 'DS-I': 'DS-I',
    'MC': 'MC', 'MComp': 'MComp', 'OBD': 'OBD', 'BE': 'BE',
    'IBA': 'IBA',
    # Term II
    'BIDV': 'BIDV', 'DS II': 'DS-II', 'DSII': 'DS-II', 'DS-II': 'DS-II',
    'ELCBA': 'ELCBA', 'ESG': 'ESG', 'FM': 'FM',
    'HRM': 'HRM', 'ISBL': 'ISBL', 'OSCM': 'OSCM',
}


# ─── Slot helpers ─────────────────────────────────────────────────────────────

def get_slots_dict(cohort='PGP1'):
    """Return slot dict for a cohort from DB, falling back to cohort defaults if table is empty."""
    normalized = cohort if cohort in ('PGP1', 'PGP2') else 'PGP1'
    slots = TimeSlot.query.filter_by(cohort=normalized).order_by(TimeSlot.slot_number).all()
    if slots:
        return {s.slot_number: {'label': s.label, 'start': s.start_time, 'end': s.end_time} for s in slots}
    defaults = DEFAULT_SLOTS_PGP2 if normalized == 'PGP2' else DEFAULT_SLOTS
    return {d['slot_number']: {'label': d['label'], 'start': d['start_time'], 'end': d['end_time']} for d in defaults}


def seed_default_slots():
    """Seed default time slots per cohort (PGP1 and PGP2) when missing."""
    cohort_defaults = {
        'PGP1': DEFAULT_SLOTS,
        'PGP2': DEFAULT_SLOTS_PGP2,
    }
    added = 0
    for cohort, defaults in cohort_defaults.items():
        if TimeSlot.query.filter_by(cohort=cohort).count() == 0:
            for d in defaults:
                db.session.add(TimeSlot(cohort=cohort, **d))
                added += 1
    if added:
        db.session.commit()
        print(f'[OK] Seeded {added} default time slots across cohorts.')


# ─── Course / Excel helpers ───────────────────────────────────────────────────

def _compact_course_key(text):
    """Normalize a course code/abbr for matching (uppercase, strip spaces)."""
    return re.sub(r'\s+', '', (text or '').upper())


def parse_subject_abbr(text, known_shorts=None):
    """Extract short course code from cell text."""
    if not text:
        return None
    text = text.strip()
    upper_text = text.upper()
    compact_text = _compact_course_key(text)

    # Check known course abbreviations (longest first) against both raw and space-collapsed text
    candidates = list(known_shorts or []) + [
        'DS II', 'DS-II', 'DS-I', 'MComp', 'ELCBA', 'BIDV', 'OSCM',
        'ISBL', 'HRM', 'ESG', 'FM', 'FRA', 'MM', 'MC', 'OBD', 'BE', 'IBA',
    ]
    # Deduplicate preserving longest-first priority
    seen = set()
    ordered = []
    for c in sorted((str(x).strip() for x in candidates if x), key=len, reverse=True):
        cu = c.upper()
        if cu not in seen:
            seen.add(cu)
            ordered.append(c)

    for abbr in ordered:
        au = abbr.upper()
        ac = _compact_course_key(abbr)
        if re.search(rf'(?:^|[^A-Z0-9&]){re.escape(au)}(?:$|[^A-Z0-9&])', upper_text):
            return abbr
        if ac and (compact_text.startswith(ac) or re.match(rf'^{re.escape(ac)}(?:[-–\s(]|$)', compact_text)):
            return abbr

    # Fallback: strip trailing "-1", "Session 1", "(Prof...)"
    m = re.match(r'^([A-Za-z0-9&]+)\s*(?:[-–]\s*\d+|\(|$)', text)
    if m:
        return m.group(1)
    return text.split()[0] if text else None


def _normalize_excel_date(dt_val, prev_date=None):
    """Normalize Excel datetime.date, fixing common year typos (e.g., 2006 -> 2026, Dec->Jan rollover)."""
    d = dt_val.date() if isinstance(dt_val, datetime) else dt_val
    if d.year < 2020:
        # e.g., Excel shortcut '12/6/06' entered instead of '12/6/26'
        d = d.replace(year=2026)
    if prev_date is not None and d < prev_date and d.month <= 3 and prev_date.month >= 11:
        d = d.replace(year=prev_date.year + 1)
    return d


def _detect_schedule_layout(ws):
    """Find the 'Date' header row and map slot column indices -> slot_number."""
    header_row_idx = 3
    header_row = None
    for idx, row in enumerate(ws.iter_rows(min_row=1, max_row=min(15, ws.max_row), values_only=True), 1):
        if row and row[0] is not None and str(row[0]).strip().lower() == 'date':
            header_row_idx = idx
            header_row = row
            break

    if not header_row:
        return 3, False, {2: 1, 3: 2, 5: 3, 6: 4}

    has_section = (
        len(header_row) > 2
        and header_row[2] is not None
        and 'section' in str(header_row[2]).strip().lower()
    )
    start_col = 3 if has_section else 2
    col_to_slot = {}
    slot_num = 1
    for col_idx in range(start_col, len(header_row)):
        cell = header_row[col_idx]
        if cell is None:
            continue
        h = str(cell).strip()
        if not h:
            continue
        hl = h.lower()
        # Skip midday lunch column (1:00-2:00 / 1:30-2:30 / explicit "lunch")
        if 'lunch' in hl or re.match(r'^0?1:(?:00|30)\s*(?:pm)?\s*[-–]', hl):
            continue
        col_to_slot[col_idx] = slot_num
        slot_num += 1

    if not col_to_slot:
        col_to_slot = {3: 1, 4: 2, 6: 3, 7: 4, 8: 5} if has_section else {2: 1, 3: 2, 5: 3, 6: 4}

    return header_row_idx, has_section, col_to_slot


def import_excel(source, cohort='PGP1'):
    """Parse Excel timetable and populate the DB.

    Supports both single-sheet Term I/II workbooks and multi-sheet PGP2 Term VI
    workbooks ('SCHEDULE' + 'COURSE DETAIL').
    """
    cohort = (cohort or 'PGP1').strip().upper()
    if cohort not in ('PGP1', 'PGP2'):
        cohort = 'PGP1'

    wb = openpyxl.load_workbook(source, data_only=True)
    ws = wb['SCHEDULE'] if 'SCHEDULE' in wb.sheetnames else wb.active

    course_color_idx = Course.query.count()
    courses_by_short = {}

    if 'COURSE DETAIL' in wb.sheetnames:
        cd_ws = wb['COURSE DETAIL']
        last_area = None
        roman_term_num = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6}
        for row in cd_ws.iter_rows(min_row=1, max_row=cd_ws.max_row, values_only=True):
            if not row or row[0] is None or isinstance(row[0], datetime):
                continue
            try:
                no = int(float(row[0]))
            except (TypeError, ValueError):
                continue

            if len(row) > 1 and row[1]:
                last_area = re.sub(r'\s+', ' ', str(row[1])).strip()
            name = re.sub(r'\s+', ' ', str(row[2])).strip() if len(row) > 2 and row[2] else None
            short = str(row[3]).strip() if len(row) > 3 and row[3] else None
            if not name or not short:
                continue

            try:
                credits = float(row[4]) if len(row) > 4 and row[4] is not None else 3.0
            except (TypeError, ValueError):
                credits = 3.0

            term_raw = str(row[5]).strip().upper() if len(row) > 5 and row[5] else 'VI'
            term_digit = roman_term_num.get(term_raw, 6)
            code = f'MBA-BA{term_digit}{no:02d}'
            faculty = re.sub(r'\s+', ' ', str(row[6])).strip() if len(row) > 6 and row[6] else None

            existing = (
                Course.query.filter_by(code=code).first()
                or Course.query.filter_by(short_name=short, cohort=cohort).first()
            )
            if not existing:
                course = Course(
                    code=code,
                    name=name,
                    credits=credits,
                    area=last_area,
                    faculty=faculty,
                    short_name=short,
                    cohort=cohort,
                    color=COURSE_COLORS[course_color_idx % len(COURSE_COLORS)],
                )
                db.session.add(course)
                db.session.flush()
                course_color_idx += 1
                courses_by_short[short] = course
            else:
                existing.cohort = cohort
                if faculty and not existing.faculty:
                    existing.faculty = faculty
                if last_area and not existing.area:
                    existing.area = last_area
                courses_by_short[existing.short_name or short] = existing
        db.session.commit()
    else:
        # Read course table at bottom (rows where col[0] is a numeric course number)
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True):
            if row[0] is None:
                continue
            try:
                float(row[0])
            except (TypeError, ValueError):
                continue
            # Skip rows that are actually date values (datetime parses to float too)
            if isinstance(row[0], datetime):
                continue

            no = float(row[0])
            name = str(row[1]).strip() if row[1] else None
            try:
                credits = float(row[2]) if len(row) > 2 and row[2] is not None else 3.0
            except (TypeError, ValueError):
                credits = 3.0
            area = str(row[3]).strip() if len(row) > 3 and row[3] else None
            code = str(row[4]).strip() if len(row) > 4 and row[4] else f'MBA-BA{int(no):03d}'
            faculty = str(row[5]).strip() if len(row) > 5 and row[5] else None

            if not name:
                continue

            short_map = {
                # Term I courses
                'Business Economics': 'BE',
                'Decision Sciences-I': 'DS-I',
                'Decision Sciences I': 'DS-I',
                'Financial Reporting': 'FRA',
                'Introduction to Business Analytics': 'IBA',
                'Managerial Communication': 'MC',
                'Managerial Computing': 'MComp',
                'Marketing Management': 'MM',
                'Organizational Behaviour': 'OBD',
                # Term II courses
                'Business Intelligence and Data Visualisation': 'BIDV',
                'Decision Sciences-II': 'DS-II',
                'Decision Sciences II': 'DS II',
                'Emerging Legal Concepts for Business Analytics': 'ELCBA',
                'Environmental, Social & Governance': 'ESG',
                'Environmental Social and Governance': 'ESG',
                'Financial Management': 'FM',
                'Human Resource Management': 'HRM',
                'Indian Society, Business & Law': 'ISBL',
                'Indian Society Business and Law': 'ISBL',
                'Operations & Supply Chain Management': 'OSCM',
                'Operations and Supply Chain Management': 'OSCM',
            }
            short = next((v for k, v in short_map.items() if k.lower() in name.lower()), name[:4])

            existing = Course.query.filter_by(code=code).first()
            if not existing:
                course = Course(
                    code=code,
                    name=name,
                    credits=credits,
                    area=area,
                    faculty=faculty,
                    short_name=short,
                    cohort=cohort,
                    color=COURSE_COLORS[course_color_idx % len(COURSE_COLORS)],
                )
                db.session.add(course)
                db.session.flush()
                course_color_idx += 1
                courses_by_short[short] = course
            else:
                existing.cohort = cohort
                courses_by_short[existing.short_name] = existing

        db.session.commit()

    # ── Term II (PGP1): seed courses that don't have a lookup table in the Excel ────
    if cohort == 'PGP1':
        TERM_II_COURSES = [
            {'short_name': 'BIDV',  'name': 'Business Intelligence and Data Visualisation', 'code': 'MBA-BA201', 'credits': 3.0, 'area': 'ISM',  'faculty': 'Prof. R Vivek Anand'},
            {'short_name': 'DS-II', 'name': 'Decision Sciences-II',                         'code': 'MBA-BA202', 'credits': 3.0, 'area': 'OM',   'faculty': 'Prof. Harshad Sonar'},
            {'short_name': 'DS II', 'name': 'Decision Sciences-II',                         'code': 'MBA-BA202', 'credits': 3.0, 'area': 'OM',   'faculty': 'Prof. Harshad Sonar'},
            {'short_name': 'ELCBA', 'name': 'Emerging Legal Concepts for Business Analytics','code': 'MBA-BA203', 'credits': 1.5, 'area': 'GME',  'faculty': 'Prof. Rashmi Agrawal'},
            {'short_name': 'ESG',   'name': 'Environmental, Social & Governance',           'code': 'MBA-BA204', 'credits': 1.5, 'area': 'GME',  'faculty': 'Prof. Sumita Sindhi'},
            {'short_name': 'FM',    'name': 'Financial Management',                          'code': 'MBA-BA205', 'credits': 3.0, 'area': 'F&A',  'faculty': 'Prof. Garima Goel'},
            {'short_name': 'HRM',   'name': 'Human Resource Management',                    'code': 'MBA-BA206', 'credits': 3.0, 'area': 'OBHR', 'faculty': 'Prof. Padmavathy Dhillon'},
            {'short_name': 'ISBL',  'name': 'Indian Society, Business & Law',               'code': 'MBA-BA207', 'credits': 1.5, 'area': 'GME',  'faculty': ''},
            {'short_name': 'OSCM',  'name': 'Operations & Supply Chain Management',         'code': 'MBA-BA208', 'credits': 3.0, 'area': 'OM',   'faculty': 'Prof. Ramakrushna Padhy'},
        ]
        for cd in TERM_II_COURSES:
            existing = Course.query.filter_by(code=cd['code']).first()
            if not existing:
                course = Course(
                    code=cd['code'],
                    name=cd['name'],
                    credits=cd['credits'],
                    area=cd['area'],
                    faculty=cd['faculty'],
                    short_name=cd['short_name'],
                    cohort='PGP1',
                    color=COURSE_COLORS[course_color_idx % len(COURSE_COLORS)],
                )
                db.session.add(course)
                db.session.flush()
                course_color_idx += 1
            else:
                existing.cohort = 'PGP1'
                existing.faculty = cd['faculty'] or existing.faculty
            courses_by_short[cd['short_name']] = existing or Course.query.filter_by(code=cd['code']).first()
        db.session.commit()

    # Refresh courses_by_short from DB (preferring matching cohort)
    compact_courses = {}
    for c in Course.query.filter(Course.cohort != cohort).all() + Course.query.filter_by(cohort=cohort).all():
        if c.short_name:
            courses_by_short[c.short_name] = c
            compact_courses[_compact_course_key(c.short_name)] = c

    header_row_idx, has_section_col, col_to_slot = _detect_schedule_layout(ws)

    # ── Upsert sessions (immutable once started) ──────────────────────────────
    from datetime import date as _date
    today = _date.today()

    new_excel_keys = set()
    seen_session_ids = set()
    current_date_val = None
    current_day_name = ''
    prev_date_val = None

    for row in ws.iter_rows(min_row=header_row_idx + 1, max_row=ws.max_row, values_only=True):
        if not row:
            continue
        if isinstance(row[0], str):
            first_cell = row[0].strip().lower()
            third_cell = str(row[2]).strip().lower() if len(row) > 2 and row[2] is not None else ''
            if first_cell in ('no', 'no.', 'sl.no', 'sl.no.', 'sl.n0.', 's.no', 's.no.', 'course name', 'courses', 'date') or third_cell == 'course name':
                # Reached a bottom legend/course/exam-summary sub-table — stop parsing timetable rows
                break
        if isinstance(row[0], datetime):
            current_date_val = _normalize_excel_date(row[0], prev_date=prev_date_val)
            prev_date_val = current_date_val
            current_day_name = str(row[1]).strip() if len(row) > 1 and row[1] else current_date_val.strftime('%A')
        elif (
            row[0] is None
            and has_section_col
            and current_date_val is not None
            and len(row) > 2
            and row[2]
        ):
            # Continuation row for parallel sections (e.g. "Single Section-2") sharing merged date cell
            pass
        else:
            current_date_val = None
            continue

        date_val = current_date_val
        day_name = current_day_name

        for col_idx, slot_num in col_to_slot.items():
            cell_val = row[col_idx] if col_idx < len(row) else None
            if not cell_val:
                continue
            text = str(cell_val).strip()
            if not text:
                continue

            is_special = any(kw in text.upper() for kw in [
                'TERM', 'HOLIDAY', 'INDEPENDENCE', 'MILAD', 'BREAK', 'MID',
                'DIWALI', 'DUSSHERA', 'GANDHI', 'GURU NANAK', 'MARMAGYA',
                'INDUSTRY VISIT', 'INDUSTRIAL VISIT', 'END TERM',
                'REGISTRATION', 'SAC ACTIVITY', 'CHRISTMAS', 'CHRISHMAS', 'REPUBLIC DAY',
            ])
            abbr = parse_subject_abbr(text, known_shorts=courses_by_short.keys())
            course_obj = (
                courses_by_short.get(abbr)
                or compact_courses.get(_compact_course_key(abbr))
            ) if abbr else None
            start_time, end_time = parse_session_time_range(text)
            if slot_num == 5 and not start_time:
                start_time, end_time = '18:00', '19:30'

            is_locked = date_val < today

            if has_section_col:
                candidates = ClassSession.query.filter_by(date=date_val, slot=slot_num, cohort=cohort).all()
                existing = None
                for cand in candidates:
                    if cand.id in seen_session_ids:
                        continue
                    if course_obj and cand.course_id == course_obj.id:
                        existing = cand
                        break
                    if not course_obj and cand.course_id is None and cand.subject_raw == text:
                        existing = cand
                        break
            else:
                new_excel_keys.add((date_val, slot_num))
                existing = ClassSession.query.filter_by(date=date_val, slot=slot_num, cohort=cohort).first()

            if existing:
                seen_session_ids.add(existing.id)
                if is_locked:
                    existing.start_time, existing.end_time = start_time, end_time
                    continue
                existing.subject_raw = text
                existing.start_time, existing.end_time = start_time, end_time
                existing.course_id   = course_obj.id if course_obj else None
                existing.is_special  = is_special
                existing.day_name    = day_name
            else:
                session_obj = ClassSession(
                    date=date_val,
                    day_name=day_name,
                    slot=slot_num,
                    cohort=cohort,
                    start_time=start_time,
                    end_time=end_time,
                    subject_raw=text,
                    course_id=course_obj.id if course_obj else None,
                    is_special=is_special,
                )
                db.session.add(session_obj)
                db.session.flush()
                seen_session_ids.add(session_obj.id)

    # Remove future sessions that no longer appear in the new Excel
    # (Only safe to remove sessions that haven't started yet)
    future_sessions = ClassSession.query.filter(ClassSession.date >= today, ClassSession.cohort == cohort).all()
    for s in future_sessions:
        if has_section_col:
            if s.id not in seen_session_ids:
                db.session.delete(s)
        else:
            if (s.date, s.slot) not in new_excel_keys:
                db.session.delete(s)

    db.session.commit()
    _mark_synced()


# ─── Google OAuth & Sheets Sync Helpers ───────────────────────────────────────

GOOGLE_OAUTH_SCOPES = [
    'openid',
    'email',
    'profile',
    'https://www.googleapis.com/auth/drive.readonly',
]


def _provider_for_cohort(cohort=None):
    """Return the GoogleOAuthCredential provider key for a cohort."""
    return 'google_pgp2' if (cohort or '').strip().upper() == 'PGP2' else 'google'


def get_google_oauth_credential(cohort=None, fallback=True):
    """Return GoogleOAuthCredential for the given cohort (or primary 'google').

    For PGP2, returns the dedicated 'google_pgp2' credential if connected;
    otherwise falls back to the primary 'google' credential when fallback=True.
    """
    from models import GoogleOAuthCredential
    provider = _provider_for_cohort(cohort)
    cred = GoogleOAuthCredential.query.filter_by(provider=provider).first()
    if provider == 'google_pgp2' and fallback and (not cred or not cred.is_connected):
        return GoogleOAuthCredential.query.filter_by(provider='google').first()
    return cred


def get_or_create_google_oauth_credential(provider='google'):
    """Return the GoogleOAuthCredential row for provider, creating it if absent."""
    from models import GoogleOAuthCredential
    cred = GoogleOAuthCredential.query.filter_by(provider=provider).first()
    if not cred:
        cred = GoogleOAuthCredential(provider=provider)
        db.session.add(cred)
        db.session.flush()
    return cred


def normalize_domain(domain_str):
    """Normalize an allowed Workspace domain (strip whitespace, @, lowercase)."""
    return (domain_str or '').strip().lstrip('@').lower()


def get_effective_allowed_domain(cred=None):
    """Return the institution domain restriction (primary 'google' DB overrides Config default)."""
    from config import Config
    if cred is None or cred.provider != 'google':
        cred = get_google_oauth_credential(cohort='PGP1', fallback=False)
    if cred is not None and cred.allowed_domain is not None:
        return normalize_domain(cred.allowed_domain)
    return normalize_domain(Config.GOOGLE_OAUTH_ALLOWED_DOMAIN)


def extract_google_sheet_id(source):
    """Extract Google Drive/Sheets file ID from a URL or bare ID.

    Returns None if the input is an Apps Script URL or not a Drive file ID.
    """
    value = (source or '').strip()
    if not value:
        return None
    if 'script.google.com' in value.lower():
        return None

    m = re.search(r'docs\.google\.com/spreadsheets/d/([a-zA-Z0-9_-]+)', value)
    if m:
        return m.group(1)

    m = re.search(r'drive\.google\.com/(?:file/d/|open\?id=)([a-zA-Z0-9_-]+)', value)
    if m:
        return m.group(1)

    if '://' not in value and re.fullmatch(r'[a-zA-Z0-9_-]{20,}', value):
        return value

    return None


def resolve_sync_source(sync_url=None, cohort='PGP1'):
    """Resolve the timetable source (URL or Sheet ID) for the given cohort."""
    import os
    from config import Config

    explicit = (sync_url or '').strip()
    if explicit:
        return explicit

    cred = get_google_oauth_credential()
    if cred:
        db_source = (cred.pgp2_sheet_source if cohort == 'PGP2' else cred.pgp1_sheet_source) or ''
        if db_source.strip():
            return db_source.strip()

    env_name = 'GOOGLE_SHEET_SYNC_URL_PGP2' if cohort == 'PGP2' else 'GOOGLE_SHEET_SYNC_URL'
    return (os.environ.get(env_name, '').strip() or getattr(Config, env_name, '') or '').strip()


def refresh_google_access_token(cred):
    """Return a valid Google OAuth access token, refreshing via refresh_token if needed."""
    import json
    from datetime import timedelta, timezone
    from urllib.error import HTTPError
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen
    from config import Config

    if not cred or not cred.refresh_token:
        raise RuntimeError('Google OAuth is not connected. Connect an institution account in Admin -> Import.')

    now_utc = datetime.now(timezone.utc)
    expiry = cred.token_expiry
    if expiry is not None and expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    if cred.access_token and expiry and expiry > (now_utc + timedelta(seconds=60)):
        return cred.access_token

    if not Config.GOOGLE_OAUTH_CLIENT_ID or not Config.GOOGLE_OAUTH_CLIENT_SECRET:
        raise RuntimeError('GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET are not configured on the server.')

    payload = urlencode({
        'client_id': Config.GOOGLE_OAUTH_CLIENT_ID,
        'client_secret': Config.GOOGLE_OAUTH_CLIENT_SECRET,
        'refresh_token': cred.refresh_token,
        'grant_type': 'refresh_token',
    }).encode('utf-8')

    req = Request(
        'https://oauth2.googleapis.com/token',
        data=payload,
        headers={'Content-Type': 'application/x-www-form-urlencoded'},
        method='POST',
    )
    try:
        with urlopen(req, timeout=20) as resp:
            token_data = json.loads(resp.read().decode('utf-8'))
    except HTTPError as err:
        err_body = err.read().decode('utf-8', errors='ignore')
        raise RuntimeError(f'Failed to refresh Google OAuth token ({err.code}). Please reconnect Google OAuth. {err_body[:200]}')

    access_token = token_data.get('access_token')
    if not access_token:
        raise RuntimeError('Google token refresh returned no access_token. Please reconnect Google OAuth.')

    expires_in = int(token_data.get('expires_in', 3600))
    cred.access_token = access_token
    cred.token_expiry = now_utc + timedelta(seconds=expires_in)
    cred.updated_at = now_utc
    db.session.commit()
    return access_token


def _decode_xlsx_payload(content):
    """Return raw .xlsx bytes from either direct PK bytes or base64-encoded content."""
    import base64

    if content.startswith(b'PK'):
        return content
    try:
        decoded = base64.b64decode(content, validate=True)
        if decoded.startswith(b'PK'):
            return decoded
    except Exception:
        pass
    return None


def sync_from_google_sheet(sync_url=None, cohort='PGP1'):
    """Fetch timetable from Google Drive (via OAuth) or Apps Script Web App proxy."""
def _record_google_sync_result(cohort, ok, message):
    """Persist last sync timestamp and per-cohort Success/Failure status."""
    from datetime import timezone
    try:
        cred = get_or_create_google_oauth_credential()
        now_utc = datetime.now(timezone.utc)
        cred.last_sync_at = now_utc
        status_label = 'Success' if ok else 'Failure'
        msg_text = (message or '')[:500]
        if (cohort or 'PGP1').strip().upper() == 'PGP2':
            cred.pgp2_last_sync_status = status_label
            cred.pgp2_last_sync_message = msg_text
        else:
            cred.pgp1_last_sync_status = status_label
            cred.pgp1_last_sync_message = msg_text
        cred.updated_at = now_utc
        db.session.commit()
    except Exception:
        db.session.rollback()


def _fetch_and_import_google_sheet(sync_url=None, cohort='PGP1'):
    """Core fetch + import for sync_from_google_sheet."""
    import io
    from urllib.error import HTTPError
    from urllib.request import urlopen, Request

    raw_source = resolve_sync_source(sync_url=sync_url, cohort=cohort)
    if not raw_source:
        return False, f"No Google Sheet source is configured for {cohort}. Set it in Admin -> Import."

    file_id = extract_google_sheet_id(raw_source)
    cred = get_google_oauth_credential(cohort=cohort, fallback=True)

    try:
        if file_id:
            if not cred or not cred.refresh_token:
                return False, "Google OAuth is not connected. Connect your institution Google account on the Sync page first."
            access_token = refresh_google_access_token(cred)
            export_url = (
                f'https://www.googleapis.com/drive/v3/files/{file_id}/export'
                '?mimeType=application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            req = Request(
                export_url,
                headers={
                    'Authorization': f'Bearer {access_token}',
                    'Accept': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                },
            )
            try:
                with urlopen(req, timeout=45) as resp:
                    content = resp.read()
            except HTTPError as err:
                err_text = err.read().decode('utf-8', errors='ignore')
                # If the Drive file is an uploaded .xlsx binary (not a native Google Sheet),
                # Drive export returns 403 fileNotExportable — download directly via alt=media.
                if err.code in (400, 403) and ('fileNotExportable' in err_text or 'Docs Editors' in err_text):
                    media_url = f'https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&supportsAllDrives=true'
                    media_req = Request(media_url, headers={'Authorization': f'Bearer {access_token}'})
                    with urlopen(media_req, timeout=45) as media_resp:
                        content = media_resp.read()
                elif err.code in (401, 403):
                    return False, f"Google Drive access denied ({err.code}). Ensure {cred.email} has access to this sheet."
                elif err.code == 404:
                    return False, "Google Sheet not found (404). Check the Sheet URL / ID and sharing permissions."
                else:
                    return False, f"Google Drive export failed ({err.code}): {err_text[:200]}"
            file_bytes = _decode_xlsx_payload(content)
            if not file_bytes:
                return False, "Google Drive export did not return a valid .xlsx workbook."
        else:
            # Apps Script Web App or direct HTTPS export URL
            url = raw_source.replace('\n', '').replace('\r', '').replace(' ', '').strip()
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            if cred and cred.refresh_token:
                access_token = refresh_google_access_token(cred)
                headers['Authorization'] = f'Bearer {access_token}'

            req = Request(url, headers=headers)
            with urlopen(req, timeout=45) as resp:
                content = resp.read()

            file_bytes = _decode_xlsx_payload(content)
            if not file_bytes:
                head = content[:256].lower()
                if b'<html' in head or b'<!doctype' in head:
                    return False, (
                        "Google returned an HTML sign-in/permission page instead of timetable data. "
                        "For institution-only sheets, paste the Google Sheet URL (docs.google.com/spreadsheets/d/...) "
                        "with Google OAuth connected rather than an Apps Script URL."
                    )
                return False, "Invalid response from Google Sheets proxy. Verify the URL and permissions."

        stream = io.BytesIO(file_bytes)
        import_excel(stream, cohort=cohort)  # import_excel calls _mark_synced internally
        return True, f"Timetable ({cohort}) successfully synced from Google!"
    except Exception as e:
        db.session.rollback()
        return False, f"Failed to sync: {str(e)}"


def sync_from_google_sheet(sync_url=None, cohort='PGP1'):
    """Fetch timetable from Google Drive (via OAuth) or Apps Script Web App proxy."""
    ok, msg = _fetch_and_import_google_sheet(sync_url=sync_url, cohort=cohort)
    _record_google_sync_result(cohort, ok, msg)
    return ok, msg


OAUTH_SYNC_INTERVAL_HOURS = 3


def run_scheduled_oauth_sync():
    """Run scheduled sync for Google OAuth Drive Sheet sources only.

    Skips Apps Script URLs (without deleting any Apps Script config/code).
    Returns a dict: {'ran': bool, 'all_ok': bool, 'results': [(cohort, ok, msg)], 'skipped': [cohort], 'reason': str}.
    """
    results = []
    skipped = []
    missing_auth = []
    for cohort in ('PGP1', 'PGP2'):
        src = resolve_sync_source(cohort=cohort)
        if not src:
            continue
        # Only run Drive/Sheets OAuth sources; skip Apps Script URLs for scheduled jobs
        if not extract_google_sheet_id(src):
            skipped.append(cohort)
            continue
        cred = get_google_oauth_credential(cohort=cohort, fallback=True)
        if not cred or not cred.is_connected:
            missing_auth.append(cohort)
            continue
        ok, msg = sync_from_google_sheet(cohort=cohort)
        results.append((cohort, ok, msg))

    if not results:
        if skipped and not missing_auth:
            reason = 'Only Apps Script URLs are configured; scheduled Apps Script jobs are disabled.'
        elif missing_auth:
            reason = f'Google OAuth is not connected for: {", ".join(missing_auth)}.'
        else:
            reason = 'No Google Sheet OAuth sources are configured.'
        return {
            'ran': False,
            'all_ok': False,
            'results': [],
            'skipped': skipped,
            'reason': reason,
        }

    all_ok = all(ok for _, ok, _ in results)
    return {
        'ran': True,
        'all_ok': all_ok,
        'results': results,
        'skipped': skipped,
        'reason': '',
    }


def start_morning_scheduler(app):
    """Start a background daemon thread that:
    1. Auto-syncs timetable from Google Sheet every morning at 06:00 AM IST.
    2. Sends per-user morning push notifications at their configured morning_time.
    3. Sends server-side pre-class push reminders based on notify_before_class settings.
    """
    import threading
    import time
    from datetime import datetime, timedelta, timezone, date as _date

    def _send_push(notif, title, body, url='/', tag='reminder'):
        """Helper: send a web push to a single Notification row. Returns True on success."""
        import json
        from pywebpush import webpush, WebPushException
        from config import Config
        from extensions import db

        if not notif.push_subscription or notif.push_subscription in ('null', ''):
            return False
        try:
            sub_info = json.loads(notif.push_subscription)
        except Exception:
            return False
        if not isinstance(sub_info, dict) or not sub_info.get('endpoint'):
            return False

        payload = json.dumps({
            'title': title,
            'body': body,
            'url': url,
            'tag': tag,
            'timestamp': int(datetime.utcnow().timestamp() * 1000)
        })
        try:
            webpush(
                subscription_info=sub_info,
                data=payload,
                vapid_private_key=Config.VAPID_PRIVATE_KEY,
                vapid_claims={'sub': f'mailto:{Config.VAPID_CLAIM_EMAIL}'},
                timeout=10
            )
            return True
        except WebPushException as ex:
            status_code = getattr(ex.response, 'status_code', None) if hasattr(ex, 'response') else None
            if status_code in [400, 401, 404, 410]:
                # Subscription expired — clear it
                try:
                    notif.push_subscription = None
                    db.session.commit()
                except Exception:
                    db.session.rollback()
        except Exception:
            pass
        return False

    def _scheduler_loop():
        time.sleep(10)  # Initial delay after server boot
        ist_tz = timezone(timedelta(hours=5, minutes=30))
        last_oauth_sync_utc = None

        # Track sent notifications to avoid duplicates within one server session
        morning_sent = set()   # (user_id, date_str)
        class_sent = set()     # (user_id, session_id)

        while True:
            try:
                now_utc = datetime.now(timezone.utc)
                now_ist = datetime.now(ist_tz)
                today_str = now_ist.strftime('%Y-%m-%d')
                now_time_str = now_ist.strftime('%H:%M')

                # ── 1. Google OAuth Sheet Auto-Sync (every 3 hours, no Apps Script) ──
                due_for_sync = (
                    last_oauth_sync_utc is None
                    or (now_utc - last_oauth_sync_utc) >= timedelta(hours=OAUTH_SYNC_INTERVAL_HOURS)
                )
                if due_for_sync:
                    with app.app_context():
                        summary = run_scheduled_oauth_sync()
                        if summary['ran']:
                            print(f'[AUTO-SYNC] [{now_ist.strftime("%Y-%m-%d %H:%M:%S")}] Running 3-hour Google OAuth timetable sync...')
                            for cohort, success, msg in summary['results']:
                                print(f'[AUTO-SYNC] [{cohort}] Result: {msg}')
                            if summary['skipped']:
                                print(f'[AUTO-SYNC] Skipped Apps Script cohort(s): {", ".join(summary["skipped"])}')
                            if summary['all_ok']:
                                last_oauth_sync_utc = now_utc
                            else:
                                # Retry transient failures after 15 minutes
                                last_oauth_sync_utc = now_utc - timedelta(hours=OAUTH_SYNC_INTERVAL_HOURS) + timedelta(minutes=15)

                # ── 2. Per-user morning push notification ─────────────────────
                with app.app_context():
                    from models import Notification, ClassSession, TimeSlot, UserSelectedCourse
                    from config import Config

                    if Config.VAPID_PRIVATE_KEY:
                        all_notifs = Notification.query.filter(
                            Notification.push_subscription.isnot(None),
                            Notification.push_subscription != 'null',
                            Notification.push_subscription != ''
                        ).all()

                        today_date = _date.fromisoformat(today_str)

                        def _sessions_for_notif(notif):
                            cohort = notif.user.pgp_cohort
                            query = ClassSession.query.filter_by(date=today_date, cohort=cohort)
                            if cohort == 'PGP2':
                                selected = [row.course_id for row in UserSelectedCourse.query.filter_by(user_id=notif.user_id).all()]
                                if selected:
                                    query = query.filter(db.or_(ClassSession.is_special.is_(True), ClassSession.course_id.in_(selected)))
                                else:
                                    query = query.filter(ClassSession.is_special.is_(True))
                            return query.order_by(ClassSession.slot).all()

                        for notif in all_notifs:
                            # ── Morning summary ───────────────────────────────
                            if notif.notify_morning and notif.morning_time:
                                morning_key = (notif.user_id, today_str)
                                # Check if current time matches morning_time (within the 5-min check window)
                                if now_time_str >= notif.morning_time and morning_key not in morning_sent:
                                    sessions_today = _sessions_for_notif(notif)
                                    class_sessions = [s for s in sessions_today if not s.is_special]
                                    count = len(class_sessions)
                                    if count > 0:
                                        first = class_sessions[0]
                                        first_name = (first.course.short_name if first.course else first.subject_raw) or first.subject_raw
                                        slot_obj = TimeSlot.query.filter_by(slot_number=first.slot, cohort=first.cohort or 'PGP1').first()
                                        first_time = slot_obj.start_time if slot_obj else ''
                                        body = f'You have {count} class{"es" if count > 1 else ""} today. First: {first_name}' + (f' at {first_time}' if first_time else '')
                                    else:
                                        body = 'No classes today! Enjoy your free day. 🎉'
                                    ok = _send_push(notif, 'Good Morning! 🌅', body, '/', 'morning-summary')
                                    if ok:
                                        morning_sent.add(morning_key)
                                        print(f'[NOTIF] Morning summary sent to user {notif.user_id}')

                            # ── Pre-class reminders ───────────────────────────
                            if notif.notify_before_class:
                                mins = notif.notify_minutes_before or 15
                                sessions_today = _sessions_for_notif(notif)
                                for s in sessions_today:
                                    if s.is_special:
                                        continue
                                    class_key = (notif.user_id, s.id)
                                    if class_key in class_sent:
                                        continue
                                    slot_obj = TimeSlot.query.filter_by(slot_number=s.slot, cohort=s.cohort or 'PGP1').first()
                                    if not slot_obj:
                                        continue
                                    # Compute scheduled alert time = class_start - mins_before
                                    sh, sm = map(int, slot_obj.start_time.split(':'))
                                    class_start = now_ist.replace(hour=sh, minute=sm, second=0, microsecond=0)
                                    alert_time = class_start - timedelta(minutes=mins)
                                    alert_str = alert_time.strftime('%H:%M')
                                    # Fire if we are within a 5-minute window of the alert time
                                    if alert_str <= now_time_str < slot_obj.start_time:
                                        subject = (s.course.short_name if s.course else s.subject_raw) or s.subject_raw
                                        body = f'{subject} starts in {mins} minutes'
                                        ok = _send_push(notif, '📚 Class Starting Soon!', body, '/', f'class-{s.id}')
                                        if ok:
                                            class_sent.add(class_key)
                                            print(f'[NOTIF] Pre-class reminder sent to user {notif.user_id} for session {s.id}')

                # Reset daily tracking sets at midnight
                if now_time_str == '00:00':
                    morning_sent.clear()
                    class_sent.clear()

            except Exception as ex:
                print(f'[SCHEDULER Error] {ex}')

            time.sleep(300)  # Check every 5 minutes

    thread = threading.Thread(target=_scheduler_loop, daemon=True)
    thread.start()


def broadcast_push_notification(title, body, url='/', tag='announcement'):
    """Send a custom push notification to all users who have an active push subscription."""
    import json
    from datetime import datetime
    from pywebpush import webpush, WebPushException
    from config import Config
    from models import Notification
    from extensions import db

    if not Config.VAPID_PUBLIC_KEY or not Config.VAPID_PRIVATE_KEY:
        return {'total': 0, 'sent': 0, 'failed': 0, 'error': 'VAPID keys not configured.'}

    # Query all active subscriptions in existing DB (filter out 'null' strings and empties)
    subscriptions = Notification.query.filter(
        Notification.push_subscription.isnot(None),
        Notification.push_subscription != 'null',
        Notification.push_subscription != ''
    ).all()
    if not subscriptions:
        return {'total': 0, 'sent': 0, 'failed': 0, 'message': 'No users have enabled push notifications yet.'}

    vapid_claims = {'sub': f'mailto:{Config.VAPID_CLAIM_EMAIL}'}
    payload = json.dumps({
        'title': title,
        'body': body,
        'url': url or '/',
        'tag': tag or 'announcement',
        'timestamp': int(datetime.utcnow().timestamp() * 1000)
    })

    sent = 0
    failed = 0

    for notif in subscriptions:
        try:
            if not notif.push_subscription or notif.push_subscription == 'null':
                continue
            sub_info = json.loads(notif.push_subscription)
            if not isinstance(sub_info, dict) or not sub_info.get('endpoint'):
                continue

            webpush(
                subscription_info=sub_info,
                data=payload,
                vapid_private_key=Config.VAPID_PRIVATE_KEY,
                vapid_claims=vapid_claims,
                timeout=10
            )
            sent += 1
        except WebPushException as ex:
            failed += 1
            # If subscription expired/unregistered or has invalid VAPID token (400, 401, 404, 410), clear it
            status_code = getattr(ex.response, 'status_code', None) if hasattr(ex, 'response') else None
            if status_code in [400, 401, 404, 410]:
                try:
                    notif.push_subscription = None
                    db.session.commit()
                except Exception:
                    db.session.rollback()
        except Exception:
            failed += 1

    return {
        'total': len(subscriptions),
        'sent': sent,
        'failed': failed,
        'message': f'Notification sent to {sent} of {len(subscriptions)} subscriber(s).'
    }

# ─── DB seeding ───────────────────────────────────────────────────────────────

def create_default_admin():
    """Create the default admin user and seed slots on first run."""
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(username='admin', email='admin@iimsambalpur.ac.in', is_admin=True)
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('[OK] Default admin created: admin / admin123')
    seed_default_slots()
    
def export_timetable_json():
    """Export the entire timetable as a JSON-serializable dict."""
    from models import ClassSession, TimeSlot, Course
    slots_dict = get_slots_dict()
    sessions = ClassSession.query.order_by(ClassSession.date, ClassSession.slot).all()
    timetable = []
    for s in sessions:
        course_info = {
            'id': s.course.id if s.course else None,
            'code': s.course.code if s.course else None,
            'name': s.course.name if s.course else None,
            'short_name': s.course.short_name if s.course else None,
            'color': s.course.color if s.course else None,
        } if s.course else None
        timetable.append({
            'date': s.date.isoformat(),
            'day_name': s.day_name,
            'slot_number': s.slot,
            'slot_label': slots_dict.get(s.slot, {}).get('label'),
            'start_time': s.start_time or slots_dict.get(s.slot, {}).get('start', ''),
            'end_time': s.end_time or slots_dict.get(s.slot, {}).get('end', ''),
            'subject_raw': s.subject_raw,
            'is_special': s.is_special,
            'course': course_info,
        })
    return {
        'last_sync_time': _last_sync_time.isoformat() if _last_sync_time else None,
        'slots': slots_dict,
        'timetable': timetable
    }
    

