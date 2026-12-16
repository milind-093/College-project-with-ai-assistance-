let authToken = localStorage.getItem("bgc_token") || "";
let currentUser = JSON.parse(localStorage.getItem("bgc_user") || "null");
let currentStudent = JSON.parse(localStorage.getItem("bgc_student") || "null");
let activeNoticeCategory = "ALL";
let studentLectureScope = "std";
let cachedStudentAcademics = null;
let cachedStudentLectures = [];
let academicClassesCache = [];
let facultyCategoriesCache = [];

let cachedFacultyStudents = [];
let cachedAdminStaff = [];
let cachedAdminInquiries = [];

const FALLBACK_CLASSES = [
  { id: 1, name: "1st Std", subject: "English, Marathi & Basic Math", teacher_screen: "Primary Classroom & Attendance", sort_order: 1 },
  { id: 2, name: "2nd Std", subject: "English, Marathi & Number Sense", teacher_screen: "Primary Classroom & Attendance", sort_order: 2 },
  { id: 3, name: "3rd Std", subject: "Environmental Studies & Math", teacher_screen: "Primary Classroom & Activity Log", sort_order: 3 },
  { id: 4, name: "4th Std", subject: "General Science & Mathematics", teacher_screen: "Primary Classroom & Assignments", sort_order: 4 },
  { id: 5, name: "5th Std", subject: "Science, Math & Social Studies", teacher_screen: "Upper Primary Classroom & Quiz", sort_order: 5 },
  { id: 6, name: "6th Std", subject: "General Science, Maths & Geography", teacher_screen: "Middle School Lab & Attendance", sort_order: 6 },
  { id: 7, name: "7th Std", subject: "Science, Algebra & Geometry", teacher_screen: "Middle School Lab & Assignments", sort_order: 7 },
  { id: 8, name: "8th Std", subject: "General Science, Maths & Civics", teacher_screen: "Middle School Lab & Marks Entry", sort_order: 8 },
  { id: 9, name: "9th Std", subject: "Science & Technology, Maths-I & II", teacher_screen: "High School Practical & Doubt Room", sort_order: 9 },
  { id: 10, name: "10th Std", subject: "SSC Board Science, Maths & Board Prep", teacher_screen: "Board Prep Live Room & Marks", sort_order: 10 }
];

const FALLBACK_FACULTY_CATEGORIES = [
  { id: 1, name: "HOD (Head of Department)", description: "Department head & academic lead" },
  { id: 2, name: "Assistant Professor", description: "Regular / NEP teaching faculty" },
  { id: 3, name: "Associate Professor", description: "Senior teaching & research faculty" },
  { id: 4, name: "Professor", description: "Senior professor & research guide" },
  { id: 5, name: "Lab Instructor / Demonstrator", description: "Practical lab & technical demonstration staff" },
  { id: 6, name: "Visiting / Guest Faculty", description: "Subject specialist & visiting lecturer" }
];

async function safeJson(res) {
  try {
    return await res.json();
  } catch {
    return {};
  }
}

function setLoginError(msg = "") {
  let errEl = document.getElementById("login-error-msg");
  const formBox = document.getElementById("login-form-box");
  if (!errEl && formBox) {
    errEl = document.createElement("div");
    errEl.id = "login-error-msg";
    errEl.style.cssText = "color:#DC2626;font-size:12.5px;margin-top:8px;font-weight:600;";
    formBox.appendChild(errEl);
  }
  if (errEl) errEl.textContent = msg;
}

function openLoginModal() {
  setLoginError("");
  document.getElementById("login-modal")?.classList.remove("hidden");
  showLoginBox();
}

function closeLoginModal() {
  document.getElementById("login-modal")?.classList.add("hidden");
}

function showLoginBox() {
  document.getElementById("login-form-box")?.classList.remove("hidden");
  document.getElementById("forgot-password-box")?.classList.add("hidden");
}

function showForgotPasswordBox() {
  setLoginError("");
  document.getElementById("login-form-box")?.classList.add("hidden");
  document.getElementById("forgot-password-box")?.classList.remove("hidden");
}

function toggleChatDrawer(open) {
  const drawer = document.getElementById("bg-ai-drawer");
  const backdrop = document.getElementById("bg-ai-backdrop");
  const statusEl = document.getElementById("bg-ai-status");
  if (!drawer) return;

  const shouldOpen = typeof open === "boolean" ? open : drawer.classList.contains("hidden");
  drawer.classList.toggle("hidden", !shouldOpen);
  if (backdrop) backdrop.classList.toggle("hidden", !shouldOpen);

  if (shouldOpen) {
    if (statusEl) statusEl.textContent = "BG-AI Assistant open • Ask anything about BGC Sangvi";
    setTimeout(() => document.getElementById("chat-input")?.focus(), 50);
  }
}

function renderHeaderControls() {
  const box = document.getElementById("header-auth-controls");
  if (!box) return;
  if (currentUser) {
    box.innerHTML = `
      <span class="session-badge">${currentUser.full_name} (${currentUser.role.toUpperCase()})</span>
      <button type="button" class="btn btn-gold btn-sm" onclick="openActiveWorkspace()">Dashboard</button>
      <button type="button" class="btn btn-outline-light btn-sm" onclick="logoutSession()">Logout</button>
    `;
  } else if (currentStudent) {
    box.innerHTML = `
      <span class="session-badge">${currentStudent.name} (${currentStudent.roll_id})</span>
      <button type="button" class="btn btn-gold btn-sm" onclick="openActiveWorkspace()">Dashboard</button>
      <button type="button" class="btn btn-outline-light btn-sm" onclick="logoutSession()">Logout</button>
    `;
  } else {
    box.innerHTML = `
      <button type="button" class="btn btn-gold btn-sm" onclick="openLoginModal()">LOGIN</button>
      <button type="button" class="btn btn-outline-light btn-sm" onclick="toggleChatDrawer(true)">ASK BG-AI</button>
    `;
  }
}

function hideAllWorkspaces() {
  document.getElementById("public-home-view")?.classList.add("hidden");
  document.getElementById("student-dashboard-panel")?.classList.add("hidden");
  document.getElementById("faculty-dashboard-panel")?.classList.add("hidden");
  document.getElementById("admin-dashboard-panel")?.classList.add("hidden");
}

