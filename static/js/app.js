/* ─── IIM Sambalpur Timetable PWA – Main App JS ─────────────────────────── */

'use strict';

// ─── STATE ──────────────────────────────────────────────────────────────────
const state = {
  currentView: 'today',
  today: null,
  todayOffset: 0,              // 0 = today, +1 = tomorrow, -1 = yesterday
  weekStart: null,
  calYear: null,
  calMonth: null,
  allSessions: {},   // date -> [sessions]  (populated by prefetch)
  courses: [],
  reminders: [],
  remindersLoadedAt: null,
  notifTimer: null,
  morningSentDate: null,       // date string when morning notif was last fired

  // Cache tracking
  sessionsCachedAt: null,      // timestamp of last full fetch
  weekCachedAt: null,          // timestamp of last week fetch
  coursesCachedAt: null,       // timestamp of last courses fetch
  prefetchPromise: null,       // deduplicates concurrent prefetch calls
  lastForcedRefresh: null,     // timestamp of last 6-hour forced refresh
};

// Cache TTLs
const SESSIONS_TTL_MS = 5 * 60 * 1000;   // 5 minutes
const COURSES_TTL_MS  = 10 * 60 * 1000;  // 10 minutes

function formatSlotStartLabel(value) {
  if (!value) return '';
  const [h, m] = value.split(':').map(Number);
  return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}

const DEFAULT_SLOT_TIMES = {
  1: { start: '10:00', end: '11:30', label: '10:00 AM' },
  2: { start: '12:00', end: '13:30', label: '12:00 PM' },
  3: { start: '14:30', end: '16:00', label: '02:30 PM' },
  4: { start: '16:30', end: '18:00', label: '04:30 PM' },
  5: { start: '18:00', end: '19:30', label: '06:00 PM' },
};

const SLOT_TIMES = (() => {
  const src = window.COHORT_SLOTS;
  if (!src || typeof src !== 'object' || Object.keys(src).length === 0) {
    return DEFAULT_SLOT_TIMES;
  }
  const out = {};
  for (const [k, v] of Object.entries(src)) {
    out[k] = {
      start: v.start || '',
      end: v.end || '',
      label: formatSlotStartLabel(v.start) || v.label || `Slot ${k}`,
    };
  }
  return out;
})();

function sessionTimes(session) {
  const fallback = SLOT_TIMES[session?.slot] || {};
  return {
    start: session?.start_time || fallback.start || '',
    end: session?.end_time || fallback.end || '',
    label: fallback.label || '',
  };
}

function sessionTimeRange(session) {
  const times = sessionTimes(session);
  return times.start && times.end
    ? `${formatTime(times.start)} – ${formatTime(times.end)}`
    : (times.label || `Slot ${session?.slot ?? ''}`);
}

function sessionStartMinutes(session) {
  const start = sessionTimes(session).start;
  if (!start) return (Number(session?.slot) || 0) * 1440;
  const [hour, minute] = start.split(':').map(Number);
  return hour * 60 + minute;
}

function fmt(d) {
  if (!d) return '';
  if (typeof d === 'string') return d.split('T')[0];
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

function addDays(d, n) {
  const nd = new Date(d);
  nd.setDate(nd.getDate() + n);
  return nd;
}

function toLocalDate(dateStr) {
  const [y, m, d] = dateStr.split('-').map(Number);
  return new Date(y, m - 1, d);
}

function fmtDate(d) {
  return d.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' });
}

function showToast(msg, type = 'info') {
  const c = document.getElementById('toastContainer');
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  t.innerHTML = `<div class="toast-dot"></div><span>${msg}</span>`;
  c.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...opts.headers },
    ...opts
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `HTTP ${res.status}`);
  }
  return res.json();
}

function el(id) { return document.getElementById(id); }

let cohortSetupState = null;
async function openCohortSettings() {
  try {
    cohortSetupState = await api('/api/cohort-settings');
    document.querySelectorAll('input[name="pgpCohort"]').forEach(input => input.checked = input.value === cohortSetupState.cohort);
    const pgp2Courses = (cohortSetupState.courses || []).filter(course => !course.cohort || course.cohort === 'PGP2');
    el('cohortSubjects').style.display = cohortSetupState.cohort === 'PGP2' ? '' : 'none';
    el('cohortSubjects').innerHTML = pgp2Courses.length
      ? pgp2Courses.map(course => `
          <label class="cohort-subject-option"><input type="checkbox" value="${course.id}" ${cohortSetupState.selected_course_ids.includes(course.id) ? 'checked' : ''}><span>${escHtml(course.short_name || course.code)}</span><small>${escHtml(course.name)}</small></label>
        `).join('')
      : '<div class="cohort-subject-empty">No PGP 2 subjects are available yet. Sync the PGP 2 timetable first.</div>';
    el('cohortFeedback').textContent = '';
    el('cohortCancelBtn').style.display = window.COHORT_SETUP_COMPLETE ? '' : 'none';
    el('cohortSettingsOverlay').classList.add('show');
    document.body.style.overflow = 'hidden';
  } catch (error) { showToast(error.message || 'Could not load timetable preferences', 'error'); }
}
function closeCohortSettings() {
  if (!window.COHORT_SETUP_COMPLETE) return;
  el('cohortSettingsOverlay').classList.remove('show');
  document.body.style.overflow = '';
}
async function saveCohortSettings() {
  const cohort = document.querySelector('input[name="pgpCohort"]:checked')?.value;
  const selected_course_ids = [...el('cohortSubjects').querySelectorAll('input[type="checkbox"]:checked')].map(input => Number(input.value));
  const feedback = el('cohortFeedback');
  if (!cohort) { feedback.textContent = 'Choose PGP 1 or PGP 2.'; return; }
  if (cohort === 'PGP2' && !selected_course_ids.length) { feedback.textContent = 'Select at least one PGP 2 subject.'; return; }
  el('cohortSaveBtn').disabled = true;
  try {
    await api('/api/cohort-settings', { method: 'PUT', body: JSON.stringify({ cohort, selected_course_ids }) });
    window.COHORT_SETUP_COMPLETE = true;
    el('currentCohortLabel').textContent = cohort === 'PGP2' ? 'PGP 2' : 'PGP 1';
    el('cohortSettingsOverlay').classList.remove('show');
    document.body.style.overflow = '';
    window.location.reload();
  } catch (error) { feedback.textContent = error.message || 'Could not save preferences.'; }
  finally { el('cohortSaveBtn').disabled = false; }
}
document.addEventListener('change', event => {
  if (event.target.name === 'pgpCohort') el('cohortSubjects').style.display = event.target.value === 'PGP2' ? '' : 'none';
});
// ─── SIDEBAR ─────────────────────────────────────────────────────────────────
function openSidebar() {
  el('sidebar').classList.add('open');
  el('sidebarOverlay').classList.add('show');
  document.body.style.overflow = 'hidden';
}
function closeSidebar() {
  el('sidebar').classList.remove('open');
  el('sidebarOverlay').classList.remove('show');
  document.body.style.overflow = '';
}

// ─── VIEW SWITCHING ───────────────────────────────────────────────────────────
const VIEW_TITLES = {
  today: "Today's Schedule",
  week: 'Weekly View',
  calendar: 'Calendar',
  courses: 'Courses',
  notifications: 'Notifications',
};

function showView(name) {
  state.currentView = name;

  // Update views
  document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
  const target = el(`view${capitalize(name)}`);
  if (target) target.classList.add('active');

  // Update nav items
  ['today', 'week', 'calendar', 'courses', 'notifications'].forEach(v => {
    el(`nav${capitalize(v)}`)?.classList.toggle('active', v === name);
    el(`bnav${capitalize(v)}`)?.classList.toggle('active', v === name);
  });

  el('topbarTitle').textContent = VIEW_TITLES[name] || name;
  closeSidebar();

  // Lazy-load each view
  if (name === 'today') loadDay(state.todayOffset);
  if (name === 'week') loadWeek();
  if (name === 'calendar') renderCalendar();
  if (name === 'courses') loadCourses();
  if (name === 'notifications') initNotifications();
}

