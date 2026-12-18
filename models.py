from datetime import datetime
from extensions import db, bcrypt, login_manager


# ─── User ─────────────────────────────────────────────────────────────────────

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    pgp_cohort = db.Column(db.String(4), nullable=False, default='PGP1')
    cohort_setup_complete = db.Column(db.Boolean, nullable=False, default=False)
    selected_courses = db.relationship('UserSelectedCourse', cascade='all, delete-orphan', backref='user')

    # Flask-Login requires these; UserMixin provides them
    @property
    def is_active(self):
        return True

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    @property
    def is_super_admin(self):
        """Super-admin is identified purely by username 'admin'. No DB column needed."""
        return self.username == 'admin'

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'is_admin': self.is_admin,
            'is_super_admin': self.is_super_admin,
            'created_at': self.created_at.isoformat(),
        }


# ─── Course ───────────────────────────────────────────────────────────────────

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    credits = db.Column(db.Float, default=3.0)
    area = db.Column(db.String(50))
    faculty = db.Column(db.String(300))
    short_name = db.Column(db.String(20))   # e.g., "FRA", "MM", "DS-I"
    color = db.Column(db.String(7), default='#2952CC')  # IIM Royal Blue
    course_link = db.Column(db.String(500), nullable=True)  # optional URL
    cohort = db.Column(db.String(4), nullable=False, default='PGP1', index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'credits': self.credits,
            'area': self.area,
            'faculty': self.faculty,
            'short_name': self.short_name,
            'color': self.color,
            'course_link': self.course_link or '',
            'cohort': self.cohort or 'PGP1',
        }


# ─── ClassSession ─────────────────────────────────────────────────────────────

class ClassSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    day_name = db.Column(db.String(20))
    slot = db.Column(db.Integer, nullable=False)    # 1=9:30AM, 2=11:30AM, 3=2:00PM, 4=4:00PM
    start_time = db.Column(db.String(5), nullable=True)  # Optional session-specific HH:MM
    end_time = db.Column(db.String(5), nullable=True)
    subject_raw = db.Column(db.String(300))         # raw text from Excel / edited
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=True)
    course = db.relationship('Course', backref='sessions')
    is_special = db.Column(db.Boolean, default=False)   # holiday / exam
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    cohort = db.Column(db.String(4), nullable=False, default='PGP1', index=True)

    def to_dict(self):
        slot_obj = TimeSlot.query.filter_by(slot_number=self.slot, cohort=self.cohort).first()
        slot_time = slot_obj.start_time if slot_obj else ''
        effective_start = self.start_time or (slot_obj.start_time if slot_obj else '')
        effective_end = self.end_time or (slot_obj.end_time if slot_obj else '')
        is_off_slot = bool(
            self.start_time and self.end_time and slot_obj and
            (self.start_time != slot_obj.start_time or self.end_time != slot_obj.end_time)
        )
        return {
            'id': self.id,
            'date': self.date.isoformat(),
            'day_name': self.day_name,
            'slot': self.slot,
            'cohort': self.cohort or 'PGP1',
            'slot_time': slot_time,
            'start_time': effective_start,
            'end_time': effective_end,
            'is_off_slot': is_off_slot,
            'subject_raw': self.subject_raw,
            'course': self.course.to_dict() if self.course else None,
            'is_special': self.is_special,
            'notes': self.notes,
        }


# ─── Notification ─────────────────────────────────────────────────────────────

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    user = db.relationship('User', backref='notifications')
    push_subscription = db.Column(db.Text)          # JSON Web Push subscription
    notify_before_class = db.Column(db.Boolean, default=True)
    notify_minutes_before = db.Column(db.Integer, default=15)
    notify_morning = db.Column(db.Boolean, default=True)
    morning_time = db.Column(db.String(5), default='07:00')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ─── TimeSlot ─────────────────────────────────────────────────────────────────

class TimeSlot(db.Model):
    """Configurable time slot definitions per cohort."""
    __table_args__ = (
        db.UniqueConstraint('slot_number', 'cohort', name='uq_time_slot_number_cohort'),
    )
    id = db.Column(db.Integer, primary_key=True)
    slot_number = db.Column(db.Integer, nullable=False)    # 1, 2, 3, 4…
    cohort = db.Column(db.String(4), nullable=False, default='PGP1', index=True)
    label = db.Column(db.String(50), nullable=False)        # e.g. '09:30 AM – 11:00 AM'
    start_time = db.Column(db.String(5), nullable=False)    # 'HH:MM' 24h
    end_time = db.Column(db.String(5), nullable=False)      # 'HH:MM' 24h
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'slot_number': self.slot_number,
            'cohort': self.cohort or 'PGP1',
            'label': self.label,
            'start_time': self.start_time,
            'end_time': self.end_time,
        }


# ─── ClassNote ────────────────────────────────────────────────────────────────