function backToHome() {
  hideAllWorkspaces();
  document.getElementById("public-home-view")?.classList.remove("hidden");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function logoutSession() {
  authToken = "";
  currentUser = null;
  currentStudent = null;
  localStorage.removeItem("bgc_token");
  localStorage.removeItem("bgc_user");
  localStorage.removeItem("bgc_student");
  renderHeaderControls();
  backToHome();
}

async function openActiveWorkspace() {
  hideAllWorkspaces();
  await Promise.all([loadAcademicClasses(), loadFacultyCategories()]);
  if (currentUser) {
    if (currentUser.role === "admin") {
      document.getElementById("admin-dashboard-panel")?.classList.remove("hidden");
      await refreshAdminWorkspace();
    } else {
      document.getElementById("faculty-dashboard-panel")?.classList.remove("hidden");
      await refreshFacultyWorkspace();
    }
    return;
  }
  if (currentStudent) {
    document.getElementById("student-dashboard-panel")?.classList.remove("hidden");
    await refreshStudentWorkspace();
    return;
  }
  backToHome();
}

async function submitUnifiedLogin(e) {
  e.preventDefault();
  setLoginError("");
  const identifier = document.getElementById("login-identifier").value.trim();
  const secret = document.getElementById("login-secret").value.trim();
  try {
    const res = await fetch("/api/unified-login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ identifier, secret })
    });
    const data = await safeJson(res);
    if (!res.ok) {
      setLoginError(data.detail || `Unable to sign in (${res.status}). Please check your details.`);
      return;
    }
    closeLoginModal();
    if (data.account_type === "staff") {
      authToken = data.access_token;
      currentUser = data.user;
      currentStudent = null;
      localStorage.setItem("bgc_token", authToken);
      localStorage.setItem("bgc_user", JSON.stringify(currentUser));
      localStorage.removeItem("bgc_student");
    } else {
      currentStudent = data.student;
      currentUser = null;
      authToken = "";
      localStorage.setItem("bgc_student", JSON.stringify(currentStudent));
      localStorage.removeItem("bgc_user");
      localStorage.removeItem("bgc_token");
    }
    renderHeaderControls();
    await openActiveWorkspace();
  } catch {
    setLoginError("Unable to reach the server. Please check if backend service is running.");
  }
}

async function requestStaffOtp(e) {
  e.preventDefault();
  const email = document.getElementById("otp-email").value.trim();
  const phone = document.getElementById("otp-phone").value.trim();
  const msg = document.getElementById("otp-status-msg");
  try {
    const res = await fetch("/api/auth/forgot-password/request-otp", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, phone })
    });
    const data = await safeJson(res);
    if (!res.ok) {
      msg.textContent = data.detail || "OTP request failed";
      return;
    }
    document.getElementById("verify-otp-form")?.classList.remove("hidden");
    msg.textContent = data.message || (data.demo_otp ? `Demo OTP: ${data.demo_otp}` : "OTP sent");
  } catch {
    msg.textContent = "Network error while requesting OTP.";
  }
}

async function verifyOtpAndReset(e) {
  e.preventDefault();
  const msg = document.getElementById("otp-status-msg");
  try {
    const res = await fetch("/api/auth/forgot-password/verify-reset", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: document.getElementById("otp-email").value.trim(),
        phone: document.getElementById("otp-phone").value.trim(),
        otp: document.getElementById("otp-code").value.trim(),
        new_password: document.getElementById("otp-new-pass").value.trim()
      })
    });
    const data = await safeJson(res);
    msg.textContent = res.ok ? (data.message || "Password reset successful!") : (data.detail || "Reset failed");
  } catch {
    msg.textContent = "Network error while resetting password.";
  }
}