function capitalize(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

// ─── DATE BADGE ──────────────────────────────────────────────────────────────
function updateDateBadge() {
  const now = new Date();
  el('dateBadge').textContent = now.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
}

// ─── SESSION CACHE (prefetch entire term) ─────────────────────────────────────

async function ensureSessionsLoaded({ forceRefresh = false } = {}) {
  const now = Date.now();
  const cacheOk = state.sessionsCachedAt && (now - state.sessionsCachedAt) < SESSIONS_TTL_MS;
  if (!forceRefresh && cacheOk && Object.keys(state.allSessions).length > 0) return;

  if (state.prefetchPromise) { await state.prefetchPromise; return; }

  state.prefetchPromise = (async () => {
    try {
      const sessions = await api('/api/sessions?start=2026-07-01&end=2026-12-31');
      state.allSessions = {};
      sessions.forEach(s => {
        if (!state.allSessions[s.date]) state.allSessions[s.date] = [];
        state.allSessions[s.date].push(s);
      });
      state.sessionsCachedAt = Date.now();
    } finally {
      state.prefetchPromise = null;
    }
  })();

  await state.prefetchPromise;
}

/**
 * Stage 2 of the waterfall: load this week's sessions from the dedicated
 * /api/sessions/week endpoint (small payload, ~100 ms).  Merges the result
 * into state.allSessions so that the Week view renders immediately on first
 * switch.  Then hands off to the full-term prefetch (Stage 3).
 */
async function loadWeekCache() {
  try {
    const data = await api('/api/sessions/week');
    const sessions = data.sessions || [];
    sessions.forEach(s => {
      if (!state.allSessions[s.date]) state.allSessions[s.date] = [];
      // Avoid duplicates if full cache already arrived
      if (!state.allSessions[s.date].find(x => x.id === s.id)) {
        state.allSessions[s.date].push(s);
      }
    });
    state.weekCachedAt = Date.now();
    // If Week view is already visible, re-paint it with the fresh data
    if (state.currentView === 'week') loadWeek();
  } catch (e) {
    // Non-fatal — full-term prefetch will cover this
  }
  // Stage 3 — full-term in background
  prefetchSessionsInBackground();
}

/**
 * Fire-and-forget prefetch. Runs entirely in background — never blocks a view.
 * After the data lands, if Calendar is active re-paint it, so the user sees
 * dots appear without having clicked away and back.
 */
function prefetchSessionsInBackground({ forceRefresh = false } = {}) {
  const p = forceRefresh
    ? ensureSessionsLoaded({ forceRefresh: true })
    : ensureSessionsLoaded();

  p.then(() => {
    // If calendar is visible and was painted with stale/empty cache, repaint it
    if (state.currentView === 'calendar') {
      _paintCalendar(new Date());
    }
  }).catch(() => {});
}

function getCachedSessions(dateStr) { return state.allSessions[dateStr] || []; }

function refreshSessionsInBackground() {
  prefetchSessionsInBackground({ forceRefresh: true });
}

async function ensureCoursesLoaded({ forceRefresh = false } = {}) {
  const now = Date.now();
  const cacheOk = state.coursesCachedAt && (now - state.coursesCachedAt) < COURSES_TTL_MS;
  if (!forceRefresh && cacheOk && state.courses.length > 0) return;
  const courses = await api('/api/courses');
  state.courses = courses;
  state.coursesCachedAt = Date.now();
}

async function loadReminders({ forceRefresh = false } = {}) {
  if (state.remindersLoadedAt && !forceRefresh) return state.reminders;
  state.reminders = await api('/api/reminders');
  state.remindersLoadedAt = Date.now();
  if (state.currentView === 'today') loadToday();
  if (state.currentView === 'week') loadWeek();
  if (state.currentView === 'calendar') _paintCalendar(new Date());
  return state.reminders;
}

function reminderTileHtml(reminder, placement = 'target', compact = false) {
  const courseColor = '#f59e0b';
  const fallback = reminder.class_title || reminder.course?.short_name || reminder.course?.name || '';
  const titleDetail = reminder.remarks || fallback;
  const title = titleDetail ? `${reminder.reminder_type} - ${titleDetail}` : reminder.reminder_type;
  const courseContext = reminder.course
    ? `<div class="reminder-course-context">${escHtml(reminder.course.short_name || reminder.course.name)}</div>`
    : '';
  const timing = reminder.time ? formatTime(reminder.time) : '';
  const when = placement === 'previous' ? `Tomorrow${timing ? ` · ${timing}` : ''}` : (timing || 'Reminder');
  const visibility = reminder.is_public ? '<span class="reminder-public-badge">Public</span>' : '';
  const owner = reminder.is_public && reminder.username ? `<span>${escHtml(reminder.username)}</span>` : '';
  const actions = reminder.can_manage ? `<div class="reminder-actions"><button type="button" onclick="editReminder(${reminder.id},event)">Edit</button><button type="button" onclick="deleteReminder(${reminder.id},event)">Delete</button></div>` : '';
  if (compact) return `
    <div class="week-session-item reminder-week-item ${placement === 'previous' ? 'reminder-preview' : ''}" style="--reminder-color:${courseColor}">
      <div class="week-session-time">${escHtml(when)} ${visibility}</div>
      <div class="week-session-subject">${escHtml(title)}</div>
      ${courseContext}
      ${owner ? `<div class="reminder-week-owner">${owner}</div>` : ''}
      ${actions}
    </div>`;
  return `
    <div class="session-card reminder-session-card ${placement === 'previous' ? 'reminder-preview' : ''}" style="--reminder-color:${courseColor}">
      <div class="session-time-col"><div class="session-time-slot">${escHtml(when)}</div></div>
      <div class="session-body">
        <div class="session-subject">${escHtml(title)}</div>
        <div class="session-meta"><span class="reminder-type-badge">${escHtml(reminder.reminder_type)}</span>${visibility}${owner}</div>
        ${courseContext}
        ${actions}
      </div>
    </div>`;
}

// ─── TODAY / DAY NAVIGATION ───────────────────────────────────────────────────

/**
 * Central entry-point for the Today view.  offset=0 → real today,
 * offset=+1 → tomorrow, offset=-1 → yesterday, etc.
 */
async function loadDay(offset = 0) {
  state.todayOffset = offset;
  const baseDate = new Date();
  const targetDate = addDays(baseDate, offset);
  const dateStr = fmt(targetDate);
  state.today = fmt(baseDate); // always keep today's real date

  // ── Update hero header ─────────────────────────────────────────────────────
  el('todayWeekday').textContent = targetDate.toLocaleDateString('en-IN', { weekday: 'long' });
  el('todayFullDate').textContent = targetDate.toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' });

  // ── Show / hide Back-to-Today pill ────────────────────────────────────────
  const pill = el('backToTodayBtn');
  if (pill) pill.style.display = offset !== 0 ? 'flex' : 'none';

  // ── Hide next-class banner when not viewing today ──────────────────────────
  if (offset !== 0) el('nextClassBanner').style.display = 'none';

  // ── Animate slide direction ────────────────────────────────────────────────
  const list = el('todaySessions');
  if (list && offset !== 0) {
    list.classList.remove('slide-in-left', 'slide-in-right');
    void list.offsetWidth; // reflow
    list.classList.add(offset > 0 ? 'slide-in-right' : 'slide-in-left');
  }

  // ── Render from cache if warm ──────────────────────────────────────────────
  const cached = state.allSessions[dateStr];
  if (cached !== undefined || state.sessionsCachedAt) {
    // Full cache warm — use it even for past/future days
    renderTodaySessions(cached || [], targetDate);
    return;
  }

  // ── Cache cold: use fast /api/today for offset=0, or /api/sessions for others
  try {
    let sessions;
    if (offset === 0) {
      const data = await api('/api/today');
      sessions = data.sessions;
    } else {
      sessions = await api(`/api/sessions?start=${dateStr}&end=${dateStr}`);
    }
    renderTodaySessions(sessions, targetDate);
  } catch (err) {
    el('todaySessions').innerHTML = `<div class="empty-state"><span class="empty-icon">⚠️</span><div class="empty-title">Failed to load</div><div class="empty-desc">${err.message}</div></div>`;
  }
}

/** Exposed global — called by Prev/Next buttons and swipe handler */
function changeDay(dir) {
  loadDay(state.todayOffset + dir);
}

/** Called by the Back-to-Today pill */
function jumpToToday() {
  loadDay(0);
}

// Keep loadToday() as a thin alias so existing call-sites (sync-watch, etc.) still work
function loadToday() { loadDay(state.todayOffset); }

function renderTodaySessions(sessions, now) {
  sessions = [...sessions].sort((a, b) => sessionStartMinutes(a) - sessionStartMinutes(b));
  const shownDate = fmt(now);
  const tomorrowStr = fmt(addDays(toLocalDate(shownDate), 1));
  const dayReminders = state.reminders.filter(r => r.date === shownDate);
  const previousDayReminders = state.reminders.filter(r => r.date === tomorrowStr);
  const reminderCards = dayReminders.map(r => reminderTileHtml(r)).join('') + previousDayReminders.map(r => reminderTileHtml(r, 'previous')).join('');
  const countEl = el('classCount');
  const realSessions = sessions.filter(s => !s.is_special);
  countEl.textContent = realSessions.length;

  if (sessions.length === 0 && !reminderCards) {
    el('todaySessions').innerHTML = `
      <div class="empty-state">
        <span class="empty-icon">🎉</span>
        <div class="empty-title">No classes today!</div>
        <div class="empty-desc">Enjoy your free day.</div>
      </div>`;
    el('nextClassBanner').style.display = 'none';
    return;
  }

  // ── Next-class banner: only relevant when viewing actual today ────────────
  let nextSession = null;
  let currentSession = null;

  if (state.todayOffset !== 0) {
    el('nextClassBanner').style.display = 'none';
    // Still render session cards below — skip banner logic entirely
  } else {
  // Determine next/current class
  const nowMins = now.getHours() * 60 + now.getMinutes();

  sessions.forEach(s => {
    const st = sessionTimes(s);
    if (!st) return;
    const [sh, sm] = st.start.split(':').map(Number);
    const [eh, em] = st.end.split(':').map(Number);
    const startMins = sh * 60 + sm;
    const endMins = eh * 60 + em;

    if (nowMins >= startMins && nowMins < endMins) {
      currentSession = s;
    } else if (nowMins < startMins && !nextSession) {
      nextSession = s;
    }
  });

  // Show next class banner
  if (nextSession || currentSession) {
    const banner = el('nextClassBanner');
    banner.style.display = 'flex';
    if (currentSession) {
      el('nextClassTimer').textContent = 'IN PROGRESS';
      el('nextClassSubject').textContent = currentSession.subject_raw || 'Class ongoing';
      banner.style.background = 'linear-gradient(135deg, rgba(16,185,129,0.15), rgba(59,130,246,0.08))';
    } else {
      // Count down
      updateCountdown(nextSession, now);
    }
  } else {
    el('nextClassBanner').style.display = 'none';
  }
  } // close outer else (offset === 0 banner block)

  // Render session cards
  el('todaySessions').innerHTML = dayReminders.map(r => reminderTileHtml(r)).join('') + sessions.map(s => {
    const st = sessionTimes(s);
    let stateClass = 'upcoming';
    let statusTag = '';

    if (state.todayOffset < 0) {
      // Viewing a past day — all sessions are done
      stateClass = 'past';
    } else if (state.todayOffset > 0) {
      // Viewing a future day — all sessions are upcoming, no Now/Next tags
      stateClass = 'upcoming';
    } else {
      // Viewing today — use live time-of-day logic
      const nowMins2 = now.getHours() * 60 + now.getMinutes();
      stateClass = 'past';
      if (s.slot && st.start) {
        const [sh, sm] = st.start.split(':').map(Number);
        const [eh, em] = st.end.split(':').map(Number);
        const startM = sh * 60 + sm;
        const endM = eh * 60 + em;
        if (nowMins2 >= startM && nowMins2 < endM) {
          stateClass = 'current';
          statusTag = '<span class="session-status-tag status-now">Now</span>';
        } else if (nowMins2 < startM) {
          stateClass = 'upcoming';
          if (s === nextSession) statusTag = '<span class="session-status-tag status-next">Next</span>';
        }
      }
    }
    if (s.is_special) stateClass += ' special';

    const color = s.course?.color || '#6366f1';
    const faculty = s.course?.faculty || '';
    const credits = s.course?.credits ? `${s.course.credits} cr` : '';
    const area = s.course?.area || '';
    const courseObj = s.course || (state.courses && s.subject_raw ? state.courses.find(c => c.short_name && s.subject_raw.toUpperCase().includes(c.short_name.toUpperCase())) : null);
    const courseId = courseObj ? courseObj.id : null;
    const canTakeNotes = !s.is_special && (state.todayOffset < 0 || (state.todayOffset === 0 && stateClass !== 'upcoming'));
    const notesInfo = JSON.stringify({date: s.date, slot: s.slot, start_time: s.start_time, end_time: s.end_time, is_off_slot: s.is_off_slot, subject_raw: s.subject_raw, course: courseObj}).replace(/"/g, '&quot;');

    return `
      <div class="session-card ${stateClass}${s.is_off_slot ? ' off-slot-session' : ''}" style="--course-color: ${color}">
        <div class="session-time-col">
          <div class="session-time-slot">${sessionTimeRange(s)}</div>
        </div>
        <div class="session-body">
          <div class="session-subject">${escHtml(s.subject_raw || 'Class')}</div>
          <div class="session-meta">
            ${s.course ? `<span class="session-badge" style="background:${color}22;color:${color};border-color:${color}44">${escHtml(s.course.short_name)}</span>` : ''}
            ${s.is_special ? '<span class="session-badge special-badge">Special</span>' : ''}
            ${s.is_off_slot ? '<span class="session-badge off-slot-badge">Off-slot</span>' : ''}
            ${credits ? `<span class="session-badge" style="background:none">${credits}</span>` : ''}
            ${area ? `<span class="session-badge" style="background:none">${area}</span>` : ''}
            ${statusTag}
          </div>
          ${faculty ? `<div class="session-faculty">👤 ${escHtml(truncate(faculty, 60))}</div>` : ''}
          ${(courseId || canTakeNotes) ? `
            <div class="session-card-actions">
              ${courseId ? `<button type="button" class="btn-course-classes" onclick="openCourseClassesModal(${courseId})" style="--btn-color:${color}">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/><path d="M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01"/></svg>
                <span>View Course Classes</span>
              </button>` : ''}
              ${canTakeNotes ? `<button type="button" class="btn-course-notes" onclick="openClassNotesModal(${s.id}, ${notesInfo})" style="--btn-color:${color}"><span>Take Notes</span></button>` : ''}
            </div>` : ''}
        </div>
      </div>`;
  }).join('') + previousDayReminders.map(r => reminderTileHtml(r, 'previous')).join('');
}

function updateCountdown(session, now) {
  const st = sessionTimes(session);
  if (!st) return;
  const [sh, sm] = st.start.split(':').map(Number);
  const targetMins = sh * 60 + sm;
  const nowMins = now.getHours() * 60 + now.getMinutes();
  const diffMins = targetMins - nowMins;
  const h = Math.floor(diffMins / 60);
  const m = diffMins % 60;
  el('nextClassTimer').textContent = h > 0 ? `${h}h ${m}m` : `${m} min`;
  el('nextClassSubject').textContent = session.subject_raw || 'Next class';
}

function formatTime(t) {
  if (!t) return '';
  const [h, m] = t.split(':').map(Number);
  const ampm = h < 12 ? 'AM' : 'PM';
  const h12 = h % 12 || 12;
  return `${h12}:${String(m).padStart(2, '0')} ${ampm}`;
}

function escHtml(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function truncate(s, n) { return s.length > n ? s.slice(0, n) + '…' : s; }

// ─── WEEK VIEW ────────────────────────────────────────────────────────────────
let weekOffset = 0;

async function loadWeek() {
  // Monday-based week
  const today = new Date();
  const mon = new Date(today);
  const dayOfWeek = today.getDay();
  mon.setDate(today.getDate() - (dayOfWeek === 0 ? 6 : dayOfWeek - 1) + weekOffset * 7);
  const sun = addDays(mon, 6);

  el('weekLabel').textContent = `${fmtShort(mon)} – ${fmtShort(sun)}`;

  // Render from cache immediately (even if partially warm)
  const days = [];
  for (let i = 0; i <= 6; i++) days.push(addDays(mon, i));

  if (state.sessionsCachedAt) {
    // Cache exists — paint instantly
    const weekSessions = days.flatMap(d => state.allSessions[fmt(d)] || []);
    renderWeek(weekSessions, mon, sun, today);
    return;
  }

  // Cache is cold — wait for the background prefetch (already in flight from DOMContentLoaded)
  try {
    await ensureSessionsLoaded();
    const weekSessions = days.flatMap(d => state.allSessions[fmt(d)] || []);
    renderWeek(weekSessions, mon, sun, today);
  } catch (err) {
    el('weekGrid').innerHTML = `<div class="empty-state"><div class="empty-title">Failed to load</div></div>`;
  }
}

function fmtShort(d) {
  return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
}

function renderWeek(sessions, mon, sun, today) {
  // Group by date
  const byDate = {};
  sessions.forEach(s => {
    if (!byDate[s.date]) byDate[s.date] = [];
    byDate[s.date].push(s);
  });

  const days = [];
  for (let i = 0; i <= 6; i++) {
    days.push(addDays(mon, i));
  }

  el('weekGrid').innerHTML = days.map(d => {
    const dateStr = fmt(d);
    const daySessions = byDate[dateStr] || [];
    const isToday = dateStr === fmt(today);

    const dayReminders = state.reminders.filter(r => r.date === dateStr);
    const previousReminders = state.reminders.filter(r => r.date === fmt(addDays(d, 1)));
    const sessionsHtml = (daySessions.length === 0 && dayReminders.length === 0 && previousReminders.length === 0
      ? '<div class="week-no-class">No classes</div>' : '')
      + dayReminders.map(r => reminderTileHtml(r, 'target', true)).join('')
      + [...daySessions].sort((a, b) => sessionStartMinutes(a) - sessionStartMinutes(b)).map(s => {
          const st = sessionTimes(s);
          const color = s.course?.color || '#6366f1';
          return `
            <div class="week-session-item${s.is_off_slot ? ' off-slot-session' : ''}" style="--course-color:${color}">
              <div class="week-session-time">${sessionTimeRange(s)}</div>
              <div class="week-session-subject">${escHtml(s.subject_raw || 'Class')}${s.is_off_slot ? '<span class="off-slot-mark">Off-slot</span>' : ''}</div>
            </div>`;
        }).join('')
      + previousReminders.map(r => reminderTileHtml(r, 'previous', true)).join('');

    return `
      <div class="week-day-card ${isToday ? 'week-day-today' : ''}">
        <div class="week-day-header">
          <div class="week-day-name">${d.toLocaleDateString('en-IN', { weekday: 'short' })}, ${d.getDate()}</div>
          ${isToday ? '<span class="week-day-badge">Today</span>' : `<span style="font-size:12px;color:var(--text-2)">${d.toLocaleDateString('en-IN', { month: 'short' })}</span>`}
        </div>
        <div class="week-sessions">${sessionsHtml}</div>
      </div>`;
  }).join('');
}

function changeWeek(dir) {
  weekOffset += dir;
  loadWeek();
}

// ─── CALENDAR VIEW ─────────────────────────────────────────────────────────────────
function renderCalendar() {
  const today = new Date();
  if (state.calYear === null) {
    state.calYear = today.getFullYear();
    state.calMonth = today.getMonth();
  }

  // Paint immediately from whatever is in cache (may be empty dots if still loading)
  _paintCalendar(today);

  // If the big prefetch hasn't completed yet, show a subtle loading indicator
  // and re-paint the moment data arrives — no user action required
  if (state.prefetchPromise) {
    _showCalendarLoadingHint(true);
    state.prefetchPromise.then(() => {
      _showCalendarLoadingHint(false);
      _paintCalendar(new Date());
    }).catch(() => {
      _showCalendarLoadingHint(false);
    });
  }
}

function _showCalendarLoadingHint(show) {
  let hint = el('calLoadingHint');
  if (!hint) {
    hint = document.createElement('div');
    hint.id = 'calLoadingHint';
    hint.style.cssText = [
      'text-align:center',
      'font-size:12px',
      'color:var(--text-3, #888)',
      'padding:6px 0 2px',
      'display:flex',
      'align-items:center',
      'justify-content:center',
      'gap:6px',
      'transition:opacity 0.3s',
    ].join(';');
    hint.innerHTML = `<span class="cal-spinner"></span><span>Loading calendar…</span>`;
    // Insert before the grid
    const grid = el('calendarGrid');
    grid?.parentNode?.insertBefore(hint, grid);
  }
  hint.style.opacity = show ? '1' : '0';
  setTimeout(() => { if (!show && hint) hint.remove(); }, show ? 0 : 350);
}

function _paintCalendar(today) {
  const monthName = new Date(state.calYear, state.calMonth).toLocaleDateString('en-IN', { month: 'long', year: 'numeric' });
  el('calMonthLabel').textContent = monthName;

  const firstDay = new Date(state.calYear, state.calMonth, 1);
  const lastDay = new Date(state.calYear, state.calMonth + 1, 0);
  let startPad = (firstDay.getDay() + 6) % 7;

  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  let html = `
    <div class="cal-weekdays">
      ${days.map(d => `<div class="cal-weekday">${d}</div>`).join('')}
    </div>
    <div class="cal-days">`;

  for (let i = 0; i < startPad; i++) html += '<div class="cal-day empty"></div>';

  for (let d = 1; d <= lastDay.getDate(); d++) {
    const date = new Date(state.calYear, state.calMonth, d);
    const dateStr = fmt(date);
    const isToday = dateStr === fmt(today);
    const sessions = state.allSessions[dateStr] || [];
    const reminders = state.reminders.filter(r => r.date === dateStr || r.date === fmt(addDays(date, 1)));
    const dots = reminders.slice(0, 4).map(() => '<div class="cal-dot reminder-cal-dot"></div>').join('') + sessions.slice(0, Math.max(0, 4 - reminders.length)).map(s => {
      const color = s.course?.color || (s.is_special ? '#f59e0b' : '#6366f1');
      return `<div class="cal-dot" style="background:${color}"></div>`;
    }).join('');
    html += `
      <div class="cal-day${isToday ? ' today' : ''}${sessions.length > 0 || reminders.length > 0 ? ' has-class' : ''}" onclick="showCalDay('${dateStr}')">
        <div class="cal-day-num">${d}</div>
        ${dots ? `<div class="cal-dots">${dots}</div>` : ''}
      </div>`;
  }
  html += '</div>';
  el('calendarGrid').innerHTML = html;
}

function showCalDay(dateStr) {
  const sessions = state.allSessions[dateStr] || [];
  const dayReminders = state.reminders.filter(r => r.date === dateStr);
  const previousReminders = state.reminders.filter(r => r.date === fmt(addDays(toLocalDate(dateStr), 1)));
  const d = toLocalDate(dateStr);
  el('calDetailDate').textContent = d.toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long' });
  if (sessions.length === 0 && dayReminders.length === 0 && previousReminders.length === 0) {
    el('calDetailSessions').innerHTML = '<div class="empty-state" style="padding:20px"><div class="empty-desc">No sessions on this day.</div></div>';
  } else {
    el('calDetailSessions').innerHTML = dayReminders.map(r => reminderTileHtml(r, 'target', true)).join('') + [...sessions].sort((a, b) => sessionStartMinutes(a) - sessionStartMinutes(b)).map(s => {
      const st = sessionTimes(s);
      const color = s.course?.color || '#6366f1';
      return `
        <div class="week-session-item${s.is_off_slot ? ' off-slot-session' : ''}" style="--course-color:${color}">
          <div class="week-session-time">${sessionTimeRange(s)}</div>
          <div class="week-session-subject">${escHtml(s.subject_raw || 'Class')}${s.is_off_slot ? '<span class="off-slot-mark">Off-slot</span>' : ''}</div>
        </div>`;
    }).join('') + previousReminders.map(r => reminderTileHtml(r, 'previous', true)).join('');
  }
  el('calDetail').style.display = 'block';
  el('calDetail').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function closeCalDetail() { el('calDetail').style.display = 'none'; }

function changeMonth(dir) {
  state.calMonth += dir;
  if (state.calMonth > 11) { state.calMonth = 0; state.calYear++; }
  if (state.calMonth < 0) { state.calMonth = 11; state.calYear--; }
  el('calDetail').style.display = 'none';
  // Paint instantly from cache — no network call
  _paintCalendar(new Date());
}

// ─── COURSES VIEW ───────────────────────────────────────────────────────────────
async function loadCourses() {
  if (state.courses.length > 0) {
    renderCourses(state.courses);
    const now = Date.now();
    if (!state.coursesCachedAt || (now - state.coursesCachedAt) > COURSES_TTL_MS) {
      ensureCoursesLoaded({ forceRefresh: true }).then(() => renderCourses(state.courses)).catch(() => {});
    }
    return;
  }
  try {
    await ensureCoursesLoaded();
    renderCourses(state.courses);
  } catch (err) {
    el('coursesGrid').innerHTML = `<div class="empty-state"><div class="empty-title">Failed to load</div></div>`;
  }
}

function renderCourses(courses) {
  if (courses.length === 0) {
    el('coursesGrid').innerHTML = `<div class="empty-state"><span class="empty-icon">📚</span><div class="empty-title">No courses</div></div>`;
    return;
  }

  const term2 = courses.filter(c => c.code && c.code.startsWith('MBA-BA2'));
  const term1 = courses.filter(c => !c.code || !c.code.startsWith('MBA-BA2'));

  function buildCards(list) {
    return list.map(c => {
      const hasLink = c.course_link && c.course_link.trim() !== '';
      const safeLink = hasLink ? escHtml(c.course_link) : '';
      return `
        <div class="course-card" style="--course-color:${c.color}">
          <div class="course-abbr">${escHtml(c.short_name || c.code)}</div>
          <div class="course-name">${escHtml(c.name)}</div>
          <div class="course-meta">
            <span class="course-tag">${c.credits} cr</span>
            ${c.area ? `<span class="course-tag">${escHtml(c.area)}</span>` : ''}
            <span class="course-tag">${escHtml(c.code)}</span>
          </div>
          ${c.faculty ? `<div class="course-faculty">👤 ${escHtml(c.faculty)}</div>` : ''}
          <div class="course-card-actions">
            <button type="button" class="btn-course-classes" onclick="openCourseClassesModal(${c.id})" style="--btn-color:${c.color}">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/><path d="M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01"/></svg>
              <span>View Course Classes</span>
            </button>
            <button type="button" class="btn-course-notes" onclick="openCourseNotesModal(${c.id})" style="--btn-color:${c.color}">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 20h9M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
              <span>View Notes</span>
            </button>
            ${hasLink ? `
            <a class="btn-course-page" href="${safeLink}" target="_blank" rel="noopener">
              <span>Course Page</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6M15 3h6v6M10 14L21 3"/></svg>
            </a>` : ''}
          </div>
        </div>`;
    }).join('');
  }

  const isPgp2List = courses.some(c => c.cohort === 'PGP2') && !courses.some(c => c.cohort === 'PGP1');
  if (isPgp2List) {
    el('coursesGrid').innerHTML = buildCards(courses);
    el('term1Section').style.display = 'none';
    return;
  }

  // Render Term II (always visible)
  el('coursesGrid').innerHTML = term2.length > 0
    ? buildCards(term2)
    : `<div class="empty-state"><span class="empty-icon">📚</span><div class="empty-title">No Term II courses yet</div></div>`;

  // Render Term I (hidden behind toggle)
  if (term1.length > 0) {
    el('term1Grid').innerHTML = buildCards(term1);
    el('term1Section').style.display = '';
  } else {
    el('term1Section').style.display = 'none';
  }
}

function toggleTerm1() {
  const grid = el('term1Grid');
  const icon = el('term1Icon');
  const btn  = el('term1Toggle');
  const open = grid.style.display !== 'none';
  if (open) {
    grid.style.display = 'none';
    icon.textContent = '▶';
    btn.querySelector('span:last-child').textContent = 'Show Term I Resources';
  } else {
    grid.style.display = '';
    icon.textContent = '▼';
    btn.querySelector('span:last-child').textContent = 'Hide Term I Resources';
  }
}



// ─── NOTIFICATIONS ────────────────────────────────────────────────────────────
async function initNotifications() {
  const dotEl = el('notifDot');
  const statusEl = el('notifStatus');
  const enableBtn = el('notifEnableBtn');
  const settingsCard = el('notifSettings');
  const infoBox = el('notifInfoBox');

  if (!('Notification' in window)) {
    dotEl.className = 'notif-status-dot denied';
    statusEl.textContent = 'Notifications not supported in this browser.';
    return;
  }

  const perm = Notification.permission;

  if (perm === 'granted') {
    dotEl.className = 'notif-status-dot granted';
    statusEl.textContent = 'Notifications are enabled.';
    settingsCard.style.display = 'block';
    enableBtn.style.display = 'none';
    // Load saved settings
    loadNotifSettings();
    // Start local scheduler
    scheduleLocalNotifications();
  } else if (perm === 'denied') {
    dotEl.className = 'notif-status-dot denied';
    statusEl.textContent = 'Notifications blocked. Enable them in browser settings.';
    infoBox.style.display = 'flex';
    el('notifInfoText').textContent = 'To enable: click the lock/info icon in the address bar and allow notifications.';
  } else {
    dotEl.className = 'notif-status-dot default';
    statusEl.textContent = 'Notifications not yet enabled.';
    enableBtn.style.display = 'block';
  }
}

function urlBase64ToUint8Array(base64String) {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

async function getBrowserPushSubscription() {
  if (!('serviceWorker' in navigator) || !('PushManager' in window)) return null;
  try {
    const reg = await navigator.serviceWorker.ready;
    const { publicKey } = await api('/api/notifications/vapid-public-key');
    if (!publicKey) return null;

    let sub = await reg.pushManager.getSubscription();
    // If an existing subscription exists, renew it with the current VAPID key
    if (sub) {
      try {
        await sub.unsubscribe();
      } catch (e) {}
    }

    sub = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(publicKey)
    });
    return sub ? sub.toJSON() : null;
  } catch (err) {
    console.warn('[Push] Subscription failed:', err);
    return null;
  }
}

async function requestNotifPermission() {
  const perm = await Notification.requestPermission();
  initNotifications();
  if (perm === 'granted') {
    showToast('Notifications enabled!', 'success');
    await saveNotifSettings();
  }
}

async function loadNotifSettings() {
  try {
    const s = await api('/api/notifications/settings');
    el('toggleBeforeClass').checked = s.notify_before_class;
    el('minutesBefore').value = s.notify_minutes_before;
    el('toggleMorning').checked = s.notify_morning;
    el('morningTime').value = s.morning_time;
  } catch (e) { }
}

async function saveNotifSettings() {
  if (Notification.permission !== 'granted') return;
  try {
    const pushSub = await getBrowserPushSubscription();
    await api('/api/notifications/subscribe', {
      method: 'POST',
      body: JSON.stringify({
        subscription: pushSub,
        notify_before_class: el('toggleBeforeClass').checked,
        notify_minutes_before: parseInt(el('minutesBefore').value),
        notify_morning: el('toggleMorning').checked,
        morning_time: el('morningTime').value,
      })
    });
    showToast('Settings saved & Push notifications active!', 'success');
    scheduleLocalNotifications();
  } catch (e) {
    showToast('Failed to save settings', 'error');
  }
}

// ─── RING ALERT (Web Audio API synthesised bell) ─────────────────────────────
function playRingAlert() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();

    function _play() {
      function ring(freq, startTime, duration, gain) {
        const osc = ctx.createOscillator();
        const env = ctx.createGain();
        osc.connect(env);
        env.connect(ctx.destination);
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, startTime);
        env.gain.setValueAtTime(gain, startTime);
        env.gain.exponentialRampToValueAtTime(0.001, startTime + duration);
        osc.start(startTime);
        osc.stop(startTime + duration);
      }

      // Three-ding pattern: ding … ding … ding
      const t = ctx.currentTime;
      [0, 0.55, 1.1].forEach(offset => {
        ring(880,  t + offset, 1.2, 0.5);   // fundamental A5
        ring(1760, t + offset, 0.6, 0.15);  // 2nd harmonic
        ring(2640, t + offset, 0.4, 0.07);  // 3rd harmonic
      });

      // Auto-close context after sound finishes
      setTimeout(() => ctx.close(), 3000);
    }

    // Resume suspended AudioContext (browser suspends it when tab is in background)
    if (ctx.state === 'suspended') {
      ctx.resume().then(_play);
    } else {
      _play();
    }
  } catch (e) {
    // Web Audio not available — silently skip
  }
}

