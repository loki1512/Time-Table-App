/* â”€â”€â”€ IIM Sambalpur â€“ Admin Panel JS â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */
'use strict';

const COLORS = ['#2952CC','#4F78E8','#ec4899','#f59e0b','#10b981','#3b82f6','#ef4444','#14b8a6'];

function el(id) { return document.getElementById(id); }

function escHtml(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function fmt(d) {
  if (!d) return '';
  if (typeof d === 'string') return d.split('T')[0];
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

function showToast(msg, type = 'info') {
  const c = el('toastContainer');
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

function openSidebar() { el('sidebar').classList.add('open'); el('sidebarOverlay').classList.add('show'); }
function closeSidebar() { el('sidebar').classList.remove('open'); el('sidebarOverlay').classList.remove('show'); }

// ─── ADMIN VIEW SWITCHING ──────────────────────────────────────────────────
const adminViews = { 
  sessions: 'Sessions', 
  courses: 'Courses', 
  users: 'Users', 
  import: 'Import Excel', 
  slots: 'Time Slots',
  broadcast: 'Broadcast Alerts'
};

function showAdminView(name) {
  document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
  const target = el(`adminView${capitalize(name)}`);
  if (target) target.classList.add('active');

  Object.keys(adminViews).forEach(k => {
    el(`nav${capitalize(k)}`)?.classList.toggle('active', k === name);
  });

  el('adminTopbarTitle').textContent = adminViews[name] || name;
  closeSidebar();

  // Update topbar add button
  const addBtn = el('topbarAddBtn');
  if (name === 'sessions') {
    addBtn.style.display = '';
    addBtn.onclick = () => openAddSessionModal();
    addBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg> Add Session';
  } else if (name === 'courses') {
    addBtn.style.display = '';
    addBtn.onclick = () => openAddCourseModal();
    addBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg> Add Course';
  } else {
    addBtn.style.display = 'none';
  }

  if (name === 'sessions') loadAdminSessions();
  if (name === 'courses') loadAdminCourses();
  if (name === 'users') loadAdminUsers();
  if (name === 'slots') loadAdminSlots();
  if (name === 'import') loadExcelFiles();
  if (name === 'broadcast') loadBroadcastInfo();
}

function capitalize(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
function openAddModal() { /* overridden per view */ }

// â”€â”€â”€ SESSIONS â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
async function loadAdminSessions() {
  const cohort = el('filterCohort')?.value || 'PGP1';
  try {
    slotsCache = await api(`/api/slots?cohort=${encodeURIComponent(cohort)}`);
  } catch(e) {}
  const start = el('filterStart').value;
  const end = el('filterEnd').value;
  const params = new URLSearchParams();
  params.set('cohort', cohort);
  if (start) params.set('start', start);
  if (end) params.set('end', end);
  try {
    const sessions = await api(`/api/sessions?${params}`);
    renderAdminSessions(sessions);
  } catch (err) {
    el('adminSessionsList').innerHTML = `<div class="loading-text">Error: ${err.message}</div>`;
  }
}

function slotLabel(slot) {
  const s = slotsCache.find(x => x.slot_number === slot);
  if (s) return s.label;
  const m = { 1: '09:30 AM', 2: '11:30 AM', 3: '02:00 PM', 4: '04:00 PM' };
  return m[slot] || `Slot ${slot}`;
}

function adminSessionTimeRange(session) {
  const format = value => {
    if (!value) return '';
    const [hour, minute] = value.split(':').map(Number);
    return `${hour % 12 || 12}:${String(minute).padStart(2, '0')} ${hour < 12 ? 'AM' : 'PM'}`;
  };
  return session.start_time && session.end_time
    ? `${format(session.start_time)} – ${format(session.end_time)}`
    : slotLabel(session.slot);
}

function renderAdminSessions(sessions) {
  if (sessions.length === 0) {
    el('adminSessionsList').innerHTML = '<div class="loading-text">No sessions found for selected range.</div>';
    return;
  }
  el('adminSessionsList').innerHTML = sessions.map(s => {
    const d = new Date(s.date + 'T00:00:00');
    return `
      <div class="admin-session-item">
        <div class="asi-date-col">
          <div class="asi-date-day">${d.toLocaleDateString('en-IN',{weekday:'short'})}</div>
          <div class="asi-date-num">${d.getDate()}</div>
          <div class="asi-date-month">${d.toLocaleDateString('en-IN',{month:'short'})}</div>
        </div>
        <div class="asi-slot-col">
          <div>${adminSessionTimeRange(s)}${s.is_off_slot ? '<span class="admin-off-slot-mark">Off-slot</span>' : ''}</div>
          <div style="font-size:10px;color:var(--text-3)">${escHtml(s.cohort || 'PGP1')} · Slot ${s.slot}</div>
        </div>
        <div class="asi-content">
          <div class="asi-subject">${escHtml(s.subject_raw || 'â€“')}</div>
          <div class="asi-course">${s.course ? escHtml(`${s.course.short_name} â€“ ${s.course.name}`) : 'No course linked'}</div>
        </div>
        ${s.is_special ? '<span class="asi-special-tag">Special</span>' : ''}
        <div class="asi-actions">
          <button class="action-btn edit" title="Edit" onclick="openEditSessionModal(${JSON.stringify(s).replace(/"/g,'&quot;')})">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
          </button>
          <button class="action-btn delete" title="Delete" onclick="deleteSession(${s.id})">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4h6v2"/></svg>
          </button>
        </div>
      </div>`;
  }).join('');
}

function resetDateFilter() {
  const today = fmt(new Date());
  el('filterStart').value = today;
  el('filterEnd').value = today;
  loadAdminSessions();
}

// Session modal
let editingSessionId = null;
let coursesCache = [];

async function openAddSessionModal() {
  editingSessionId = null;
  const cohort = el('filterCohort')?.value || 'PGP1';
  el('sessionModalTitle').textContent = 'Add Session';
  el('sessionId').value = '';
  el('sessionCohort').value = cohort;
  el('sessionDate').value = fmt(new Date());
  el('sessionStartTime').value = '';
  el('sessionEndTime').value = '';
  el('sessionSubject').value = '';
  el('sessionNotes').value = '';
  el('sessionSpecial').checked = false;
  await Promise.all([loadCoursesIntoSelect(cohort), loadSlotsIntoSelect(cohort)]);
  const firstSlot = slotsCache.length > 0 ? slotsCache[0].slot_number : '1';
  el('sessionSlot').value = firstSlot;
  el('sessionCourse').value = '';
  el('sessionModalOverlay').classList.add('show');
}

function openEditSessionModal(s) {
  editingSessionId = s.id;
  const cohort = s.cohort || 'PGP1';
  el('sessionModalTitle').textContent = 'Edit Session';
  el('sessionId').value = s.id;
  el('sessionCohort').value = cohort;
  el('sessionDate').value = s.date;
  el('sessionStartTime').value = s.is_off_slot ? (s.start_time || '') : '';
  el('sessionEndTime').value = s.is_off_slot ? (s.end_time || '') : '';
  el('sessionSubject').value = s.subject_raw || '';
  el('sessionNotes').value = s.notes || '';
  el('sessionSpecial').checked = s.is_special;
  Promise.all([loadCoursesIntoSelect(cohort), loadSlotsIntoSelect(cohort)]).then(() => {
    el('sessionCourse').value = s.course?.id || '';
    el('sessionSlot').value = s.slot;
  });
  el('sessionModalOverlay').classList.add('show');
}

function closeSessionModal() { el('sessionModalOverlay').classList.remove('show'); }

async function onSessionCohortChange() {
  const cohort = el('sessionCohort')?.value || 'PGP1';
  await Promise.all([loadCoursesIntoSelect(cohort), loadSlotsIntoSelect(cohort)]);
}

async function loadCoursesIntoSelect(cohort = '') {
  try {
    const query = cohort ? `/api/courses?all=1&cohort=${encodeURIComponent(cohort)}` : '/api/courses?all=1';
    coursesCache = await api(query);
    const sel = el('sessionCourse');
    const cur = sel.value;
    sel.innerHTML = '<option value="">— No course / Special —</option>' +
      coursesCache.map(c => `<option value="${c.id}">${escHtml(c.short_name)} – ${escHtml(c.name)}</option>`).join('');
    sel.value = coursesCache.some(c => String(c.id) === String(cur)) ? cur : '';
  } catch (e) {}
}

async function loadSlotsIntoSelect(cohort = '') {
  try {
    const query = cohort ? `/api/slots?cohort=${encodeURIComponent(cohort)}` : '/api/slots';
    slotsCache = await api(query);
    const sel = el('sessionSlot');
    const cur = sel.value;
    sel.innerHTML = slotsCache.map(s => `<option value="${s.slot_number}">Slot ${s.slot_number} (${escHtml(s.label)})</option>`).join('');
    if (slotsCache.some(s => String(s.slot_number) === String(cur))) {
      sel.value = cur;
    } else if (slotsCache.length > 0) {
      sel.value = slotsCache[0].slot_number;
    }
  } catch (e) {}
}

async function saveSession() {
  const btn = el('sessionSaveBtn');
  btn.disabled = true;
  const startTimeVal = el('sessionStartTime').value;
  const endTimeVal = el('sessionEndTime').value;
  if ((startTimeVal && !endTimeVal) || (!startTimeVal && endTimeVal)) {
    showToast('Provide both Custom Start and Custom End times for an off-slot override', 'error');
    btn.disabled = false;
    return;
  }
  const cohort = el('sessionCohort')?.value || 'PGP1';
  const data = {
    cohort,
    date: el('sessionDate').value,
    slot: parseInt(el('sessionSlot').value),
    start_time: startTimeVal,
    end_time: endTimeVal,
    course_id: el('sessionCourse').value || null,
    subject_raw: el('sessionSubject').value,
    notes: el('sessionNotes').value,
    is_special: el('sessionSpecial').checked,
  };
  try {
    if (editingSessionId) {
      await api(`/api/sessions/${editingSessionId}`, { method: 'PUT', body: JSON.stringify(data) });
      showToast('Session updated', 'success');
    } else {
      await api('/api/sessions', { method: 'POST', body: JSON.stringify(data) });
      showToast('Session created', 'success');
    }
    closeSessionModal();
    if (el('filterCohort')) el('filterCohort').value = cohort;
    loadAdminSessions();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
  }
}

async function deleteSession(id) {
  if (!confirm('Delete this session?')) return;
  try {
    await api(`/api/sessions/${id}`, { method: 'DELETE' });
    showToast('Deleted', 'success');
    loadAdminSessions();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ─── COURSES ─────────────────────────────────────────────────────────────────
// Courses are stored in _coursesCache keyed by ID so that Edit/Delete
// buttons pass only a plain numeric ID — no JSON serialised into HTML.
let _coursesCache = {};
let editingCourseId = null;

async function loadAdminCourses() {
  try {
    const courses = await api('/api/courses?all=1');
    // Rebuild lookup cache
    _coursesCache = {};
    courses.forEach(c => { _coursesCache[c.id] = c; });

    if (courses.length === 0) {
      el('adminCoursesGrid').innerHTML = '<div class="loading-text">No courses found. Click "+ Add Course" to create one.</div>';
      return;
    }
    el('adminCoursesGrid').innerHTML = courses.map(c => `
      <div class="admin-course-card" data-course-id="${c.id}">
        <div class="acc-color-bar" style="background:${c.color}"></div>
        <div class="acc-body">
          <div class="acc-short" style="color:${c.color}">${escHtml(c.short_name || c.code)}</div>
          <div class="acc-name">${escHtml(c.name)}</div>
          <div class="acc-meta">
            <span class="acc-tag">${escHtml(c.cohort || 'PGP1')}</span>
            <span class="acc-tag">${c.credits} cr</span>
            ${c.area ? `<span class="acc-tag">${escHtml(c.area)}</span>` : ''}
            <span class="acc-tag">${escHtml(c.code)}</span>
            ${c.course_link ? `<a class="acc-tag acc-link-tag" href="${escHtml(c.course_link)}" target="_blank" rel="noopener" onclick="event.stopPropagation()">&#128279; Course Page</a>` : ''}
          </div>
          <div class="acc-faculty">${c.faculty ? escHtml(c.faculty) : '&mdash;'}</div>
          <div class="acc-actions">
            <button class="acc-edit-btn" onclick="openEditCourseModal(${c.id})">&#9998; Edit</button>
            <button class="acc-del-btn"  onclick="deleteCourse(${c.id})">&#128465; Delete</button>
          </div>
        </div>
      </div>`).join('');
  } catch (err) {
    el('adminCoursesGrid').innerHTML = `<div class="loading-text">Error: ${err.message}</div>`;
  }
}

function openAddCourseModal() {
  editingCourseId = null;
  el('courseModalTitle').textContent = 'Add Course';
  el('courseId').value = '';
  el('courseCode').value = '';
  el('courseShortName').value = '';
  el('courseName').value = '';
  el('courseCredits').value = '3';
  el('courseArea').value = '';
  el('courseCohort').value = 'PGP1';
  el('courseFaculty').value = '';
  el('courseLinkUrl').value = '';
  el('courseColor').value = '#2952CC';
  buildColorPresets();
  el('courseModalOverlay').classList.add('show');
  setTimeout(() => el('courseCode').focus(), 60);
}

// Accepts a numeric course ID and looks it up from _coursesCache.
function openEditCourseModal(id) {
  const c = _coursesCache[id];
  if (!c) { showToast('Course data not found \u2014 try refreshing', 'error'); return; }
  editingCourseId = c.id;
  el('courseModalTitle').textContent = 'Edit Course';
  el('courseId').value = c.id;
  el('courseCode').value = c.code || '';
  el('courseShortName').value = c.short_name || '';
  el('courseName').value = c.name || '';
  el('courseCredits').value = c.credits ?? 3;
  el('courseArea').value = c.area || '';
  el('courseCohort').value = c.cohort || 'PGP1';
  el('courseFaculty').value = c.faculty || '';
  el('courseLinkUrl').value = c.course_link || '';
  el('courseColor').value = c.color || '#2952CC';
  buildColorPresets(c.color);
  el('courseModalOverlay').classList.add('show');
  setTimeout(() => el('courseShortName').focus(), 60);
}

function closeCourseModal() { el('courseModalOverlay').classList.remove('show'); }

function buildColorPresets(selected) {
  const container = el('colorPresets');
  container.innerHTML = COLORS.map(c => `
    <div class="color-preset${c === selected ? ' selected' : ''}" 
         style="background:${c}" 
         onclick="selectColor('${c}', this)" 
         title="${c}"></div>`).join('');
}

function selectColor(color, el) {
  document.getElementById('courseColor').value = color;
  document.querySelectorAll('.color-preset').forEach(p => p.classList.remove('selected'));
  el.classList.add('selected');
}

async function saveCourse() {
  const btn = el('courseSaveBtn');
  const code = el('courseCode').value.trim();
  const name = el('courseName').value.trim();
  if (!code || !name) {
    showToast('Code and Full Name are required', 'error');
    return;
  }
  btn.disabled = true;
  btn.textContent = 'Saving...';
  const data = {
    code,
    short_name: el('courseShortName').value.trim(),
    name,
    credits: parseFloat(el('courseCredits').value) || 3,
    area: el('courseArea').value.trim(),
    cohort: el('courseCohort').value || 'PGP1',
    faculty: el('courseFaculty').value.trim(),
    color: el('courseColor').value,
    course_link: el('courseLinkUrl').value.trim() || '',
  };
  try {
    if (editingCourseId) {
      await api(`/api/courses/${editingCourseId}`, { method: 'PUT', body: JSON.stringify(data) });
      showToast('Course updated \u2713', 'success');
    } else {
      await api('/api/courses', { method: 'POST', body: JSON.stringify(data) });
      showToast('Course created \u2713', 'success');
    }
    closeCourseModal();
    loadAdminCourses();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Save';
  }
}

async function deleteCourse(id) {
  const c = _coursesCache[id];
  const label = c ? `"${c.short_name || c.code}"` : 'this course';
  if (!confirm(`Delete ${label}? Sessions using it will lose the course link.`)) return;
  try {
    await api(`/api/courses/${id}`, { method: 'DELETE' });
    showToast('Course deleted', 'success');
    loadAdminCourses();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ─── USERS ────────────────────────────────────────────────────────────────────
let _usersData = [];   // cache for search filtering
let _isSuperAdmin = false;
let _editingUserId = null;

async function loadAdminUsers() {
  try {
    const [users, me] = await Promise.all([
      api('/api/admin/users'),
      api('/api/me'),
    ]);
    _usersData = users;
    _isSuperAdmin = me.is_super_admin || false;
    renderUsersTable(users);
  } catch (err) {
    el('usersTableBody').innerHTML = `<tr><td colspan="5" class="loading-text">Error: ${err.message}</td></tr>`;
  }
}

function filterUsersTable() {
  const q = (el('usersSearch')?.value || '').toLowerCase();
  const filtered = q
    ? _usersData.filter(u => u.username.toLowerCase().includes(q) || u.email.toLowerCase().includes(q))
    : _usersData;
  renderUsersTable(filtered);
}

function renderUsersTable(users) {
  if (users.length === 0) {
    el('usersTableBody').innerHTML = '<tr><td colspan="5" class="loading-text">No users found.</td></tr>';
    return;
  }
  el('usersTableBody').innerHTML = users.map(u => {
    const superBadge = u.is_super_admin
      ? `<span class="role-badge role-super" title="Super Admin — cannot be demoted">★ Super</span>`
      : u.is_admin
        ? `<span class="role-badge role-admin">Admin</span>`
        : `<span class="role-badge role-user">Student</span>`;

    // Role toggle: Any admin can promote a student. Only super-admin can remove admin role.
    let roleToggle = '';
    if (!u.is_super_admin) {
      if (!u.is_admin) {
        // Student -> Any admin can promote
        roleToggle = `<button class="action-btn edit" title="Make admin" onclick="toggleAdminRole(${u.id}, true, '${escHtml(u.username)}')">
           <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
         </button>`;
      } else if (_isSuperAdmin) {
        // Admin -> Only super admin can demote
        roleToggle = `<button class="action-btn delete" title="Remove admin" onclick="toggleAdminRole(${u.id}, false, '${escHtml(u.username)}')">
           <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
         </button>`;
      }
    }

    const editBtn = `<button class="action-btn edit" title="Edit user" onclick='openUserModal(${JSON.stringify(u)})'>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
      </button>`;

    const pwdBtn = `<button class="action-btn" title="Change password" onclick="openChpwdModal(${u.id}, '${escHtml(u.username)}')" style="color:var(--accent-2)">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
      </button>`;

    // Cannot delete super-admin or yourself (we'll guard on backend too)
    const delBtn = u.is_super_admin ? '' : `<button class="action-btn delete" title="Delete user" onclick="deleteUser(${u.id}, '${escHtml(u.username)}')">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4h6v2"/></svg>
      </button>`;

    return `<tr data-user-id="${u.id}">
      <td>
        <div class="user-cell">
          <div class="user-cell-avatar">${u.username[0].toUpperCase()}</div>
          <strong>${escHtml(u.username)}</strong>
        </div>
      </td>
      <td style="color:var(--text-2);font-size:13px">${escHtml(u.email)}</td>
      <td>${superBadge}</td>
      <td style="color:var(--text-2);font-size:12px">${new Date(u.created_at).toLocaleDateString('en-IN')}</td>
      <td><div class="asi-actions">${roleToggle}${editBtn}${pwdBtn}${delBtn}</div></td>
    </tr>`;
  }).join('');
}

// ── Role toggle (super-admin only) ─────────────────────────────────────────
async function toggleAdminRole(id, makeAdmin, username) {
  const action = makeAdmin ? 'grant Admin rights to' : 'remove Admin rights from';
  if (!confirm(`Are you sure you want to ${action} "${username}"?`)) return;
  try {
    await api(`/api/admin/users/${id}`, { method: 'PUT', body: JSON.stringify({ is_admin: makeAdmin }) });
    showToast(`Role updated for ${username}`, 'success');
    loadAdminUsers();
  } catch (err) { showToast(err.message, 'error'); }
}

// ── User create/edit modal ──────────────────────────────────────────────────
function openUserModal(user) {
  _editingUserId = user?.id || null;
  const isSuperAdminTarget = user?.is_super_admin || false;

  el('userModalId').value = _editingUserId || '';
  el('userModalTitle').textContent = _editingUserId ? 'Edit User' : 'Add User';
  el('userModalSaveBtn').textContent = _editingUserId ? 'Save Changes' : 'Create User';
  el('userModalUsername').value = user?.username || '';
  el('userModalEmail').value = user?.email || '';
  el('userModalPassword').value = '';
  el('userModalIsAdmin').checked = user?.is_admin || false;

  // Username: cannot change the super admin username 'admin', but all other admins and users are fully editable
  el('userModalUsername').readOnly = isSuperAdminTarget;
  el('userModalUsername').title = isSuperAdminTarget ? "Super Admin username cannot be changed" : "";

  // Password field: required for create, hidden for edit (use separate Change Password button)
  el('userModalPasswordGroup').style.display = _editingUserId ? 'none' : '';

  // Role toggle permissions:
  // - New user: any admin can create an admin
  // - Existing student: any admin can promote to admin
  // - Existing admin: Super Admin can toggle role on/off
  // - Super Admin account: cannot be demoted
  const superNote = el('userModalSuperAdminNote');
  if (!_editingUserId || !user?.is_admin) {
    el('userModalIsAdmin').disabled = false;
    if (superNote) superNote.style.display = 'none';
  } else if (isSuperAdminTarget) {
    el('userModalIsAdmin').disabled = true;
    if (superNote) {
      superNote.innerHTML = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg> Super Admin role cannot be changed';
      superNote.style.display = 'flex';
    }
  } else if (_isSuperAdmin) {
    el('userModalIsAdmin').disabled = false;
    if (superNote) superNote.style.display = 'none';
  } else {
    el('userModalIsAdmin').disabled = true;
    if (superNote) {
      superNote.innerHTML = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg> Only Super Admin can remove Admin role';
      superNote.style.display = 'flex';
    }
  }

  el('userModalOverlay').classList.add('show');
  setTimeout(() => {
    if (!isSuperAdminTarget) {
      el('userModalUsername').focus();
    } else {
      el('userModalEmail').focus();
    }
  }, 50);
}

function closeUserModal() { el('userModalOverlay').classList.remove('show'); }

async function saveUser() {
  const btn = el('userModalSaveBtn');
  btn.disabled = true;

  const data = {
    username: el('userModalUsername').value.trim(),
    email: el('userModalEmail').value.trim(),
    is_admin: el('userModalIsAdmin').checked,
  };

  if (!_editingUserId) {
    // Create — password required
    const pw = el('userModalPassword').value;
    if (!pw || pw.length < 6) {
      showToast('Password must be at least 6 characters', 'error');
      btn.disabled = false;
      return;
    }
    data.password = pw;
  }

  if (!data.username || !data.email) {
    showToast('Username and email are required', 'error');
    btn.disabled = false;
    return;
  }

  try {
    if (_editingUserId) {
      await api(`/api/admin/users/${_editingUserId}`, { method: 'PUT', body: JSON.stringify(data) });
      showToast('User updated', 'success');
    } else {
      await api('/api/admin/users', { method: 'POST', body: JSON.stringify(data) });
      showToast('User created', 'success');
    }
    closeUserModal();
    loadAdminUsers();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
  }
}

// ── Admin change-password modal ─────────────────────────────────────────────
function openChpwdModal(userId, username) {
  el('chpwdUserId').value = userId;
  el('chpwdModalTitle').textContent = `Change Password`;
  el('chpwdModalDesc').textContent = `Set a new password for "${username}". They will need to use the new password on their next login.`;
  el('chpwdNew').value = '';
  el('chpwdConfirm').value = '';
  el('chpwdModalOverlay').classList.add('show');
  setTimeout(() => el('chpwdNew').focus(), 50);
}

function closeChpwdModal() { el('chpwdModalOverlay').classList.remove('show'); }

async function adminChangePassword() {
  const userId = el('chpwdUserId').value;
  const pw = el('chpwdNew').value;
  const confirm2 = el('chpwdConfirm').value;
  if (!pw || pw.length < 6) { showToast('Password must be at least 6 characters', 'error'); return; }
  if (pw !== confirm2) { showToast('Passwords do not match', 'error'); return; }
  const btn = el('chpwdSaveBtn');
  btn.disabled = true;
  try {
    await api(`/api/admin/users/${userId}/password`, { method: 'PUT', body: JSON.stringify({ password: pw }) });
    showToast('Password updated', 'success');
    closeChpwdModal();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
  }
}

// ── Delete user ─────────────────────────────────────────────────────────────
async function deleteUser(userId, username) {
  if (!confirm(`Delete "${username}" permanently? This cannot be undone.`)) return;
  try {
    await api(`/api/admin/users/${userId}`, { method: 'DELETE' });
    showToast(`${username} deleted`, 'success');
    loadAdminUsers();
  } catch (err) { showToast(err.message, 'error'); }
}

// ── Shared password visibility toggle ───────────────────────────────────────
function togglePwd(inputId, btn) {
  const inp = el(inputId);
  const show = inp.type === 'password';
  inp.type = show ? 'text' : 'password';
  btn.innerHTML = show
    ? `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>`
    : `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>`;
}

// ─── IMPORT EXCEL & GOOGLE OAUTH SYNC ─────────────────────────────────────────
async function loadExcelFiles() {
  const select = el('excelFileSelect');
  if (select) {
    select.innerHTML = '<option value="">Loading files...</option>';
    try {
      const files = await api('/api/admin/excel-files');
      if (files.length === 0) {
        select.innerHTML = '<option value="">No Excel files found</option>';
      } else {
        select.innerHTML = files.map(f => `<option value="${escHtml(f)}">${escHtml(f)}</option>`).join('');
      }
    } catch (err) {
      select.innerHTML = `<option value="">Error loading files: ${err.message}</option>`;
    }
  }

  await loadGoogleOAuthStatus();
}

function _renderCohortSyncBadge(elId, status, message) {
  const badge = el(elId);
  if (!badge) return;
  if (status === 'Success') {
    badge.className = 'oauth-sync-pill success';
    badge.textContent = 'Success';
    badge.title = message || 'Last sync succeeded';
  } else if (status === 'Failure') {
    badge.className = 'oauth-sync-pill failure';
    badge.textContent = 'Failure';
    badge.title = message || 'Last sync failed';
  } else {
    badge.className = 'oauth-sync-pill neutral';
    badge.textContent = 'Not synced yet';
    badge.title = '';
  }
}

function _formatLastSyncTime(isoStr) {
  if (!isoStr) return 'Never';
  const d = new Date(isoStr);
  if (Number.isNaN(d.getTime())) return isoStr;
  return d.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: true,
  });
}

async function loadGoogleOAuthStatus() {
  const badge = el('oauthConnectionBadge');
  const missingBanner = el('oauthClientMissingBanner');
  const redirectEl = el('oauthRedirectUriText');
  const domainInput = el('oauthAllowedDomain');
  const pgp1Input = el('oauthPgp1Source');
  const pgp2Input = el('oauthPgp2Source');
  const pgp1Hint = el('oauthPgp1EnvHint');
  const pgp2Hint = el('oauthPgp2EnvHint');
  const connectPgp1Btn = el('oauthConnectPgp1Btn');
  const disconnectPgp1Btn = el('oauthDisconnectPgp1Btn');
  const pgp1AccBadge = el('oauthPgp1AccountBadge');
  const connectPgp2Btn = el('oauthConnectPgp2Btn');
  const disconnectPgp2Btn = el('oauthDisconnectPgp2Btn');
  const pgp2AccBadge = el('oauthPgp2AccountBadge');
  const lastSyncEl = el('lastSyncTimeText');

  try {
    const data = await api('/api/admin/google-oauth/status');
    if (redirectEl) redirectEl.textContent = data.redirect_uri || '';
    if (domainInput) domainInput.value = data.allowed_domain || '';
    if (pgp1Input) pgp1Input.value = data.pgp1_sheet_source || '';
    if (pgp2Input) pgp2Input.value = data.pgp2_sheet_source || '';
    if (pgp1Hint) pgp1Hint.textContent = (!data.pgp1_sheet_source && data.env_pgp1_configured) ? '(env fallback active)' : '';
    if (pgp2Hint) pgp2Hint.textContent = (!data.pgp2_sheet_source && data.env_pgp2_configured) ? '(env fallback active)' : '';
    if (lastSyncEl) lastSyncEl.textContent = _formatLastSyncTime(data.last_sync_at);
    _renderCohortSyncBadge('pgp1SyncStatusBadge', data.pgp1_last_sync_status, data.pgp1_last_sync_message);
    _renderCohortSyncBadge('pgp2SyncStatusBadge', data.pgp2_last_sync_status, data.pgp2_last_sync_message);

    if (missingBanner) {
      missingBanner.style.display = data.client_configured ? 'none' : 'block';
    }
    if (connectPgp1Btn) {
      connectPgp1Btn.disabled = !data.client_configured;
      connectPgp1Btn.textContent = data.pgp1_connected ? 'Reconnect PGP1' : 'Connect PGP1 Google';
    }
    if (disconnectPgp1Btn) {
      disconnectPgp1Btn.style.display = data.pgp1_connected ? 'inline-flex' : 'none';
    }
    if (pgp1AccBadge) {
      if (data.pgp1_connected) {
        pgp1AccBadge.className = 'oauth-status-badge connected';
        pgp1AccBadge.textContent = data.pgp1_email;
      } else {
        pgp1AccBadge.className = 'oauth-status-badge disconnected';
        pgp1AccBadge.textContent = 'Not Connected';
      }
    }

    if (connectPgp2Btn) {
      connectPgp2Btn.disabled = !data.client_configured;
      connectPgp2Btn.textContent = data.pgp2_connected ? 'Reconnect PGP2' : 'Connect PGP2 Google';
    }
    if (disconnectPgp2Btn) {
      disconnectPgp2Btn.style.display = data.pgp2_connected ? 'inline-flex' : 'none';
    }
    if (pgp2AccBadge) {
      if (data.pgp2_connected) {
        pgp2AccBadge.className = 'oauth-status-badge connected';
        pgp2AccBadge.textContent = data.pgp2_email;
      } else if (data.pgp2_using_fallback) {
        pgp2AccBadge.className = 'oauth-status-badge connected';
        pgp2AccBadge.textContent = `Fallback: ${data.pgp1_email}`;
      } else {
        pgp2AccBadge.className = 'oauth-status-badge disconnected';
        pgp2AccBadge.textContent = 'Not Connected';
      }
    }

    if (badge) {
      if (data.pgp1_connected && data.pgp2_connected) {
        badge.className = 'oauth-status-badge connected';
        badge.textContent = 'PGP1 & PGP2 Connected';
      } else if (data.pgp1_connected) {
        badge.className = 'oauth-status-badge connected';
        badge.textContent = `Connected: ${data.pgp1_email}`;
      } else if (data.pgp2_connected) {
        badge.className = 'oauth-status-badge connected';
        badge.textContent = `PGP2 Connected: ${data.pgp2_email}`;
      } else {
        badge.className = 'oauth-status-badge disconnected';
        badge.textContent = data.allowed_domain ? `Not Connected (@${data.allowed_domain})` : 'Not Connected';
      }
    }
  } catch (err) {
    if (redirectEl && (!redirectEl.textContent || redirectEl.textContent === 'Loading...')) {
      redirectEl.textContent = `${window.location.origin}/api/admin/google-oauth/callback`;
    }
    if (badge) {
      badge.className = 'oauth-status-badge disconnected';
      badge.textContent = 'OAuth status unavailable';
    }
    const result = el('googleSyncResult');
    if (result && err && err.message) {
      result.className = 'import-result error';
      result.textContent = '[OAuth Status Error] ' + err.message;
      result.style.display = 'block';
    }
  }
}

function copyOAuthRedirectUri() {
  const uri = el('oauthRedirectUriText')?.textContent?.trim();
  if (!uri) return;
  navigator.clipboard?.writeText(uri)
    .then(() => showToast('Redirect URI copied!', 'success'))
    .catch(() => showToast('Copy failed — select and copy manually', 'error'));
}

async function saveGoogleOAuthConfig() {
  const btn = el('oauthSaveConfigBtn');
  const allowed_domain = el('oauthAllowedDomain')?.value.trim() || '';
  const pgp1_sheet_source = el('oauthPgp1Source')?.value.trim() || '';
  const pgp2_sheet_source = el('oauthPgp2Source')?.value.trim() || '';

  btn.disabled = true;
  btn.textContent = 'Saving...';
  try {
    const res = await api('/api/admin/google-oauth/config', {
      method: 'POST',
      body: JSON.stringify({ allowed_domain, pgp1_sheet_source, pgp2_sheet_source })
    });
    showToast(res.message || 'Sync settings saved!', 'success');
    await loadGoogleOAuthStatus();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Save Sync Settings';
  }
}

async function connectGoogleOAuth(cohort = 'PGP1') {
  const allowed_domain = el('oauthAllowedDomain')?.value.trim() || '';
  const pgp1_sheet_source = el('oauthPgp1Source')?.value.trim() || '';
  const pgp2_sheet_source = el('oauthPgp2Source')?.value.trim() || '';
  try {
    await api('/api/admin/google-oauth/config', {
      method: 'POST',
      body: JSON.stringify({ allowed_domain, pgp1_sheet_source, pgp2_sheet_source })
    });
  } catch (err) {
    showToast(err.message, 'error');
    return;
  }
  window.location.href = `/api/admin/google-oauth/authorize?cohort=${encodeURIComponent(cohort)}`;
}

async function disconnectGoogleOAuth(cohort = 'PGP1') {
  if (!confirm(`Disconnect the ${cohort} Google account? Automatic Drive sync for ${cohort} will stop until reconnected (unless using fallback).`)) return;
  try {
    await api('/api/admin/google-oauth/disconnect', { method: 'POST', body: JSON.stringify({ cohort }) });
    showToast(`${cohort} Google account disconnected`, 'success');
    await loadGoogleOAuthStatus();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function syncGoogleSheet() {
  const btn = el('googleSyncBtn');
  const result = el('googleSyncResult');
  const cohort = el('syncCohortSelect')?.value || '';
  const allowed_domain = el('oauthAllowedDomain')?.value.trim() || '';
  const pgp1_sheet_source = el('oauthPgp1Source')?.value.trim() || '';
  const pgp2_sheet_source = el('oauthPgp2Source')?.value.trim() || '';

  btn.disabled = true;
  btn.textContent = 'Syncing with Google...';
  result.style.display = 'none';

  try {
    // Auto-save current form values before syncing so pasted URLs take effect immediately
    await api('/api/admin/google-oauth/config', {
      method: 'POST',
      body: JSON.stringify({ allowed_domain, pgp1_sheet_source, pgp2_sheet_source })
    });
    await loadGoogleOAuthStatus();

    const payload = cohort ? { cohort } : {};
    const data = await api('/api/admin/sync-google-sheet', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
    result.className = 'import-result success';
    result.textContent = '[OK] ' + (data.message || 'Timetable synced successfully!');
    result.style.display = 'block';
    showToast(data.message || 'Timetable synced from Google!', 'success');
  } catch (err) {
    result.className = 'import-result error';
    result.textContent = '[Error] ' + err.message;
    result.style.display = 'block';
    showToast(err.message, 'error');
  } finally {
    await loadGoogleOAuthStatus();
    btn.disabled = false;
    btn.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg> Sync Timetable Now';
  }
}

// ─── BROADCAST NOTIFICATIONS ────────────────────────────────────────────────
async function loadBroadcastInfo() {
  const badge = el('subscriberCountBadge');
  if (badge) {
    try {
      const data = await api('/api/admin/notification-subscribers-count');
      badge.innerHTML = `<span class="badge" style="background:rgba(41,82,204,0.15); color:var(--accent-2); padding:4px 10px; border-radius:6px;">📱 <strong>${data.count}</strong> user(s) subscribed to live push alerts</span>`;
    } catch (e) {
      badge.textContent = '';
    }
  }

  // Bind live preview
  const titleInput = el('notifTitle');
  const bodyInput = el('notifBody');
  const prevTitle = el('previewTitle');
  const prevBody = el('previewBody');

  if (titleInput && prevTitle) {
    titleInput.oninput = () => {
      prevTitle.textContent = titleInput.value.trim() || 'Notification Title';
    };
  }
  if (bodyInput && prevBody) {
    bodyInput.oninput = () => {
      prevBody.textContent = bodyInput.value.trim() || 'Message body will appear here...';
    };
  }
}

async function sendBroadcastNotification() {
  const title = el('notifTitle')?.value.trim();
  const body = el('notifBody')?.value.trim();
  const url = el('notifUrl')?.value.trim() || '/';
  const btn = el('sendBroadcastBtn');
  const result = el('broadcastResult');

  if (!title || !body) {
    showToast('Please enter both Title and Message', 'error');
    return;
  }

  btn.disabled = true;
  btn.textContent = 'Sending Push Alerts...';
  result.style.display = 'none';

  try {
    const data = await api('/api/admin/broadcast-notification', {
      method: 'POST',
      body: JSON.stringify({ title, body, url })
    });
    result.className = 'import-result success';
    result.textContent = '[OK] ' + (data.message || 'Notification broadcast successfully!');
    result.style.display = 'block';
    showToast(data.message || 'Sent successfully!', 'success');

    // Clear form
    el('notifTitle').value = '';
    el('notifBody').value = '';
    el('previewTitle').textContent = 'Notification Title';
    el('previewBody').textContent = 'Message body will appear here...';
    loadBroadcastInfo();
  } catch (err) {
    result.className = 'import-result error';
    result.textContent = '[Error] ' + err.message;
    result.style.display = 'block';
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg> Send Notification to All Users';
  }
}

async function importExcel() {
  const btn = el('importExcelBtn');
  const select = el('excelFileSelect');
  const filename = select ? select.value : '';
  const cohort = el('importCohortSelect')?.value || 'PGP1';
  
  if (!filename) {
    showToast('Please select an Excel file', 'error');
    return;
  }
  
  btn.disabled = true;
  btn.textContent = 'Importing...';
  const result = el('importResult');
  result.style.display = 'none';
  try {
    const data = await api('/api/admin/import-excel', { 
      method: 'POST',
      body: JSON.stringify({ filename, cohort })
    });
    result.className = 'import-result success';
    result.textContent = '[OK] ' + (data.message || 'Import successful!');
    result.style.display = 'block';
    showToast(data.message || 'Excel imported successfully!', 'success');
  } catch (err) {
    result.className = 'import-result error';
    result.textContent = '[Error] ' + err.message;
    result.style.display = 'block';
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg> Import Server File';
  }
}

// â”€â”€â”€ LOCAL FILE UPLOAD â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

let _selectedFile = null;

function handleFileSelect(event) {
  const file = event.target.files[0];
  _applySelectedFile(file);
}

function handleDragOver(event) {
  event.preventDefault();
  event.stopPropagation();
  el('dropZone').classList.add('drag-over');
}

function handleDragLeave(event) {
  event.preventDefault();
  el('dropZone').classList.remove('drag-over');
}

function handleDrop(event) {
  event.preventDefault();
  event.stopPropagation();
  el('dropZone').classList.remove('drag-over');
  const file = event.dataTransfer.files[0];
  if (file) _applySelectedFile(file);
}

function _applySelectedFile(file) {
  if (!file) return;
  if (!file.name.toLowerCase().endsWith('.xlsx')) {
    showToast('Only .xlsx files are supported', 'error');
    return;
  }
  _selectedFile = file;
  const zone = el('dropZone');
  zone.classList.add('has-file');
  el('dropZoneText').innerHTML = `<strong>${escHtml(file.name)}</strong><br><span>${(file.size / 1024).toFixed(1)} KB â€” click to change</span>`;
  el('uploadExcelBtn').disabled = false;
}

async function uploadExcel() {
  if (!_selectedFile) { showToast('Please select a file first', 'error'); return; }

  const btn = el('uploadExcelBtn');
  const result = el('uploadResult');
  btn.disabled = true;
  btn.textContent = 'Uploading...';
  result.style.display = 'none';

  try {
    const formData = new FormData();
    formData.append('file', _selectedFile);
    formData.append('cohort', el('uploadCohortSelect')?.value || 'PGP1');

    const resp = await fetch('/api/admin/upload-excel', {
      method: 'POST',
      body: formData   // multipart â€” do NOT set Content-Type manually
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || 'Upload failed');

    result.className = 'import-result success';
    result.textContent = '[OK] ' + (data.message || 'Import successful!');
    result.style.display = 'block';
    showToast(data.message || 'Imported successfully!', 'success');

    // Reset drop zone
    _selectedFile = null;
    el('excelUploadInput').value = '';
    el('dropZone').classList.remove('has-file');
    el('dropZoneText').innerHTML = 'Drag &amp; drop an <strong>.xlsx</strong> file here<br><span>or click to browse</span>';
    btn.disabled = true;
  } catch (err) {
    result.className = 'import-result error';
    result.textContent = '[Error] ' + err.message;
    result.style.display = 'block';
    showToast(err.message, 'error');
  } finally {
    btn.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg> Upload &amp; Import';
    if (_selectedFile) btn.disabled = false;
  }
}

// â”€â”€â”€ TIME SLOTS â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
let slotsCache = [];
let editingSlotId = null;

async function loadAdminSlots() {
  const cohort = el('slotsCohortFilter')?.value || 'PGP1';
  try {
    const slots = await api(`/api/slots?cohort=${encodeURIComponent(cohort)}`);
    slotsCache = slots;
    renderAdminSlots(slots);
  } catch (err) {
    el('adminSlotsList').innerHTML = `<div class="loading-text">Error: ${err.message}</div>`;
  }
}

function renderAdminSlots(slots) {
  if (!slots || slots.length === 0) {
    el('adminSlotsList').innerHTML = '<div class="loading-text">No slots defined for this cohort. Click "Add Slot" to create one.</div>';
    return;
  }
  el('adminSlotsList').innerHTML = slots.map(s => {
    const num = s.slot_number;
    const start12 = fmt12(s.start_time);
    const end12   = fmt12(s.end_time);
    return `
      <div class="admin-slot-item">
        <div class="asi-slot-badge">${escHtml(s.cohort || 'PGP1')} · Slot ${num}</div>
        <div class="asi-slot-info">
          <div class="asi-slot-label">${escHtml(s.label)}</div>
          <div class="asi-slot-time">${start12} &rarr; ${end12}</div>
        </div>
        <div class="asi-actions">
          <button class="action-btn edit" title="Edit" onclick='openEditSlotModal(${JSON.stringify(s)})'>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
          </button>
          <button class="action-btn delete" title="Delete" onclick="deleteSlot(${s.id})">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4h6v2"/></svg>
          </button>
        </div>
      </div>`;
  }).join('');
}

function fmt12(t) {
  if (!t) return '';
  const [h, m] = t.split(':').map(Number);
  const ampm = h < 12 ? 'AM' : 'PM';
  const h12 = h % 12 || 12;
  return `${h12}:${String(m).padStart(2,'0')} ${ampm}`;
}

function openAddSlotModal() {
  editingSlotId = null;
  const cohort = el('slotsCohortFilter')?.value || 'PGP1';
  el('slotModalTitle').textContent = 'Add Time Slot';
  el('slotId').value = '';
  el('slotCohort').value = cohort;
  el('slotCohort').disabled = false;
  const max = slotsCache.reduce((mx, s) => Math.max(mx, s.slot_number || 0), 0);
  el('slotNumber').value = max + 1;
  el('slotNumber').readOnly = false;
  el('slotLabel').value = '';
  el('slotStart').value = '';
  el('slotEnd').value = '';
  el('slotModalOverlay').classList.add('show');
}

function openEditSlotModal(s) {
  editingSlotId = s.id;
  el('slotModalTitle').textContent = 'Edit Time Slot';
  el('slotId').value = s.id;
  el('slotCohort').value = s.cohort || 'PGP1';
  el('slotCohort').disabled = true;
  el('slotNumber').value = s.slot_number;
  el('slotNumber').readOnly = true;
  el('slotLabel').value = s.label || '';
  el('slotStart').value = s.start_time || '';
  el('slotEnd').value = s.end_time || '';
  el('slotModalOverlay').classList.add('show');
}

function closeSlotModal() { el('slotModalOverlay').classList.remove('show'); }

async function saveSlot() {
  const btn = el('slotSaveBtn');
  btn.disabled = true;
  const cohort = el('slotCohort')?.value || 'PGP1';
  const data = {
    cohort,
    slot_number: parseInt(el('slotNumber').value),
    label: el('slotLabel').value.trim(),
    start_time: el('slotStart').value,
    end_time: el('slotEnd').value,
  };
  if (!data.label)       { showToast('Label is required', 'error'); btn.disabled = false; return; }
  if (!data.start_time)  { showToast('Start time is required', 'error'); btn.disabled = false; return; }
  if (!data.end_time)    { showToast('End time is required', 'error'); btn.disabled = false; return; }
  try {
    if (editingSlotId) {
      await api(`/api/slots/${editingSlotId}`, { method: 'PUT', body: JSON.stringify(data) });
      showToast('Slot updated', 'success');
    } else {
      await api('/api/slots', { method: 'POST', body: JSON.stringify(data) });
      showToast('Slot created', 'success');
    }
    closeSlotModal();
    if (el('slotsCohortFilter')) el('slotsCohortFilter').value = cohort;
    loadAdminSlots();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
  }
}

async function deleteSlot(id) {
  if (!confirm('Delete this time slot? This will fail if any sessions use it.')) return;
  try {
    await api(`/api/slots/${id}`, { method: 'DELETE' });
    showToast('Slot deleted', 'success');
    loadAdminSlots();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// â”€â”€â”€ INIT â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
document.addEventListener('DOMContentLoaded', () => {
  // Set default date filter to this week
  const today = new Date();
  const week = new Date(today);
  week.setDate(today.getDate() - today.getDay() + 1);
  const weekEnd = new Date(week);
  weekEnd.setDate(week.getDate() + 6);

  el('filterStart').value = fmt(week);
  el('filterEnd').value = fmt(weekEnd);

  const params = new URLSearchParams(window.location.search);
  const initialView = params.get('view');
  const oauthStatus = params.get('oauth');
  const oauthCohort = params.get('oauth_cohort');
  const oauthError = params.get('oauth_error');

  if (initialView && adminViews[initialView]) {
    showAdminView(initialView);
  } else {
    showAdminView('sessions');
  }
  buildColorPresets();

  if (oauthStatus === 'connected') {
    showToast(oauthCohort ? `${oauthCohort} Google account connected!` : 'Institution Google account connected!', 'success');
  } else if (oauthError) {
    showToast(oauthError, 'error');
    const result = el('googleSyncResult');
    if (result) {
      result.className = 'import-result error';
      result.textContent = '[OAuth Error] ' + oauthError;
      result.style.display = 'block';
    }
  }
  if (initialView || oauthStatus || oauthError) {
    window.history.replaceState({}, document.title, window.location.pathname);
  }
});