function renderClassDropdownsAndList() {
  const optionsHtml = academicClassesCache
    .map(c => `<option value="${c.name}">${c.name} — ${c.subject}</option>`)
    .join("");

  const admYearEl = document.getElementById("adm-year");
  const admDirectYearEl = document.getElementById("adm-direct-year");
  if (admYearEl && optionsHtml) admYearEl.innerHTML = optionsHtml;
  if (admDirectYearEl && optionsHtml) admDirectYearEl.innerHTML = optionsHtml;

  const listEl = document.getElementById("ws-classes-list");
  if (listEl) {
    listEl.innerHTML = academicClassesCache.map(c => `
      <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px;">
        <div>
          <strong>${c.name}</strong> • <span>${c.subject}</span><br/>
          <small style="color:#6D28D9;">Teacher Screen: ${c.teacher_screen}</small>
        </div>
        ${c.id ? `<button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteClass(${c.id})">Delete</button>` : ""}
      </div>
    `).join("");
  }
}

async function loadAcademicClasses() {
  try {
    const res = await fetch("/api/classes");
    if (res.ok) {
      const rows = await safeJson(res);
      academicClassesCache = Array.isArray(rows) && rows.length ? rows : FALLBACK_CLASSES;
    } else {
      academicClassesCache = FALLBACK_CLASSES;
    }
  } catch {
    academicClassesCache = FALLBACK_CLASSES;
  }
  renderClassDropdownsAndList();
}

async function adminCreateClass(e) {
  e.preventDefault();
  const res = await fetch("/api/admin/classes", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      name: document.getElementById("cls-name").value.trim(),
      subject: document.getElementById("cls-subject").value.trim(),
      teacher_screen: document.getElementById("cls-teacher-screen").value,
      sort_order: Number(document.getElementById("cls-order").value || 100)
    })
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Failed to save class");
    return;
  }
  e.target.reset();
  await loadAcademicClasses();
}

async function adminSeed1To10() {
  const res = await fetch("/api/admin/classes/seed-1-to-10", {
    method: "POST",
    headers: { Authorization: `Bearer ${authToken}` }
  });
  if (res.ok) await loadAcademicClasses();
}

async function adminDeleteClass(classId) {
  await fetch(`/api/admin/classes/${classId}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${authToken}` }
  });
  await loadAcademicClasses();
}

function renderFacultyCategoryDropdownAndList() {
  const sel = document.getElementById("staff-category");
  if (sel && facultyCategoriesCache.length) {
    sel.innerHTML = facultyCategoriesCache.map(r => `<option value="${r.name}">${r.name}</option>`).join("");
  }

  const listEl = document.getElementById("ws-faculty-categories-list");
  if (listEl) {
    listEl.innerHTML = facultyCategoriesCache.map(r => `
      <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px;">
        <div><strong>${r.name}</strong><br/><small style="color:#64748B;">${r.description || ""}</small></div>
        ${r.id ? `<button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteFacultyCategory(${r.id})">Delete</button>` : ""}
      </div>
    `).join("");
  }
}

async function loadFacultyCategories() {
  try {
    const res = await fetch("/api/faculty-categories");
    if (res.ok) {
      const rows = await safeJson(res);
      facultyCategoriesCache = Array.isArray(rows) && rows.length ? rows : FALLBACK_FACULTY_CATEGORIES;
    } else {
      facultyCategoriesCache = FALLBACK_FACULTY_CATEGORIES;
    }
  } catch {
    facultyCategoriesCache = FALLBACK_FACULTY_CATEGORIES;
  }
  renderFacultyCategoryDropdownAndList();
}

async function adminCreateFacultyCategory(e) {
  e.preventDefault();
  const res = await fetch("/api/admin/faculty-categories", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      name: document.getElementById("fcat-name").value.trim(),
      description: document.getElementById("fcat-desc").value.trim()
    })
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Failed to add faculty category");
    return;
  }
  e.target.reset();
  await loadFacultyCategories();
}

async function adminDeleteFacultyCategory(catId) {
  await fetch(`/api/admin/faculty-categories/${catId}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${authToken}` }
  });
  await loadFacultyCategories();
}

async function loadEvents() {
  const res = await fetch("/api/events");
  if (!res.ok) return;
  const rows = await safeJson(res);
  if (!Array.isArray(rows) || !rows.length) return;
  const hero = rows.find(r => r.featured_in_hero) || rows[0];
  if (hero) {
    const banner = document.getElementById("hero-banner");
    if (banner) {
      banner.style.backgroundImage = `linear-gradient(90deg, rgba(24,14,52,0.88), rgba(24,14,52,0.45)), url('${hero.image_url}')`;
      banner.innerHTML = `
        <div class="hero-content">
          <div class="hero-tag">${hero.tag || "CAMPUS HIGHLIGHT"}</div>
          <h2>${hero.title}</h2>
          <p>${hero.description || ""}</p>
          <a href="#events-gallery-section" class="btn btn-gold">VIEW CAMPUS EVENTS →</a>
        </div>
      `;
    }
  }
  const grid = document.getElementById("events-grid");
  if (grid) {
    grid.innerHTML = rows.map(ev => `
      <div class="event-card">
        <img src="${ev.image_url}" alt="${ev.title}" />
        <div class="event-body">
          <span class="tag-pill">${ev.tag || "Event"}</span>
          <h4>${ev.title}</h4>
          <p>${ev.description || ""}</p>
          <a href="${ev.image_url}" download class="btn btn-outline btn-sm">↓ Download Photo</a>
        </div>
      </div>
    `).join("");
  }
}

async function loadCalendar() {
  const res = await fetch("/api/calendar");
  if (!res.ok) return;
  const rows = await safeJson(res);
  const el = document.getElementById("calendar-list");
  if (el && Array.isArray(rows)) {
    el.innerHTML = rows.map(c => `
      <div class="list-item">
        <strong>${c.event_date} • ${c.event_type}</strong>
        <div>${c.title}</div>
        <small>${c.details || ""}</small>
      </div>
    `).join("");
  }
}

async function loadNotices(category = "ALL") {
  activeNoticeCategory = category;
  const q = category === "ALL" ? "" : `?category=${encodeURIComponent(category)}`;
  const res = await fetch(`/api/notices${q}`);
  if (!res.ok) return;
  const rows = await safeJson(res);
  const el = document.getElementById("notices-list");
  if (el && Array.isArray(rows)) {
    el.innerHTML = rows.map(n => `
      <div class="info-card">
        <span class="tag-pill">${n.category} • ${n.badge || "NEW"}</span>
        <h4>${n.title}</h4>
        <p>${n.description}</p>
      </div>
    `).join("");
  }
}

function filterNotices(cat, btn) {
  document.querySelectorAll("#notices-section .chip").forEach(c => c.classList.remove("active"));
  if (btn) btn.classList.add("active");
  loadNotices(cat);
}

async function trackAdmissionStatus() {
  const q = document.getElementById("track-query").value.trim();
  const box = document.getElementById("track-result");
  if (!q) return;
  const res = await fetch(`/api/admissions/track?q=${encodeURIComponent(q)}`);
  const data = await safeJson(res);
  if (!res.ok) {
    box.innerHTML = `<span style="color:#DC2626;">${data.detail || "Not found"}</span>`;
    return;
  }
  box.innerHTML = `
    <strong>${data.full_name}</strong> (${data.ref_id}) — <b>${data.status}</b><br/>
    Class/Program: ${data.class_year} • ${data.program}
    ${data.roll_number ? `<br/><b>Roll ID:</b> ${data.roll_number}` : ""}
  `;
}

async function submitInquiry(e) {
  e.preventDefault();
  const fb = document.getElementById("inquiry-feedback");
  const [dept, code] = document.getElementById("inq-dept").value.split("|");
  try {
    const res = await fetch("/api/inquiries", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        full_name: document.getElementById("inq-name").value.trim(),
        phone: document.getElementById("inq-phone").value.trim(),
        department: dept,
        dept_code: code,
        class_year: document.getElementById("adm-year").value || "1st Std",
        program: document.getElementById("inq-program").value.trim(),
        previous_percentage: document.getElementById("inq-pct").value.trim(),
        message: document.getElementById("inq-msg").value.trim()
      })
    });
    const data = await safeJson(res);
    if (res.ok) {
      e.target.reset();
      if (fb) fb.innerHTML = `<span style="color:#065F46;">Application submitted! Reference ID: <strong>${data.application_ref}</strong></span>`;
    } else {
      const detailText = Array.isArray(data.detail)
        ? data.detail.map(err => `${err.loc?.slice(-1)[0] || "field"}: ${err.msg}`).join(" • ")
        : (data.detail || `Submission failed (HTTP ${res.status})`);
      if (fb) fb.innerHTML = `<span style="color:#DC2626;font-weight:600;">${detailText}</span>`;
    }
  } catch {
    if (fb) fb.innerHTML = `<span style="color:#DC2626;font-weight:600;">Network error while submitting application.</span>`;
  }
}

async function refreshStudentWorkspace() {
  if (!currentStudent) return;
  document.getElementById("stu-ws-kicker").textContent = `STUDENT PORTAL • ${currentStudent.department.toUpperCase()}`;
  document.getElementById("stu-ws-title").textContent = `${currentStudent.name} (${currentStudent.roll_id})`;

  const [acadRes, lecRes] = await Promise.all([
    fetch(`/api/student/academics?roll_id=${encodeURIComponent(currentStudent.roll_id)}`),
    fetch(`/api/lectures?department=${encodeURIComponent(currentStudent.department)}`)
  ]);
  if (acadRes.ok) cachedStudentAcademics = await safeJson(acadRes);
  if (lecRes.ok) cachedStudentLectures = await safeJson(lecRes);

  renderStudentDashboard();
}

function setStudentLectureScope(scope) {
  studentLectureScope = scope;
  document.getElementById("btn-filter-my-std")?.classList.toggle("active", scope === "std");
  document.getElementById("btn-filter-all-dept")?.classList.toggle("active", scope === "all");
  renderStudentDashboard();
}

function renderStudentDashboard() {
  const acad = cachedStudentAcademics;
  if (!acad || !acad.student) return;
  const s = acad.student;
  const clsInfo = academicClassesCache.find(c => c.name.toLowerCase() === (s.class_year || "").toLowerCase());

  document.getElementById("stu-digital-pass").innerHTML = `
    <div>
      <div class="pass-kicker">PDEA'S BABURAOJI GHOLAP COLLEGE • DIGITAL STUDENT PASS</div>
      <h3>${s.name}</h3>
      <p>Roll ID: ${s.roll_id} • Dept: ${s.department} • Class/Std: ${s.class_year} ${clsInfo ? `(${clsInfo.subject})` : ""}</p>
    </div>
    <span class="pass-badge">Std: ${s.class_year}</span>
  `;

  const avgMarks = acad.marks.length
    ? (acad.marks.reduce((acc, m) => acc + (m.marks_obtained / m.max_marks) * 100, 0) / acad.marks.length).toFixed(1)
    : "0.0";

  document.getElementById("stu-kpi-row").innerHTML = `
    <div class="kpi-item"><strong>${acad.attendance.percentage}%</strong><span>Attendance (${acad.attendance.present}/${acad.attendance.total})</span></div>
    <div class="kpi-item"><strong>${avgMarks}%</strong><span>Internal / Practical Avg</span></div>
    <div class="kpi-item"><strong>${acad.assignments.length}</strong><span>Active Assignments</span></div>
    <div class="kpi-item"><strong>${cachedStudentLectures.length}</strong><span>Live Class Call Rooms</span></div>
  `;

  const filteredLectures = studentLectureScope === "std"
    ? cachedStudentLectures.filter(l => (l.course_class || "").toLowerCase().includes((s.class_year || "").toLowerCase()))
    : cachedStudentLectures;
  const listToShow = filteredLectures.length ? filteredLectures : cachedStudentLectures;

  document.getElementById("stu-lectures-list").innerHTML = listToShow.map(l => `
    <div class="list-item">
      <strong>${l.subject}</strong> <span class="tag-pill">${l.course_class}</span>
      <div>Faculty: ${l.teacher_name} • ${l.time_slot} • ${l.room_no}</div>
      <div style="margin-top:6px;display:flex;gap:8px;flex-wrap:wrap;">
        <a href="${l.meeting_link}" target="_blank" class="btn btn-purple btn-sm">Google Meet</a>
        <button type="button" class="btn btn-outline btn-sm" onclick="openStudentDoubtRoom(${l.id}, '${l.subject.replace(/'/g, "\\'")}')">Doubt Room (${l.doubt_count || 0})</button>
      </div>
    </div>
  `).join("") || "<p>No lectures scheduled.</p>";

  document.getElementById("stu-attendance-marks").innerHTML = `
    ${acad.attendance.records.map(r => `<div class="list-item"><b>${r.subject}</b> • ${r.date} — <span style="color:#059669;">${r.status}</span></div>`).join("")}
    ${acad.marks.map(m => `<div class="list-item"><b>${m.subject}</b> (${m.exam_type}): <b>${m.marks_obtained} / ${m.max_marks}</b></div>`).join("")}
  `;

  document.getElementById("stu-assignments-list").innerHTML = acad.assignments.map(w => `
    <div class="list-item"><strong>${w.title}</strong> (${w.course_class})<br/><small>Due: ${w.due_date} • ${w.description || ""}</small></div>
  `).join("") || "<p>No assignments.</p>";

  fetch(`/api/materials?department=${encodeURIComponent(s.department)}`)
    .then(r => safeJson(r))
    .then(mats => {
      if (!Array.isArray(mats)) return;
      document.getElementById("stu-materials-list").innerHTML = `<h5>Study Notes</h5>` + mats.map(m => `
        <div class="list-item"><strong>${m.title}</strong> <small>(${m.course_year})</small><br/><a href="${m.resource_link}" target="_blank">Open / Download Notes</a></div>
      `).join("");
    });
}

async function openStudentDoubtRoom(lectureId, subjectName) {
  const res = await fetch(`/api/lectures/${lectureId}/doubts`);
  const data = await safeJson(res);
  const box = document.getElementById("stu-doubt-box");
  box.innerHTML = `
    <h5>Doubt Room: ${subjectName}</h5>
    <form class="form-grid" onsubmit="submitStudentDoubt(event, ${lectureId})">
      <input id="dbt-topic" required placeholder="Topic Name *" />
      <textarea id="dbt-question" required placeholder="Ask your question..."></textarea>
      <button type="submit" class="btn btn-purple btn-sm">Post Doubt</button>
    </form>
    <div style="margin-top:10px;">
      ${(data.doubts || []).map(d => `
        <div class="list-item">
          <b>${d.topic_name}</b>: ${d.question}
          ${d.teacher_reply ? `<div style="color:#059669;margin-top:4px;"><b>Reply:</b> ${d.teacher_reply}</div>` : `<small> • ${d.status}</small>`}
        </div>
      `).join("")}
    </div>
  `;
}

async function submitStudentDoubt(e, lectureId) {
  e.preventDefault();
  await fetch(`/api/lectures/${lectureId}/doubts`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      student_roll: currentStudent.roll_id,
      student_name: currentStudent.name,
      student_class: currentStudent.class_year,
      topic_name: document.getElementById("dbt-topic").value.trim(),
      question: document.getElementById("dbt-question").value.trim()
    })
  });
  await openStudentDoubtRoom(lectureId, "Lecture");
}

function renderFacultyStudentsList(query = "") {
  const q = query.trim().toLowerCase();
  const filtered = q
    ? cachedFacultyStudents.filter(s =>
        (s.full_name || "").toLowerCase().includes(q) ||
        (s.roll_number || "").toLowerCase().includes(q) ||
        (s.class_year || "").toLowerCase().includes(q) ||
        (s.phone || "").toLowerCase().includes(q)
      )
    : cachedFacultyStudents.slice(0, 5);

  const el = document.getElementById("fac-students-list");
  if (!el) return;

  const searchHtml = `
    <input id="fac-stu-search" value="${query.replace(/"/g, "&quot;")}" oninput="renderFacultyStudentsList(this.value)" placeholder="Search Roll No. or Student Name..." style="margin-bottom:8px;" />
    <div style="font-size:11px;color:#64748B;margin-bottom:8px;">Showing ${filtered.length} of ${cachedFacultyStudents.length} students ${q ? "(search active)" : "(Top 5)"}</div>
  `;

  const itemsHtml = filtered.map(s => `
    <div class="list-item"><strong>${s.full_name}</strong> (${s.roll_number})<br/><small>${s.class_year} • ${s.phone}</small></div>
  `).join("") || "<p>No matching students found.</p>";

  el.innerHTML = searchHtml + itemsHtml;
}

async function refreshFacultyWorkspace() {
  if (!currentUser || !authToken) return;
  const catLabel = currentUser.faculty_category || "Faculty";
  document.getElementById("fac-ws-kicker").textContent = `FACULTY WORKSPACE • ${catLabel.toUpperCase()} • ${currentUser.department.toUpperCase()}`;
  document.getElementById("fac-ws-title").textContent = `${currentUser.full_name} — Faculty Dashboard`;

  const [stuRes, lecRes, dbtRes] = await Promise.all([
    fetch("/api/staff/students", { headers: { Authorization: `Bearer ${authToken}` } }),
    fetch(`/api/lectures?department=${encodeURIComponent(currentUser.department)}`),
    fetch("/api/staff/doubts", { headers: { Authorization: `Bearer ${authToken}` } })
  ]);

  if (stuRes.ok) {
    const stuData = await safeJson(stuRes);
    cachedFacultyStudents = stuData.students || [];
    renderFacultyStudentsList(document.getElementById("fac-stu-search")?.value || "");
  }

  if (lecRes.ok) {
    const lecs = await safeJson(lecRes);
    document.getElementById("fac-lectures-list").innerHTML = (lecs || []).map(l => `
      <div class="list-item">
        <strong>${l.subject}</strong> (${l.course_class})<br/><small>${l.time_slot} • ${l.room_no}</small>
        <div style="margin-top:6px;display:flex;gap:6px;">
          <a href="${l.meeting_link}" target="_blank" class="btn btn-purple btn-sm">Start / Join Meet</a>
          <button type="button" class="btn btn-outline btn-sm" onclick="navigator.clipboard?.writeText('${l.meeting_link}')">Copy Link</button>
          <button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="facultyDeleteLecture(${l.id})">Delete</button>
        </div>
      </div>
    `).join("");
  }

  if (dbtRes.ok) {
    const doubts = await safeJson(dbtRes);
    document.getElementById("fac-doubts-list").innerHTML = (doubts || []).map(d => `
      <div class="list-item">
        <b>${d.student_name}</b> (${d.topic_name}): ${d.question}
        ${d.teacher_reply ? `<div style="color:#059669;">Reply: ${d.teacher_reply}</div>` : `
          <div style="display:flex;gap:6px;margin-top:6px;">
            <input id="reply-inp-${d.id}" placeholder="Write reply..." />
            <button type="button" class="btn btn-purple btn-sm" onclick="facultyReplyDoubt(${d.id})">Reply</button>
          </div>
        `}
      </div>
    `).join("") || "<p>No doubts yet.</p>";
  }
}

async function facultyCreateLecture(e) {
  e.preventDefault();
  await fetch("/api/staff/lectures", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      subject: document.getElementById("lec-subject").value.trim(),
      course_class: document.getElementById("lec-class").value.trim(),
      start_time: document.getElementById("lec-start").value.trim(),
      end_time: document.getElementById("lec-end").value.trim(),
      room_no: document.getElementById("lec-room").value.trim(),
      meeting_link: document.getElementById("lec-link").value.trim()
    })
  });
  e.target.reset();
  await refreshFacultyWorkspace();
}

async function facultyDeleteLecture(id) {
  await fetch(`/api/staff/lectures/${id}`, { method: "DELETE", headers: { Authorization: `Bearer ${authToken}` } });
  await refreshFacultyWorkspace();
}

async function facultyMarkAttendance(e) {
  e.preventDefault();
  await fetch("/api/staff/attendance", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      student_roll: document.getElementById("att-roll").value.trim(),
      student_name: document.getElementById("att-name").value.trim(),
      course_class: document.getElementById("att-class").value.trim(),
      attendance_date: document.getElementById("att-date").value.trim(),
      subject: document.getElementById("att-subject").value.trim(),
      status: document.getElementById("att-status").value
    })
  });
  e.target.reset();
  alert("Attendance saved!");
}

async function facultyAddMarks(e) {
  e.preventDefault();
  await fetch("/api/staff/marks", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      student_roll: document.getElementById("mk-roll").value.trim(),
      student_name: document.getElementById("mk-name").value.trim(),
      course_class: document.getElementById("mk-class").value.trim(),
      subject: document.getElementById("mk-subject").value.trim(),
      marks_obtained: Number(document.getElementById("mk-obtained").value),
      max_marks: Number(document.getElementById("mk-max").value || 50)
    })
  });
  e.target.reset();
  alert("Marks saved!");
}

async function facultyCreateAssignment(e) {
  e.preventDefault();
  await fetch("/api/staff/assignments", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      title: document.getElementById("asg-title").value.trim(),
      course_class: document.getElementById("asg-class").value.trim(),
      subject: document.getElementById("asg-subject").value.trim(),
      due_date: document.getElementById("asg-due").value.trim()
    })
  });
  e.target.reset();
  alert("Assignment published!");
}

async function facultyPublishNoteLink(e) {
  e.preventDefault();
  await fetch("/api/staff/materials", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      title: document.getElementById("nt-title").value.trim(),
      course_year: document.getElementById("nt-year").value.trim(),
      subject: document.getElementById("nt-subject").value.trim(),
      resource_link: document.getElementById("nt-link").value.trim(),
      notes_summary: document.getElementById("nt-summary").value.trim()
    })
  });
  e.target.reset();
  alert("Study notes published!");
}

async function facultyUploadNoteFile(e) {
  e.preventDefault();
  const fd = new FormData();
  fd.append("title", document.getElementById("ntf-title").value.trim());
  fd.append("course_year", document.getElementById("ntf-year").value.trim());
  fd.append("subject", document.getElementById("ntf-subject").value.trim());
  fd.append("file", document.getElementById("ntf-file").files[0]);
  await fetch("/api/staff/materials/upload", {
    method: "POST",
    headers: { Authorization: `Bearer ${authToken}` },
    body: fd
  });
  e.target.reset();
  alert("Notes file uploaded!");
}

async function facultyReplyDoubt(doubtId) {
  const val = document.getElementById(`reply-inp-${doubtId}`)?.value.trim();
  if (!val) return;
  await fetch(`/api/staff/doubts/${doubtId}/reply`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ teacher_reply: val })
  });
  await refreshFacultyWorkspace();
}

function renderAdminAdmittedAndInquiries(query = "") {
  const q = query.trim().toLowerCase();
  const admittedAll = cachedAdminInquiries.filter(i => i.status === "Admitted");
  const filteredAdmitted = q
    ? admittedAll.filter(s =>
        (s.full_name || "").toLowerCase().includes(q) ||
        (s.roll_number || "").toLowerCase().includes(q) ||
        (s.ref || "").toLowerCase().includes(q) ||
        (s.class_year || "").toLowerCase().includes(q) ||
        (s.phone || "").toLowerCase().includes(q)
      )
    : admittedAll.slice(0, 5);

  const admEl = document.getElementById("admin-admitted-list");
  if (admEl) {
    admEl.innerHTML = `
      <input id="admin-adm-search" value="${query.replace(/"/g, "&quot;")}" oninput="renderAdminAdmittedAndInquiries(this.value)" placeholder="Search Roll No., Name or Ref ID..." style="margin-bottom:8px;" />
      <div style="font-size:11px;color:#64748B;margin-bottom:8px;">Total Admitted: ${admittedAll.length} • Showing ${filteredAdmitted.length} ${q ? "(search active)" : "(Top 5)"}</div>
      ${filteredAdmitted.map(s => `
        <div class="list-item">
          <div style="display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap;">
            <strong>${s.roll_number || s.ref}</strong> • ${s.full_name}
            <span class="tag-pill" style="background:#DCFCE7;color:#166534;">ADMITTED</span>
          </div>
          <small>Mobile: ${s.phone} • Dept: ${s.department} • Class/Std: ${s.class_year}</small><br/>
          <small>Program: ${s.program || "-"} ${s.previous_percentage ? `• Marks: ${s.previous_percentage}` : ""}</small>
        </div>
      `).join("") || "<p>No admitted students yet.</p>"}
    `;
  }

  const orderedInquiries = [...cachedAdminInquiries].sort((a, b) => {
    const aAdm = (a.status || "").toLowerCase() === "admitted" ? 1 : 0;
    const bAdm = (b.status || "").toLowerCase() === "admitted" ? 1 : 0;
    return aAdm - bAdm || (b.id || 0) - (a.id || 0);
  });

  const filteredInqs = q
    ? orderedInquiries.filter(i =>
        (i.full_name || "").toLowerCase().includes(q) ||
        (i.ref || "").toLowerCase().includes(q) ||
        (i.roll_number || "").toLowerCase().includes(q) ||
        (i.phone || "").toLowerCase().includes(q) ||
        (i.class_year || "").toLowerCase().includes(q) ||
        (i.department || "").toLowerCase().includes(q)
      )
    : orderedInquiries.slice(0, 5);

  const inqEl = document.getElementById("admin-inquiries-list");
  if (inqEl) {
    inqEl.innerHTML = `
      <input id="admin-inq-search" value="${query.replace(/"/g, "&quot;")}" oninput="renderAdminAdmittedAndInquiries(this.value)" placeholder="Search Student Name, Ref ID, Mobile or Roll No..." style="margin-bottom:8px;" />
      <div style="font-size:11px;color:#64748B;margin-bottom:8px;">Total Records: ${orderedInquiries.length} • Showing ${filteredInqs.length} ${q ? "(search active)" : "(Top 5, Pending First)"}</div>
      ${filteredInqs.map(i => {
        const isAdmitted = (i.status || "").toLowerCase() === "admitted";
        return `
        <div class="list-item">
          <div style="display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap;">
            <strong>${i.full_name}</strong>
            <span class="tag-pill" style="${isAdmitted ? "background:#DCFCE7;color:#166534;" : "background:#FEF3C7;color:#92400E;"}">${isAdmitted ? "ADMITTED" : i.status}</span>
          </div>
          <small><b>Ref:</b> ${i.ref || "N/A"} • <b>Mobile:</b> ${i.phone || "-"}</small><br/>
          <small><b>Dept:</b> ${i.department || "-"} • <b>Class/Std:</b> ${i.class_year || "-"} • <b>Program:</b> ${i.program || "-"}</small>
          ${(i.previous_percentage || i.message) ? `<br/><small><b>Percentage:</b> ${i.previous_percentage || "-"} • <b>Message:</b> ${i.message || "-"}</small>` : ""}
          ${i.roll_number ? `<div><small style="color:#166534;"><b>Roll No:</b> ${i.roll_number}</small></div>` : ""}

          <div class="form-row-2" style="margin-top:8px;">
            <input id="inq-edit-name-${i.id}" value="${(i.full_name || "").replace(/"/g, "&quot;")}" placeholder="Student Name" />
            <input id="inq-edit-phone-${i.id}" value="${(i.phone || "").replace(/"/g, "&quot;")}" placeholder="Mobile" />
          </div>
          <div class="form-row-2" style="margin-top:6px;">
            <input id="inq-edit-year-${i.id}" value="${(i.class_year || "").replace(/"/g, "&quot;")}" placeholder="Class / Std" />
            <select id="inq-edit-status-${i.id}">
              <option value="Pending Verification" ${i.status === "Pending Verification" ? "selected" : ""}>Pending Verification</option>
              <option value="Pending Review" ${i.status === "Pending Review" ? "selected" : ""}>Pending Review</option>
              <option value="Docs Verified" ${i.status === "Docs Verified" ? "selected" : ""}>Docs Verified</option>
              <option value="Admitted" ${i.status === "Admitted" ? "selected" : ""}>Admitted</option>
              <option value="Rejected" ${i.status === "Rejected" ? "selected" : ""}>Rejected</option>
            </select>
          </div>
          <div style="display:flex;gap:6px;margin-top:6px;">
            <input id="inq-edit-remark-${i.id}" value="${(i.admin_remark || "").replace(/"/g, "&quot;")}" placeholder="Verification / Admin remark" />
            <button type="button" class="btn btn-outline btn-sm" onclick="adminEditInquiry(${i.id})">Save Edit</button>
          </div>

          <div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap;">
            <button type="button" class="btn btn-purple btn-sm" onclick="adminUpdateInquiryStatus(${i.id}, 'Admitted')">Approve &amp; Roll No.</button>
            <button type="button" class="btn btn-outline btn-sm" onclick="adminPromoteYear(${i.id}, '${(i.class_year || "").replace(/'/g, "\\'")}')">Promote Class</button>
          </div>
        </div>
      `;
      }).join("")}
    `;
  }
}

async function adminEditInquiry(id) {
  const fullName = document.getElementById(`inq-edit-name-${id}`)?.value.trim();
  const phone = document.getElementById(`inq-edit-phone-${id}`)?.value.trim();
  const classYear = document.getElementById(`inq-edit-year-${id}`)?.value.trim();
  const status = document.getElementById(`inq-edit-status-${id}`)?.value;
  const remark = document.getElementById(`inq-edit-remark-${id}`)?.value.trim();

  const res = await fetch(`/api/admin/inquiries/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      full_name: fullName,
      phone,
      class_year: classYear,
      status,
      admin_remark: remark
    })
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Failed to update student/inquiry details");
    return;
  }
  alert(`Updated (${data.status})${data.roll_number ? ` • Roll No: ${data.roll_number}` : ""}`);
  await refreshAdminWorkspace();
}