// Listen for ring requests from the Service Worker (push notifications)
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.addEventListener('message', event => {
    if (event.data && event.data.type === 'PLAY_RING') {
      playRingAlert();
    }
  });
}

// Local notification scheduler (runs in-browser tab)
function scheduleLocalNotifications() {
  clearTimeout(state.notifTimer);

  if (Notification.permission !== 'granted') return;

  const notifyBefore = el('toggleBeforeClass')?.checked ?? true;
  const minsBefore = parseInt(el('minutesBefore')?.value ?? 15);
  const morningEnabled = el('toggleMorning')?.checked ?? true;
  const morningTime = el('morningTime')?.value ?? '07:00';

  const now = new Date();
  const todayStr = fmt(now);

  // Check morning notification — only schedule if not yet sent today
  if (morningEnabled) {
    const [mh, mm] = morningTime.split(':').map(Number);
    const morningMs = new Date(now.getFullYear(), now.getMonth(), now.getDate(), mh, mm, 0) - now;
    if (morningMs > 0 && morningMs < 24 * 60 * 60 * 1000 && state.morningSentDate !== todayStr) {
      setTimeout(() => sendMorningSummary(todayStr), morningMs);
    }
  }

  // Check class notifications — use cached data if available
  if (notifyBefore) {
    const todaySessions = getCachedSessions(todayStr);
    if (todaySessions.length > 0) {
      _scheduleClassNotifs(todaySessions, now, minsBefore);
    } else {
      api('/api/today').then(data => _scheduleClassNotifs(data.sessions, now, minsBefore)).catch(() => {});
    }
  }

  // Re-check in 1 hour
  state.notifTimer = setTimeout(scheduleLocalNotifications, 60 * 60 * 1000);
}