class ClassNote(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('class_session.id', ondelete='CASCADE'), nullable=False)
    user_id    = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    content    = db.Column(db.Text, nullable=False)
    is_public  = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    session = db.relationship('ClassSession', backref='class_notes')
    author  = db.relationship('User', backref='class_notes')

    def to_dict(self, current_user_id=None):
        return {
            'id':         self.id,
            'session_id': self.session_id,
            'user_id':    self.user_id,
            'username':   self.author.username,
            'content':    self.content,
            'is_public':  self.is_public,
            'is_mine':    self.user_id == current_user_id,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }


# ─── Reminder ────────────────────────────────────────────────────────────────

class Reminder(db.Model):
    __table_args__ = (
        db.CheckConstraint(
            '(class_session_id IS NOT NULL AND course_id IS NOT NULL) OR '
            '(class_session_id IS NULL AND course_id IS NULL)',
            name='reminder_class_or_standalone_check',
        ),
    )
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id', ondelete='CASCADE'), nullable=True)
    session_id = db.Column('class_session_id', db.Integer, db.ForeignKey('class_session.id', ondelete='CASCADE'), nullable=True)
    reminder_date = db.Column(db.Date, nullable=False)
    reminder_time = db.Column(db.Time, nullable=True)
    reminder_type = db.Column(db.String(20), nullable=False)
    remarks = db.Column(db.Text, nullable=False, default='')
    is_public = db.Column(db.Boolean, nullable=False, default=False)
    cohort = db.Column(db.String(4), nullable=False, default='PGP1', index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    user = db.relationship('User', backref='reminders')
    course = db.relationship('Course')
    session = db.relationship('ClassSession')

    def to_dict(self, current_user_id=None, current_user_is_admin=False):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'username': self.user.username,
            'cohort': self.cohort or 'PGP1',
            'course_id': self.course_id,
            'course': self.course.to_dict() if self.course else None,
            'class_session_id': self.session_id,
            'date': self.reminder_date.isoformat(),
            'time': self.reminder_time.strftime('%H:%M') if self.reminder_time else '',
            'class_title': self.session.subject_raw if self.session else '',
            'reminder_type': self.reminder_type,
            'remarks': self.remarks,
            'is_public': self.is_public,
            'can_manage': self.user_id == current_user_id or (self.is_public and current_user_is_admin),
        }


class UserSelectedCourse(db.Model):
    __tablename__ = 'user_selected_courses'
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id', ondelete='CASCADE'), primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    course = db.relationship('Course')


# ─── GoogleOAuthCredential ────────────────────────────────────────────────────

class GoogleOAuthCredential(db.Model):
    __tablename__ = 'google_oauth_credential'

    id = db.Column(db.Integer, primary_key=True)
    provider = db.Column(db.String(32), unique=True, nullable=False, default='google')
    email = db.Column(db.String(255), nullable=True)
    hosted_domain = db.Column(db.String(120), nullable=True)
    access_token = db.Column(db.Text, nullable=True)
    refresh_token = db.Column(db.Text, nullable=True)
    token_expiry = db.Column(db.DateTime(timezone=True), nullable=True)
    scopes = db.Column(db.Text, nullable=True)
    allowed_domain = db.Column(db.String(120), nullable=True)
    pgp1_sheet_source = db.Column(db.String(500), nullable=True)
    pgp2_sheet_source = db.Column(db.String(500), nullable=True)
    last_sync_at = db.Column(db.DateTime(timezone=True), nullable=True)
    pgp1_last_sync_status = db.Column(db.String(20), nullable=True)
    pgp1_last_sync_message = db.Column(db.Text, nullable=True)
    pgp2_last_sync_status = db.Column(db.String(20), nullable=True)
    pgp2_last_sync_message = db.Column(db.Text, nullable=True)
    connected_by_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    connected_by = db.relationship('User', foreign_keys=[connected_by_id])

    @property
    def is_connected(self):
        return bool(self.refresh_token and self.email)

    @staticmethod
    def _iso_utc(dt):
        if not dt:
            return None
        from datetime import timezone
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc).isoformat()
        return dt.isoformat()

    def to_status_dict(self):
        return {
            'connected': self.is_connected,
            'email': self.email or '',
            'hosted_domain': self.hosted_domain or '',
            'allowed_domain': self.allowed_domain or '',
            'pgp1_sheet_source': self.pgp1_sheet_source or '',
            'pgp2_sheet_source': self.pgp2_sheet_source or '',
            'last_sync_at': self._iso_utc(self.last_sync_at),
            'pgp1_last_sync_status': self.pgp1_last_sync_status or '',
            'pgp1_last_sync_message': self.pgp1_last_sync_message or '',
            'pgp2_last_sync_status': self.pgp2_last_sync_status or '',
            'pgp2_last_sync_message': self.pgp2_last_sync_message or '',
            'scopes': self.scopes or '',
            'updated_at': self._iso_utc(self.updated_at),
        }


# ─── User Loader ──────────────────────────────────────────────────────────────

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