function renderAdminStaffAndPasswordBox(query = "") {
  const q = query.trim().toLowerCase();
  const filteredStaff = q
    ? cachedAdminStaff.filter(u =>
        (u.full_name || "").toLowerCase().includes(q) ||
        (u.email || "").toLowerCase().includes(q) ||
        (u.department || "").toLowerCase().includes(q) ||
        (u.faculty_category || "").toLowerCase().includes(q) ||
        (u.phone || "").toLowerCase().includes(q) ||
        String(u.id).includes(q)
      )
    : cachedAdminStaff.slice(0, 5);

  const el = document.getElementById("admin-staff-list");
  if (!el) return;

  const catOptions = (nameVal) => {
    const base = facultyCategoriesCache.length ? facultyCategoriesCache : FALLBACK_FACULTY_CATEGORIES;
    const names = base.map(c => c.name);
    if (nameVal && !names.includes(nameVal)) names.unshift(nameVal);
    return names.map(n => `<option value="${n}" ${n === nameVal ? "selected" : ""}>${n}</option>`).join("");
  };

  el.innerHTML = `
    <div class="list-item" style="background:#FAF5FF;border-color:#DDD6FE;">
      <strong>Set Password by Student Roll No. or Faculty ID / Email</strong>
      <div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap;">
        <input id="quick-reset-id" placeholder="Student Roll No. or Faculty ID/Email" style="flex:1;min-width:160px;" />
        <input id="quick-reset-pass" type="password" placeholder="New password / mobile" style="flex:1;min-width:140px;" />
        <button type="button" class="btn btn-gold btn-sm" onclick="adminQuickSetPasswordById()">Set Password</button>
      </div>
    </div>

    <input id="admin-stf-search" value="${query.replace(/"/g, "&quot;")}" oninput="renderAdminStaffAndPasswordBox(this.value)" placeholder="Search Teacher Name, ID, Email or Dept..." style="margin-bottom:8px;" />
    <div style="font-size:11px;color:#64748B;margin-bottom:8px;">Showing ${filteredStaff.length} of ${cachedAdminStaff.length} teachers/staff ${q ? "(search active)" : "(Top 5)"}</div>

    ${filteredStaff.map(u => `
      <div class="list-item">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
          <div>
            <strong>${u.full_name}</strong> (ID: #${u.id}) • <span class="tag-pill">${u.faculty_category || u.role}</span><br/>
            <small><b>Email:</b> ${u.email} • <b>Mobile:</b> ${u.phone || "-"} • <b>Role:</b> ${u.role}</small>
          </div>
          ${u.email !== currentUser.email ? `<button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteStaff(${u.id})">Delete</button>` : ""}
        </div>

        <div class="form-row-2" style="margin-top:8px;">
          <input id="edit-stf-name-${u.id}" value="${(u.full_name || "").replace(/"/g, "&quot;")}" placeholder="Teacher Name" />
          <input id="edit-stf-phone-${u.id}" value="${(u.phone || "").replace(/"/g, "&quot;")}" placeholder="Mobile" />
        </div>
        <div class="form-row-2" style="margin-top:6px;">
          <select id="edit-stf-role-${u.id}">
            <option value="faculty" ${u.role === "faculty" ? "selected" : ""}>Faculty (Teacher)</option>
            <option value="admin" ${u.role === "admin" ? "selected" : ""}>Admin</option>
          </select>
          <select id="edit-stf-cat-${u.id}">
            ${catOptions(u.faculty_category || "Assistant Professor")}
          </select>
        </div>
        <div style="display:flex;gap:6px;margin-top:6px;">
          <input id="edit-stf-dept-${u.id}" value="${(u.department || "").replace(/"/g, "&quot;")}" placeholder="Department" />
          <button type="button" class="btn btn-purple btn-sm" onclick="adminSaveStaffChanges(${u.id})">Save Changes</button>
        </div>

        <div style="display:flex;gap:6px;margin-top:6px;">
          <input id="new-stf-pass-${u.id}" type="password" placeholder="New password (min 6 chars)" />
          <button type="button" class="btn btn-gold btn-sm" onclick="adminSetStaffPassword(${u.id})">Set Password</button>
        </div>
      </div>
    `).join("")}
  `;
}