function _scheduleClassNotifs(sessions, now, minsBefore) {
  sessions.forEach(s => {
    if (s.is_special) return;
    const st = sessionTimes(s);
    if (!st) return;
    const [sh, sm] = st.start.split(':').map(Number);
    const classTime = new Date(now.getFullYear(), now.getMonth(), now.getDate(), sh, sm, 0);
    const alertTime = new Date(classTime.getTime() - minsBefore * 60 * 1000);
    const delay = alertTime - now;
    if (delay > 0 && delay < 8 * 60 * 60 * 1000) {
      setTimeout(() => {
        playRingAlert();
        new Notification('Class Starting Soon! 📚', {
          body: `${s.subject_raw} starts in ${minsBefore} minutes`,
          icon: '/static/icons/icon-192.png',
          badge: '/static/icons/badge.png',
          tag: `class-${s.id}`,
          silent: false,
        });
      }, delay);
    }
  });
}

async function sendMorningSummary(dateStr) {
  // Guard: only fire once per day per page session
  if (state.morningSentDate === dateStr) return;
  state.morningSentDate = dateStr;
  try {
    // Use cache if warm, otherwise fetch from API so we always have real data
    let sessions = getCachedSessions(dateStr);
    if (sessions.length === 0) {
      try {
        const data = await api('/api/today');
        sessions = data.sessions || [];
      } catch (e) { /* ignore network errors */ }
    }
    const classSessions = sessions.filter(s => !s.is_special);
    const count = classSessions.length;
    const body = count > 0
      ? `You have ${count} class${count > 1 ? 'es' : ''} today. First: ${classSessions[0]?.subject_raw}`
      : 'No classes today! Enjoy your day. 🎉';
    playRingAlert();
    new Notification('Good Morning! 🌅', {
      body,
      icon: '/static/icons/icon-192.png',
      tag: 'morning-summary',
    });
  } catch (e) { }
}