async function adminSaveStaffChanges(staffId) {
  const payload = {
    full_name: document.getElementById(`edit-stf-name-${staffId}`)?.value.trim(),
    phone: document.getElementById(`edit-stf-phone-${staffId}`)?.value.trim(),
    role: document.getElementById(`edit-stf-role-${staffId}`)?.value,
    faculty_category: document.getElementById(`edit-stf-cat-${staffId}`)?.value,
    department: document.getElementById(`edit-stf-dept-${staffId}`)?.value.trim()
  };
  const res = await fetch(`/api/admin/staff/${staffId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify(payload)
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Failed to update teacher details");
    return;
  }
  alert("Teacher details update ho gaye!");
  await refreshAdminWorkspace();
}

async function refreshAdminWorkspace() {
  if (!currentUser || !authToken) return;
  await Promise.all([loadAcademicClasses(), loadFacultyCategories()]);

  const headers = { Authorization: `Bearer ${authToken}` };
  const [ovRes, stfRes, inqRes, notRes, calRes, evRes] = await Promise.all([
    fetch("/api/admin/overview", { headers }),
    fetch("/api/admin/staff", { headers }),
    fetch("/api/admin/inquiries", { headers }),
    fetch("/api/notices"),
    fetch("/api/calendar"),
    fetch("/api/events")
  ]);

  if (ovRes.ok) {
    const ov = await safeJson(ovRes);
    document.getElementById("admin-kpi-row").innerHTML = `
      <div class="kpi-item"><strong>${ov.total_admitted_students ?? 0}</strong><span>Total Admitted Students</span></div>
      <div class="kpi-item"><strong>${ov.pending_admissions ?? 0}</strong><span>Pending Admissions</span></div>
      <div class="kpi-item"><strong>${ov.active_staff ?? 0}</strong><span>Active Staff</span></div>
      <div class="kpi-item"><strong>${ov.open_doubts ?? 0}</strong><span>Open Doubts</span></div>
    `;
  }

  if (stfRes.ok) {
    cachedAdminStaff = (await safeJson(stfRes)) || [];
    renderAdminStaffAndPasswordBox(document.getElementById("admin-stf-search")?.value || "");
  }

  if (inqRes.ok) {
    cachedAdminInquiries = (await safeJson(inqRes)) || [];
    renderAdminAdmittedAndInquiries(
      document.getElementById("admin-adm-search")?.value ||
      document.getElementById("admin-inq-search")?.value ||
      ""
    );
  }

  if (notRes.ok) {
    const notices = await safeJson(notRes);
    document.getElementById("admin-notices-list").innerHTML = (notices || []).map(n => `
      <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;">
        <span><b>${n.title}</b> (${n.category})</span>
        <button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteNotice(${n.id})">Delete</button>
      </div>
    `).join("");
  }

  if (calRes.ok) {
    const cals = await safeJson(calRes);
    document.getElementById("admin-calendar-list").innerHTML = (cals || []).map(c => `
      <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;">
        <span><b>${c.event_date}:</b> ${c.title}</span>
        <button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteCalendar(${c.id})">Delete</button>
      </div>
    `).join("");
  }

  if (evRes.ok) {
    const evs = await safeJson(evRes);
    document.getElementById("admin-events-list").innerHTML = (evs || []).map(ev => `
      <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;">
        <span><b>${ev.title}</b></span>
        <button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteEvent(${ev.id})">Delete</button>
      </div>
    `).join("");
  }
}

async function adminQuickSetPasswordById() {
  const idVal = document.getElementById("quick-reset-id")?.value.trim() || "";
  const passVal = document.getElementById("quick-reset-pass")?.value.trim() || "";
  if (!idVal || passVal.length < 4) {
    alert("Student Roll No. / Faculty ID ya Email aur valid new password daalein.");
    return;
  }

  if (idVal.includes("@") || /^\d+$/.test(idVal)) {
    const matchedStaff = cachedAdminStaff.find(
      u => u.email.toLowerCase() === idVal.toLowerCase() || String(u.id) === idVal.replace(/^#/, "")
    );
    if (!matchedStaff) {
      alert("Faculty ID ya Email nahi mila.");
      return;
    }
    const res = await fetch(`/api/admin/staff/${matchedStaff.id}/password`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
      body: JSON.stringify({ new_password: passVal })
    });
    const data = await safeJson(res);
    if (!res.ok) {
      alert(data.detail || "Faculty password update failed");
      return;
    }
    alert(`Faculty (${matchedStaff.email}) password update ho gaya!`);
    return;
  }

  const res = await fetch("/api/admin/students/password", {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ roll_number: idVal, new_password: passVal })
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Student password update failed");
    return;
  }
  alert(`Student (${data.roll_number}) password/mobile update ho gaya!`);
  await refreshAdminWorkspace();
}

async function adminCreateStaff(e) {
  e.preventDefault();
  const res = await fetch("/api/admin/staff", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      full_name: document.getElementById("stf-name").value.trim(),
      email: document.getElementById("stf-email").value.trim(),
      phone: document.getElementById("stf-phone").value.trim(),
      password: document.getElementById("stf-pass").value.trim(),
      role: document.getElementById("stf-role").value,
      faculty_category: document.getElementById("staff-category")?.value || "Assistant Professor",
      department: document.getElementById("stf-dept").value.trim()
    })
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Failed to create staff");
    return;
  }
  e.target.reset();
  await refreshAdminWorkspace();
}

async function adminSetStaffPassword(staffId) {
  const inp = document.getElementById(`new-stf-pass-${staffId}`);
  const newPassword = inp?.value.trim() || "";
  if (newPassword.length < 6) {
    alert("Kam se kam 6 characters ka password daalein.");
    return;
  }
  const res = await fetch(`/api/admin/staff/${staffId}/password`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ new_password: newPassword })
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Password update failed");
    return;
  }
  inp.value = "";
  alert("Password update ho gaya!");
}

async function adminDeleteStaff(staffId) {
  const res = await fetch(`/api/admin/staff/${staffId}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${authToken}` }
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Delete failed");
    return;
  }
  await refreshAdminWorkspace();
}

async function adminDirectEnroll(e) {
  e.preventDefault();
  const [dept, code] = document.getElementById("denr-dept").value.split("|");
  const clsYear = document.getElementById("adm-direct-year").value || "1st Std";
  const fullName = document.getElementById("denr-name").value.trim();
  const phone = document.getElementById("denr-phone").value.trim();

  try {
    const createRes = await fetch("/api/inquiries", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        full_name: fullName,
        phone,
        department: dept,
        dept_code: code,
        class_year: clsYear,
        program: `${dept} (${clsYear})`
      })
    });
    const created = await safeJson(createRes);
    if (!createRes.ok || !created.id) {
      alert(created.detail || "Direct enroll failed while creating student record.");
      return;
    }

    const patchRes = await fetch(`/api/admin/inquiries/${created.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
      body: JSON.stringify({ status: "Admitted", class_year: clsYear })
    });
    const patched = await safeJson(patchRes);
    if (!patchRes.ok) {
      alert(patched.detail || "Record created, but admission approval failed.");
      return;
    }

    e.target.reset();
    alert(`Direct enrolled ${fullName}! Roll No.: ${patched.roll_number || "Generated"}`);
    await refreshAdminWorkspace();
  } catch {
    alert("Network error during direct enrollment.");
  }
}

async function adminUpdateInquiryStatus(id, status) {
  const res = await fetch(`/api/admin/inquiries/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ status })
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Failed to update admission status");
    return;
  }
  if (data.roll_number) {
    alert(`Status: ${data.status} • Roll No.: ${data.roll_number}`);
  }
  await refreshAdminWorkspace();
}

async function adminPromoteYear(id, currentYear) {
  const ordered = academicClassesCache.map(c => c.name);
  const idx = ordered.findIndex(n => n.toLowerCase() === (currentYear || "").toLowerCase());
  const nextYear = (idx >= 0 && idx + 1 < ordered.length) ? ordered[idx + 1] : "Promoted";
  const res = await fetch(`/api/admin/inquiries/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ status: "Admitted", class_year: nextYear })
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Failed to promote class");
    return;
  }
  await refreshAdminWorkspace();
}

function adminExportCsv() {
  fetch("/api/admin/inquiries/export.csv", { headers: { Authorization: `Bearer ${authToken}` } })
    .then(r => r.blob())
    .then(blob => {
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "bgc_admissions_students.csv";
      a.click();
    });
}

async function adminCreateNotice(e) {
  e.preventDefault();
  await fetch("/api/staff/notices", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      title: document.getElementById("not-title").value.trim(),
      category: document.getElementById("not-cat").value,
      description: document.getElementById("not-desc").value.trim()
    })
  });
  e.target.reset();
  await refreshAdminWorkspace();
}