// ─── INIT ─────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  updateDateBadge();
  api('/api/cohort-settings').then(settings => {
    el('currentCohortLabel').textContent = settings.cohort === 'PGP2' ? 'PGP 2' : 'PGP 1';
    if (!settings.setup_complete) openCohortSettings();
  }).catch(() => {});

  // ── Shell-first / waterfall strategy ────────────────────────────────────────
  // Stage 1: Render Today instantly (uses /api/today if cache cold)
  showView('today');
  loadReminders().catch(() => {});

  // Stage 2 (next tick): load this week → Stage 3 (after week): full term.
  // This 3-stage pipeline means:
  //   • Today  — instant  (Stage 1)
  //   • Week   — ~100 ms later (Stage 2 week payload)
  //   • Calendar / all other dates — warm by the time the user navigates there
  setTimeout(() => {
    loadWeekCache();           // Stage 2 → fires Stage 3 internally
    ensureCoursesLoaded().catch(() => {});
  }, 0);

  // ── Swipe gesture on Today sessions list ─────────────────────────────────
  _initTodaySwipe();

  // 3. If notifications are already granted, silently re-register the push
  //    subscription with the server so the stored endpoint stays fresh after
  //    browser restarts (subscriptions can rotate). This is what makes
  //    server-side daily reminders work reliably.
  if ('Notification' in window && Notification.permission === 'granted') {
    setTimeout(async () => {
      try {
        const pushSub = await getBrowserPushSubscription();
        const s = await api('/api/notifications/settings');
        await api('/api/notifications/subscribe', {
          method: 'POST',
          body: JSON.stringify({
            subscription: pushSub,
            notify_before_class: s.notify_before_class,
            notify_minutes_before: s.notify_minutes_before,
            notify_morning: s.notify_morning,
            morning_time: s.morning_time,
          })
        });
        // Re-arm the local scheduler now that we have a fresh subscription
        scheduleLocalNotifications();
      } catch (e) {
        // Non-fatal — local notifications still work even if push re-reg fails
        scheduleLocalNotifications();
      }
    }, 2000); // wait 2 s so SW is ready
  }

  // Auto-refresh today view every 5 minutes (reads from cache if fresh)
  setInterval(() => {
    if (state.currentView === 'today') loadToday();
  }, 5 * 60 * 1000);

  // Silently refresh session cache every 5 minutes in the background
  setInterval(refreshSessionsInBackground, SESSIONS_TTL_MS);

  // Watch for timetable syncs — invalidate cache within ~1 min of any sync
  watchForTimetableSync();

  // Update date badge every minute
  setInterval(updateDateBadge, 60 * 1000);

  // Show one-time disclaimer on first visit (localStorage-gated, no DB)
  showDisclaimer();
  
  // Show day navigation feature tour
  showDayNavTour();
});

// ─── DAY NAV FEATURE TOUR ────────────────────────────────────────────────────
const DAY_NAV_TOUR_KEY = 'iim_day_nav_tour_ack';

function showDayNavTour() {
  if (!localStorage.getItem(DAY_NAV_TOUR_KEY)) {
    const el = document.getElementById('dayNavTour');
    if (el) el.style.display = 'flex';
  }
}

function dismissDayNavTour() {
  localStorage.setItem(DAY_NAV_TOUR_KEY, '1');
  const el = document.getElementById('dayNavTour');
  if (el) el.style.display = 'none';
}

// ─── SWIPE GESTURE (Today view) ───────────────────────────────────────────────
function _initTodaySwipe() {
  const container = el('viewToday');
  if (!container) return;
  let startX = 0, startY = 0;
  container.addEventListener('touchstart', e => {
    startX = e.touches[0].clientX;
    startY = e.touches[0].clientY;
  }, { passive: true });
  container.addEventListener('touchend', e => {
    const dx = e.changedTouches[0].clientX - startX;
    const dy = e.changedTouches[0].clientY - startY;
    // Only treat horizontal swipes (dx > 50 px, and more horizontal than vertical)
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) {
      changeDay(dx < 0 ? 1 : -1);
    }
  }, { passive: true });
}

// ─── ONE-TIME DISCLAIMER ─────────────────────────────────────────────────────
const DISCLAIMER_KEY = 'iim_disclaimer_ack';

function showDisclaimer() {
  if (localStorage.getItem(DISCLAIMER_KEY)) return; // already seen on this device
  // Small delay so the main UI renders first — less jarring
  setTimeout(() => {
    el('disclaimerBackdrop').classList.add('show');
    el('disclaimerSheet').classList.add('show');
    el('disclaimerGotIt').focus();
  }, 600);
}

function dismissDisclaimer() {
  el('disclaimerBackdrop').classList.remove('show');
  el('disclaimerSheet').classList.remove('show');
  localStorage.setItem(DISCLAIMER_KEY, '1');
}

// ─── SYNC WATCH ───────────────────────────────────────────────────────────────
const SIX_HOURS_MS = 6 * 60 * 60 * 1000;

/**
 * Poll /api/last-sync every 60 s (reactive) AND force a full refresh every
 * 6 hours regardless (proactive cadence).
 */
async function watchForTimetableSync() {
  const POLL_MS = 60 * 1000;
  state.lastForcedRefresh = Date.now();

  async function check() {
    try {
      const { last_sync } = await api('/api/last-sync');
      const now = Date.now();

      // ── Reactive: server has new data since our cache ──────────────────────
      if (last_sync) {
        const serverSyncMs = new Date(last_sync).getTime();
        if (state.sessionsCachedAt && serverSyncMs > state.sessionsCachedAt) {
          console.log('[Sync Watch] Timetable updated on server — refreshing...');
          await ensureSessionsLoaded({ forceRefresh: true });
          const v = state.currentView;
          if (v === 'today')    loadToday();
          if (v === 'week')     loadWeek();
          if (v === 'calendar') _paintCalendar(new Date());
          showToast('Timetable updated!', 'success');
          state.lastForcedRefresh = now;
          return;
        }
      }

      // ── Proactive: force a refresh every 6 hours ───────────────────────────
      if (now - state.lastForcedRefresh >= SIX_HOURS_MS) {
        console.log('[Sync Watch] 6-hour proactive refresh...');
        state.lastForcedRefresh = now;
        await ensureSessionsLoaded({ forceRefresh: true });
        const v = state.currentView;
        if (v === 'today')    loadToday();
        if (v === 'week')     loadWeek();
        if (v === 'calendar') _paintCalendar(new Date());
      }
    } catch (e) { /* network errors are non-fatal */ }
  }

  // Wait 30 s for initial load to complete, then check every minute
  setTimeout(() => { check(); setInterval(check, POLL_MS); }, 30 * 1000);
}

// ─── PROFILE DRAWER ───────────────────────────────────────────────────────────
async function openProfile() {
  try {
    const me = await api('/api/profile');
    el('profileAvatar').textContent = me.username[0].toUpperCase();
    el('profileName').textContent = me.username;
    el('profileRole').textContent = me.is_super_admin ? '★ Super Admin' : me.is_admin ? 'Administrator' : 'Student';
    el('profileEmail').value = me.email;

    const usernameGroup = el('profileUsernameGroup');
    const usernameLockedGroup = el('profileUsernameLockedGroup');
    if (me.is_super_admin) {
      // Hide the editable username field — super admin name is permanently 'admin'
      if (usernameGroup) usernameGroup.style.display = 'none';
      if (usernameLockedGroup) usernameLockedGroup.style.display = '';
    } else {
      if (usernameGroup) usernameGroup.style.display = '';
      if (usernameLockedGroup) usernameLockedGroup.style.display = 'none';
      el('profileUsername').value = me.username;
    }

    el('profileCurrentPwd').value = '';
    el('profileNewPwd').value = '';
    el('profileConfirmPwd').value = '';
  } catch (e) { /* silently ignore if profile fetch fails */ }
  el('profileOverlay').classList.add('show');
  el('profileDrawer').classList.add('open');
  closeSidebar();
}