async function adminDeleteNotice(id) {
  await fetch(`/api/admin/notices/${id}`, { method: "DELETE", headers: { Authorization: `Bearer ${authToken}` } });
  await refreshAdminWorkspace();
}

async function adminCreateCalendar(e) {
  e.preventDefault();
  await fetch("/api/admin/calendar", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      event_date: document.getElementById("cal-date").value.trim(),
      event_type: document.getElementById("cal-type").value.trim(),
      title: document.getElementById("cal-title").value.trim(),
      details: document.getElementById("cal-details").value.trim()
    })
  });
  e.target.reset();
  await refreshAdminWorkspace();
}

async function adminDeleteCalendar(id) {
  await fetch(`/api/admin/calendar/${id}`, { method: "DELETE", headers: { Authorization: `Bearer ${authToken}` } });
  await refreshAdminWorkspace();
}

async function adminUploadEvent(e) {
  e.preventDefault();
  const fd = new FormData();
  fd.append("title", document.getElementById("ev-title").value.trim());
  fd.append("tag", document.getElementById("ev-tag").value.trim());
  fd.append("description", document.getElementById("ev-desc").value.trim());
  fd.append("file", document.getElementById("ev-file").files[0]);
  await fetch("/api/admin/events/upload", {
    method: "POST",
    headers: { Authorization: `Bearer ${authToken}` },
    body: fd
  });
  e.target.reset();
  await refreshAdminWorkspace();
}

async function adminDeleteEvent(id) {
  await fetch(`/api/admin/events/${id}`, { method: "DELETE", headers: { Authorization: `Bearer ${authToken}` } });
  await refreshAdminWorkspace();
}

async function appendChatMessage(text, sender = "bot") {
  const box = document.getElementById("chat-messages");
  if (!box) return;
  const div = document.createElement("div");
  div.className = `chat-msg ${sender}`;
  div.textContent = text;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

async function sendQuickPrompt(prompt) {
  toggleChatDrawer(true);
  appendChatMessage(prompt, "user");
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: prompt, history: [] })
  });
  const data = await safeJson(res);
  appendChatMessage(data.reply || data.response || "Please contact BGC office for details.", "bot");
}

async function sendChatMessage(e) {
  e.preventDefault();
  const inp = document.getElementById("chat-input");
  const text = inp.value.trim();
  if (!text) return;
  inp.value = "";
  appendChatMessage(text, "user");
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: text, history: [] })
  });
  const data = await safeJson(res);
  appendChatMessage(data.reply || data.response || "Unable to respond right now.", "bot");
}

document.addEventListener("DOMContentLoaded", async () => {
  renderClassDropdownsAndList();
  renderFacultyCategoryDropdownAndList();
  renderHeaderControls();
  await Promise.all([
    loadAcademicClasses(),
    loadFacultyCategories(),
    loadEvents(),
    loadCalendar(),
    loadNotices("ALL")
  ]);
  if (currentUser || currentStudent) {
    await openActiveWorkspace();
  }
});