function closeProfile() {
  el('profileOverlay').classList.remove('show');
  el('profileDrawer').classList.remove('open');
}

async function saveProfile() {
  const btn = el('profileSaveBtn');
  btn.disabled = true;
  try {
    const payload = { email: el('profileEmail').value.trim() };
    // Only send username if the field is visible (non-super-admin)
    const usernameGroup = el('profileUsernameGroup');
    if (!usernameGroup || usernameGroup.style.display !== 'none') {
      payload.username = el('profileUsername').value.trim();
    }
    const updated = await api('/api/profile', {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
    // Reflect new username in sidebar
    el('profileAvatar').textContent = updated.username[0].toUpperCase();
    el('profileName').textContent = updated.username;
    document.querySelector('.user-avatar')?.setAttribute('data-initial', updated.username[0].toUpperCase());
    document.querySelector('.user-name')?.textContent && (document.querySelector('.user-name').textContent = updated.username);
    showToast('Profile updated!', 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
  }
}

async function changeOwnPassword() {
  const currentPwd = el('profileCurrentPwd').value;
  const newPwd = el('profileNewPwd').value;
  const confirmPwd = el('profileConfirmPwd').value;
  if (!currentPwd) { showToast('Enter your current password', 'error'); return; }
  if (!newPwd || newPwd.length < 6) { showToast('New password must be at least 6 characters', 'error'); return; }
  if (newPwd !== confirmPwd) { showToast('Passwords do not match', 'error'); return; }
  const btn = el('profilePwdBtn');
  btn.disabled = true;
  try {
    await api('/api/profile/password', {
      method: 'PUT',
      body: JSON.stringify({ current_password: currentPwd, new_password: newPwd }),
    });
    el('profileCurrentPwd').value = '';
    el('profileNewPwd').value = '';
    el('profileConfirmPwd').value = '';
    showToast('Password updated!', 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
  }
}

function toggleProfilePwd(inputId, btn) {
  const inp = el(inputId);
  const show = inp.type === 'password';
  inp.type = show ? 'text' : 'password';
  btn.innerHTML = show
    ? `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>`
    : `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>`;
}

// ─── COURSE CLASSES MODAL FEATURE ─────────────────────────────────────────────
let currentModalFilter = 'all';
let currentModalSessions = [];
let currentModalCourse = null;

function renderCourseClassesLoading(course) {
  const overlay = el('courseClassesOverlay');
  if (!overlay) return;

  if (course) {
    const titleEl = el('ccModalTitle');
    const dotEl   = el('ccModalColorBar');
    const codeEl  = el('ccModalCode');
    const credEl  = el('ccModalCredits');
    const facEl   = el('ccModalFaculty');
    const areaEl  = el('ccModalArea');

    if (titleEl) titleEl.textContent = course.name;
    if (dotEl)   dotEl.style.background = course.color || 'var(--accent)';
    if (codeEl)  codeEl.textContent = course.short_name || course.code;
    if (credEl)  credEl.textContent = course.credits ? `${course.credits} Credits` : '';
    if (facEl)   facEl.textContent = course.faculty ? `👤 ${course.faculty}` : '';
    if (areaEl)  areaEl.textContent = course.area ? `· ${course.area}` : '';
  }

  const body = el('ccModalBody');
  if (body) {
    body.innerHTML = `
      <div class="cc-empty-state">
        <div class="cc-spinner"></div>
        <div class="cc-empty-title">Loading classes…</div>
        <div class="cc-empty-desc">Fetching full timetable schedule for this course.</div>
      </div>`;
  }
}

async function openCourseClassesModal(courseId) {
  const overlay = el('courseClassesOverlay');
  if (!overlay) return;

  overlay.classList.add('show');
  document.body.style.overflow = 'hidden';

  const targetId = Number(courseId);

  // Find course info
  let course = (state.courses || []).find(c => Number(c.id) === targetId || String(c.id) === String(courseId));

  // If courses list is empty or course not found, ensure courses loaded
  if (!course) {
    try {
      await ensureCoursesLoaded();
      course = (state.courses || []).find(c => Number(c.id) === targetId || String(c.id) === String(courseId));
    } catch (e) {}
  }

  // Show loading in body
  renderCourseClassesLoading(course);

  // Ensure full-term sessions are loaded
  if (!state.sessionsCachedAt || Object.keys(state.allSessions).length === 0) {
    try {
      await ensureSessionsLoaded();
    } catch (e) {}
  }

  // Double check if allSessions is still empty (e.g. if prefetch was interrupted)
  if (Object.keys(state.allSessions).length === 0) {
    try {
      const sessions = await api('/api/sessions?start=2026-07-01&end=2026-12-31');
      state.allSessions = {};
      sessions.forEach(s => {
        if (!state.allSessions[s.date]) state.allSessions[s.date] = [];
        state.allSessions[s.date].push(s);
      });
      state.sessionsCachedAt = Date.now();
    } catch (e) {}
  }

  // If still no course object, attempt search in loaded sessions
  if (!course) {
    for (const d of Object.keys(state.allSessions)) {
      const match = (state.allSessions[d] || []).find(s => s.course && (Number(s.course.id) === targetId || String(s.course.id) === String(courseId)));
      if (match) { course = match.course; break; }
    }
  }

  if (!course) {
    showToast('Course information not found', 'error');
    closeCourseClassesModal();
    return;
  }

  currentModalCourse = course;
  currentModalFilter = 'all';

  // Populate header
  const titleEl = el('ccModalTitle');
  const dotEl   = el('ccModalColorBar');
  const codeEl  = el('ccModalCode');
  const credEl  = el('ccModalCredits');
  const facEl   = el('ccModalFaculty');
  const areaEl  = el('ccModalArea');

  if (titleEl) titleEl.textContent = course.name;
  if (dotEl) {
    dotEl.style.background = course.color || 'var(--accent)';
    dotEl.style.boxShadow = `0 0 10px ${course.color || 'var(--accent)'}88`;
  }
  if (codeEl)  codeEl.textContent = course.short_name || course.code;
  if (credEl)  credEl.textContent = course.credits ? `${course.credits} Credits` : '';
  if (facEl)   facEl.textContent = course.faculty ? `👤 ${course.faculty}` : '';
  if (areaEl)  areaEl.textContent = course.area ? `· ${course.area}` : '';

  // Reset tab active state
  document.querySelectorAll('.cc-tab').forEach(t => {
    t.classList.toggle('active', t.getAttribute('data-filter') === 'all');
  });

  // Filter sessions for this course
  const allDates = Object.keys(state.allSessions).sort();
  const matched = [];
  const courseShort = (course.short_name || '').toUpperCase();
  const courseCode = (course.code || '').toUpperCase();

  allDates.forEach(dateStr => {
    const list = state.allSessions[dateStr] || [];
    list.forEach(s => {
      let isMatch = false;
      if (s.course && (Number(s.course.id) === targetId || String(s.course.id) === String(courseId))) {
        isMatch = true;
      } else if (!s.course && s.subject_raw) {
        const raw = s.subject_raw.toUpperCase();
        if ((courseShort && raw.includes(courseShort)) || (courseCode && raw.includes(courseCode))) {
          isMatch = true;
        }
      }
      if (isMatch) {
        matched.push({ ...s, dateStr });
      }
    });
  });

  // Sort chronologically by date and slot
  matched.sort((a, b) => {
    if (a.dateStr !== b.dateStr) return a.dateStr.localeCompare(b.dateStr);
    return sessionStartMinutes(a) - sessionStartMinutes(b);
  });

  currentModalSessions = matched;

  // Compute stats
  const todayStr = fmt(new Date());
  const completedCount = matched.filter(s => s.dateStr < todayStr).length;
  const upcomingCount = matched.filter(s => s.dateStr >= todayStr).length;

  if (el('ccTotalCount'))     el('ccTotalCount').textContent = matched.length;
  if (el('ccCompletedCount')) el('ccCompletedCount').textContent = completedCount;
  if (el('ccUpcomingCount'))  el('ccUpcomingCount').textContent = upcomingCount;

  renderCourseClassesList();
}

function filterCourseClasses(filterType) {
  currentModalFilter = filterType;
  document.querySelectorAll('.cc-tab').forEach(t => {
    t.classList.toggle('active', t.getAttribute('data-filter') === filterType);
  });
  renderCourseClassesList();
}

let currentReminderEditingId = null;

function getCourseSessions(courseId) {
  return Object.entries(state.allSessions).flatMap(([dateStr, sessions]) => sessions
    .filter(s => Number(s.course?.id) === Number(courseId))
    .map(s => ({ ...s, dateStr })))
    .sort((a, b) => a.dateStr.localeCompare(b.dateStr) || sessionStartMinutes(a) - sessionStartMinutes(b));
}

function openReminderEditor(reminderId = null) {
  const existing = reminderId == null ? null : state.reminders.find(r => Number(r.id) === Number(reminderId));
  currentReminderEditingId = existing?.id ?? null;
  if (existing) {
    currentModalCourse = existing.course || null;
    currentModalSessions = existing.course ? getCourseSessions(existing.course_id) : [];
  }
  const kindSelect = el('reminderKindSelect');
  const classOption = kindSelect.querySelector('option[value="class"]');
  const today = fmt(new Date());
  const hasClassOptions = currentModalSessions.some(s => !s.is_special && (s.dateStr >= today || s.id === existing?.class_session_id));
  classOption.disabled = !currentModalCourse || !hasClassOptions;
  kindSelect.value = existing?.class_session_id ? 'class' : (existing ? 'off_class' : (currentModalCourse && hasClassOptions ? 'class' : 'off_class'));
  el('reminderTypeSelect').value = existing?.reminder_type || 'Quiz';
  el('reminderRemarks').value = existing?.remarks || '';
  el('reminderDateInput').value = existing?.date || today;
  el('reminderTimeInput').value = existing?.time || '';
  if (el('reminderPublic')) el('reminderPublic').checked = Boolean(existing?.is_public);

  const sessions = currentModalSessions.filter(s => !s.is_special && (s.dateStr >= today || s.id === existing?.class_session_id));
  const classSelect = el('reminderClassSelect');
  classSelect.innerHTML = sessions.map(s => {
    const d = toLocalDate(s.dateStr);
    const label = `${d.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })} · ${sessionTimeRange(s)} · ${s.subject_raw || currentModalCourse?.name || 'Class'}`;
    return `<option value="${Number(s.id)}">${escHtml(label)}</option>`;
  }).join('');
  if (existing?.class_session_id) classSelect.value = String(existing.class_session_id);
  el('reminderEditorTitle').textContent = existing ? 'Edit Reminder' : 'Add Reminder';
  el('reminderSubmitBtn').textContent = existing ? 'Save Changes' : 'Add Reminder';
  el('reminderEditorFeedback').textContent = '';
  el('reminderSubmitBtn').disabled = false;
  updateReminderKindFields();
  el('reminderEditorOverlay').classList.add('show');
  document.body.style.overflow = 'hidden';
}

function editReminder(reminderId, event) {
  event?.stopPropagation();
  openReminderEditor(reminderId);
}

function updateReminderKindFields() {
  const isClass = el('reminderKindSelect').value === 'class';
  el('reminderClassField').style.display = isClass ? 'flex' : 'none';
  el('reminderClassSelect').required = isClass;
  el('reminderDateFields').style.display = isClass ? 'none' : 'grid';
  el('reminderDateInput').required = !isClass;
}

function closeReminderEditor() {
  el('reminderEditorOverlay')?.classList.remove('show');
  document.body.style.overflow = el('courseClassesOverlay')?.classList.contains('show') ? 'hidden' : '';
}

async function saveReminder(event) {
  event.preventDefault();
  const submit = el('reminderSubmitBtn');
  const feedback = el('reminderEditorFeedback');
  submit.disabled = true;
  try {
    const kind = el('reminderKindSelect').value;
    const payload = {
      reminder_kind: kind,
      reminder_type: el('reminderTypeSelect').value,
      remarks: el('reminderRemarks').value,
      is_public: Boolean(el('reminderPublic')?.checked),
    };
    if (kind === 'class') {
      payload.course_id = currentModalCourse.id;
      payload.class_session_id = Number(el('reminderClassSelect').value);
    } else {
      payload.reminder_date = el('reminderDateInput').value;
      payload.reminder_time = el('reminderTimeInput').value;
    }
    const url = currentReminderEditingId ? `/api/reminders/${currentReminderEditingId}` : '/api/reminders';
    await api(url, { method: currentReminderEditingId ? 'PUT' : 'POST', body: JSON.stringify(payload) });
    closeReminderEditor();
    state.remindersLoadedAt = null;
    await loadReminders({ forceRefresh: true });
    if (el('ccModalBody')) renderCourseClassesList();
    showToast(currentReminderEditingId ? 'Reminder updated' : 'Reminder added', 'success');
    currentReminderEditingId = null;
  } catch (error) {
    feedback.textContent = error.message || 'Could not save reminder';
    showToast(error.message || 'Could not save reminder', 'error');
  } finally {
    submit.disabled = false;
  }
}

async function deleteReminder(reminderId, event) {
  event?.stopPropagation();
  if (!confirm('Delete this reminder?')) return;
  try {
    await api(`/api/reminders/${reminderId}`, { method: 'DELETE' });
    state.remindersLoadedAt = null;
    await loadReminders({ forceRefresh: true });
    showToast('Reminder deleted', 'success');
  } catch (error) {
    showToast(error.message || 'Could not delete reminder', 'error');
  }
}

function renderCourseClassesList() {
  const body = el('ccModalBody');
  if (!body) return;

  const todayStr = fmt(new Date());
  let filtered = currentModalSessions;

  if (currentModalFilter === 'upcoming') {
    filtered = currentModalSessions.filter(s => s.dateStr >= todayStr);
  } else if (currentModalFilter === 'completed') {
    filtered = currentModalSessions.filter(s => s.dateStr < todayStr);
  }

  if (filtered.length === 0) {
    let emptyMsg = 'No sessions scheduled for this course in the loaded timetable.';
    if (currentModalFilter === 'upcoming') emptyMsg = 'No upcoming sessions scheduled for this course.';
    if (currentModalFilter === 'completed') emptyMsg = 'No completed sessions yet for this course.';

    body.innerHTML = `
      <div class="cc-empty-state">
        <div class="cc-empty-icon">📅</div>
        <div class="cc-empty-title">No classes found</div>
        <div class="cc-empty-desc">${emptyMsg}</div>
      </div>`;
    return;
  }

  // Group by Month
  const byMonth = {};
  filtered.forEach(s => {
    const d = toLocalDate(s.dateStr);
    const mKey = d.toLocaleDateString('en-IN', { month: 'long', year: 'numeric' });
    if (!byMonth[mKey]) byMonth[mKey] = [];
    byMonth[mKey].push(s);
  });

  let html = '';
  let overallIdx = 1;

  Object.entries(byMonth).forEach(([month, list]) => {
    html += `
      <div class="cc-month-group">
        <div class="cc-month-header">
          <span>${month}</span>
          <span class="cc-month-count">${list.length} session${list.length !== 1 ? 's' : ''}</span>
        </div>`;

    list.forEach(s => {
      const d = toLocalDate(s.dateStr);
      const isPast = s.dateStr < todayStr;
      const isToday = s.dateStr === todayStr;
      const st = sessionTimes(s);
      const now = new Date();
      const slotStart = st.start ? st.start.split(':').map(Number) : null;
      const hasStartedToday = isToday && slotStart && (now.getHours() * 60 + now.getMinutes()) >= slotStart[0] * 60 + slotStart[1];
      const canTakeNotes = !s.is_special && (isPast || hasStartedToday);
      const noteSessionInfo = JSON.stringify({date: s.dateStr, slot: s.slot, start_time: s.start_time, end_time: s.end_time, is_off_slot: s.is_off_slot, subject_raw: s.subject_raw, course: s.course || currentModalCourse}).replace(/"/g, '&quot;');

      const weekday = d.toLocaleDateString('en-IN', { weekday: 'short' });
      const dayNum = d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
      const dateDisplay = `${weekday}, ${dayNum}`;

      const timeRange = sessionTimeRange(s);

      let statusHtml = '';
      let rowClass = '';
      if (isToday) {
        statusHtml = '<span class="cc-status-pill status-today">Today</span>';
        rowClass = 'cc-today';
      } else if (isPast) {
        statusHtml = '<span class="cc-status-pill status-completed">Completed</span>';
        rowClass = 'cc-past';
      } else {
        statusHtml = '<span class="cc-status-pill status-upcoming">Upcoming</span>';
        rowClass = 'cc-upcoming';
      }

      const sessionTitle = escHtml(s.subject_raw || (currentModalCourse ? currentModalCourse.name : 'Class'));

      html += `
        <div class="cc-class-row ${rowClass}${s.is_off_slot ? ' off-slot-session' : ''}">
          <div class="cc-class-num">#${overallIdx++}</div>
          <div class="cc-row-left">
            <div class="cc-date-str">${dateDisplay}</div>
            <div class="cc-slot-info">${timeRange}</div>
          </div>
          <div class="cc-row-main">
            <div class="cc-session-title" title="${sessionTitle}">${sessionTitle}${s.is_off_slot ? '<span class="off-slot-mark">Off-slot</span>' : ''}</div>
            ${s.notes ? `<div class="cc-session-notes">📝 ${escHtml(s.notes)}</div>` : ''}
          </div>
          ${statusHtml}
          ${canTakeNotes ? `<button type="button" class="btn-course-notes cc-notes-action" onclick="openClassNotesModal(${s.id}, ${noteSessionInfo})" style="--btn-color:${currentModalCourse?.color || 'var(--accent)'}" aria-label="Take notes for this class">Take Notes</button>` : ''}
        </div>`;
    });

    html += `</div>`;
  });

  body.innerHTML = html;
}

function closeCourseClassesModal() {
  const overlay = el('courseClassesOverlay');
  if (overlay) overlay.classList.remove('show');
  document.body.style.overflow = '';
}

// Close on Escape key
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    if (el('reminderEditorOverlay')?.classList.contains('show')) closeReminderEditor();
    else closeCourseClassesModal();
  }
});



// ─── COURSE NOTES MODAL ─────────────────────────────────────────────────────
let currentNotesCourse = null;
let currentNotesSession = null;
let csnEditingNoteId = null;

async function openCourseNotesModal(courseId) {
  const overlay = el('courseNotesOverlay');
  if (!overlay) return;
  overlay.classList.add('show');
  document.body.style.overflow = 'hidden';

  // Find course info
  let course = (state.courses || []).find(c => Number(c.id) === Number(courseId));
  if (!course) {
    try { await ensureCoursesLoaded(); course = (state.courses || []).find(c => Number(c.id) === Number(courseId)); } catch(e) {}
  }
  if (!course) { showToast('Course not found', 'error'); closeCourseNotesModal(); return; }

  currentNotesCourse = course;

  // Populate header
  const colorBar = el('cnModalColorBar');
  if (colorBar) { colorBar.style.background = course.color || 'var(--accent)'; colorBar.style.boxShadow = `0 0 10px ${course.color || 'var(--accent)'}88`; }
  if (el('cnModalCode')) el('cnModalCode').textContent = course.short_name || course.code;
  if (el('cnModalTitle')) el('cnModalTitle').textContent = course.name + ' — Notes';
  if (el('cnModalFaculty')) el('cnModalFaculty').textContent = course.faculty ? `👤 ${course.faculty}` : '';

  // Load ended sessions
  const body = el('cnModalBody');
  body.innerHTML = `<div class="cc-empty-state"><div class="cc-spinner"></div><div class="cc-empty-title">Loading classes…</div></div>`;

  try {
    const sessions = await api(`/api/courses/${courseId}/ended-sessions`);
    renderEndedSessionsList(sessions, course);
  } catch (err) {
    body.innerHTML = `<div class="cc-empty-state"><div class="cc-empty-icon">⚠️</div><div class="cc-empty-title">Failed to load</div><div class="cc-empty-desc">${err.message}</div></div>`;
  }
}

function renderEndedSessionsList(sessions, course) {
  const body = el('cnModalBody');
  if (!body) return;
  if (!sessions || sessions.length === 0) {
    body.innerHTML = `<div class="cc-empty-state"><div class="cc-empty-icon">📝</div><div class="cc-empty-title">No completed classes yet</div><div class="cc-empty-desc">Notes will appear here once classes have taken place.</div></div>`;
    return;
  }

  // Group by month
  const byMonth = {};
  sessions.forEach(s => {
    const d = toLocalDate(s.date);
    const mKey = d.toLocaleDateString('en-IN', { month: 'long', year: 'numeric' });
    if (!byMonth[mKey]) byMonth[mKey] = [];
    byMonth[mKey].push(s);
  });

  let html = '';
  let idx = 1;
  Object.entries(byMonth).forEach(([month, list]) => {
    html += `<div class="cc-month-group"><div class="cc-month-header"><span>${month}</span><span class="cc-month-count">${list.length} class${list.length !== 1 ? 'es' : ''}</span></div>`;
    list.forEach(s => {
      const d = toLocalDate(s.date);
      const weekday = d.toLocaleDateString('en-IN', { weekday: 'short' });
      const dayNum  = d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
      const timeRange = sessionTimeRange(s);
      const title = escHtml(s.subject_raw || (course ? course.name : 'Class'));
      html += `
        <div class="cc-class-row cn-session-row${s.is_off_slot ? ' off-slot-session' : ''}" onclick="openClassNotesModal(${s.id}, ${JSON.stringify({date: s.date, slot: s.slot, start_time: s.start_time, end_time: s.end_time, is_off_slot: s.is_off_slot, subject_raw: s.subject_raw, course: s.course}).replace(/"/g, '&quot;')})">
          <div class="cc-class-num">#${idx++}</div>
          <div class="cc-row-left">
            <div class="cc-date-str">${weekday}, ${dayNum}</div>
            <div class="cc-slot-info">${timeRange}</div>
          </div>
          <div class="cc-row-main">
            <div class="cc-session-title">${title}${s.is_off_slot ? '<span class="off-slot-mark">Off-slot</span>' : ''}</div>
          </div>
          <div class="cn-view-notes-btn">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 20h9M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
            Notes
          </div>
        </div>`;
    });
    html += `</div>`;
  });
  body.innerHTML = html;
}

function closeCourseNotesModal() {
  const overlay = el('courseNotesOverlay');
  if (overlay) overlay.classList.remove('show');
  document.body.style.overflow = '';
  currentNotesCourse = null;
}

// ─── CLASS NOTES MODAL ───────────────────────────────────────────────────────

async function openClassNotesModal(sessionId, sessionInfo) {
  const overlay = el('classNotesOverlay');
  if (!overlay) return;
  overlay.classList.add('show');
  document.body.style.overflow = 'hidden';

  currentNotesSession = { id: sessionId, ...sessionInfo };
  csnEditingNoteId = null;

  // Populate session header
  const course = sessionInfo.course || currentNotesCourse;
  const colorBar = el('csnColorBar');
  if (colorBar) colorBar.style.background = (course && course.color) ? course.color : 'var(--accent)';

  const d = toLocalDate(sessionInfo.date);
  const weekday = d.toLocaleDateString('en-IN', { weekday: 'short' });
  const dayNum  = d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  if (el('csnSessionDate')) el('csnSessionDate').textContent = `${weekday}, ${dayNum}`;
  if (el('csnSessionTitle')) el('csnSessionTitle').textContent = escHtml(sessionInfo.subject_raw || (course ? course.name : 'Class Notes'));

  const timeRange = sessionTimeRange(sessionInfo);
  if (el('csnSessionTime')) el('csnSessionTime').textContent = timeRange;

  // Reset form to create mode
  resetNoteForm();

  // Load notes
  await loadClassNotes(sessionId);
}

function resetNoteForm() {
  csnEditingNoteId = null;
  if (el('csnNoteTextarea')) el('csnNoteTextarea').value = '';
  if (el('csnIsPublic')) el('csnIsPublic').checked = false;
  if (el('csnCharCounter')) el('csnCharCounter').textContent = '0 / 1000';
  if (el('csnFormTitle')) el('csnFormTitle').textContent = 'My Note';
  if (el('csnSaveBtn')) el('csnSaveBtn').textContent = 'Save Note';
}

function updateCharCounter() {
  const ta = el('csnNoteTextarea');
  const counter = el('csnCharCounter');
  if (!ta || !counter) return;
  const len = ta.value.length;
  counter.textContent = `${len} / 1000`;
  counter.style.color = len > 950 ? 'var(--error, #ef4444)' : 'var(--text-3)';
}

async function loadClassNotes(sessionId) {
  const body = el('csnNotesBody');
  if (!body) return;
  body.innerHTML = `<div class="cc-empty-state"><div class="cc-spinner"></div></div>`;

  try {
    const notes = await api(`/api/sessions/${sessionId}/notes`);
    window._classNotesCache = notes;
    renderClassNotesList(notes);
  } catch (err) {
    body.innerHTML = `<div class="cc-empty-state"><div class="cc-empty-icon">⚠️</div><div class="cc-empty-title">Failed to load notes</div></div>`;
  }
}

function renderClassNotesList(notes) {
  const body = el('csnNotesBody');
  if (!body) return;

  const myNotes = notes.filter(n => n.is_mine);
  const myNote = myNotes[0];
  const otherNotes = notes.filter(n => !n.is_mine);

  if (notes.length === 0 && !myNote) {
    body.innerHTML = `<div class="cc-empty-state"><div class="cc-empty-icon">📝</div><div class="cc-empty-title">No notes yet</div><div class="cc-empty-desc">Be the first to add a note for this class!</div></div>`;
    return;
  }

  let html = '';

  // Public notes from other users
  if (otherNotes.length > 0) {
    html += `<div class="cn-section-label">📢 Public Notes</div>`;
    otherNotes.forEach(n => {
      const dt = new Date(n.created_at);
      const dateStr = dt.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
      html += `
        <div class="cn-note-card cn-note-public">
          <div class="cn-note-header">
            <div class="cn-note-author">
              <span class="cn-author-avatar">${escHtml(n.username[0].toUpperCase())}</span>
              <span class="cn-author-name">${escHtml(n.username)}</span>
              <span class="cn-public-badge">Public</span>
            </div>
            <span class="cn-note-date">${dateStr}</span>
          </div>
          <div class="cn-note-content">${escHtml(n.content)}</div>
        </div>`;
    });
  }

  if (myNotes.length) {
    const ownHtml = myNotes.map(n => {
      const dateStr = new Date(n.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
      return `<div class="cn-note-card ${n.is_public ? 'cn-note-public' : ''}"><div class="cn-note-header"><div class="cn-note-author"><span class="cn-author-name">You</span><span class="cn-public-badge">${n.is_public ? 'Public' : 'Private'}</span></div><span class="cn-note-date">${dateStr}</span></div><div class="cn-note-content">${escHtml(n.content)}</div><div class="cn-note-actions"><button type="button" class="cn-note-action-btn" onclick="editClassNote(${n.id})">Edit</button><button type="button" class="cn-note-action-btn delete" onclick="deleteClassNote(${n.id})">Delete</button></div></div>`;
    }).join('');
    html = `<div class="cn-section-label">My Notes</div>${ownHtml}${html}`;
  }

  if (html === '' && notes.length === 0) {
    html = `<div class="cc-empty-state"><div class="cc-empty-icon">📝</div><div class="cc-empty-title">No public notes from others</div><div class="cc-empty-desc">Write a note above to share with classmates!</div></div>`;
  }

  body.innerHTML = html || `<div class="cc-empty-state"><div class="cc-empty-icon">📝</div><div class="cc-empty-title">No notes yet</div><div class="cc-empty-desc">Be the first to add a note!</div></div>`;
}

function editClassNote(noteId) {
  const note = (window._classNotesCache || []).find(n => n.id === noteId);
  if (!note) return;
  csnEditingNoteId = note.id;
  el('csnNoteTextarea').value = note.content;
  el('csnIsPublic').checked = note.is_public;
  el('csnFormTitle').textContent = 'Edit Note';
  el('csnSaveBtn').textContent = 'Update Note';
  updateCharCounter();
  el('csnNoteTextarea').focus();
}

async function saveClassNote() {
  const content = (el('csnNoteTextarea').value || '').trim();
  if (!content) { showToast('Note cannot be empty', 'error'); return; }
  if (content.length > 1000) { showToast('Note exceeds 1000 characters', 'error'); return; }

  const isPublic = el('csnIsPublic').checked;
  const btn = el('csnSaveBtn');
  btn.disabled = true;
  btn.textContent = 'Saving…';

  try {
    if (csnEditingNoteId) {
      // Update existing note
      await api(`/api/notes/${csnEditingNoteId}`, {
        method: 'PUT',
        body: JSON.stringify({ content, is_public: isPublic }),
      });
      showToast('Note updated!', 'success');
    } else {
      // Create new note
      await api(`/api/sessions/${currentNotesSession.id}/notes`, {
        method: 'POST',
        body: JSON.stringify({ content, is_public: isPublic }),
      });
      showToast('Note saved!', 'success');
    }
    csnEditingNoteId = null;
    resetNoteForm();
    await loadClassNotes(currentNotesSession.id);
  } catch (err) {
    showToast(err.message, 'error');
    btn.disabled = false;
    btn.textContent = csnEditingNoteId ? 'Update Note' : 'Save Note';
  } finally {
    btn.disabled = false;
  }
}

async function deleteClassNote(noteId) {
  if (!confirm('Delete this note?')) return;
  try {
    await api(`/api/notes/${noteId}`, { method: 'DELETE' });
    showToast('Note deleted', 'success');
    csnEditingNoteId = null;
    resetNoteForm();
    await loadClassNotes(currentNotesSession.id);
  } catch (err) {
    showToast(err.message, 'error');
  }
}

function closeClassNotesModal() {
  const overlay = el('classNotesOverlay');
  if (overlay) overlay.classList.remove('show');
  document.body.style.overflow = el('courseNotesOverlay')?.classList.contains('show') ? 'hidden' : '';
  currentNotesSession = null;
  csnEditingNoteId = null;
}

// Extend Escape key handler for new modals
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    if (el('reminderEditorOverlay')?.classList.contains('show')) { closeReminderEditor(); return; }
    if (el('classNotesOverlay')?.classList.contains('show')) { closeClassNotesModal(); return; }
    if (el('courseNotesOverlay')?.classList.contains('show')) { closeCourseNotesModal(); return; }
  }
});
