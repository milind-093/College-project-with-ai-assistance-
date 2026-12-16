let authToken = localStorage.getItem("bgc_token") || "";
let currentUser = JSON.parse(localStorage.getItem("bgc_user") || "null");
let currentStudent = JSON.parse(localStorage.getItem("bgc_student") || "null");
let currentStudentSecret = sessionStorage.getItem("bgc_stu_secret") || "";
let activeNoticeCategory = "ALL";
let studentLectureScope = "std";
let cachedStudentAcademics = null;
let cachedStudentLectures = [];
let academicClassesCache = [];
let facultyCategoriesCache = [];
let chatHistory = [];
let deferredInstallPrompt = null;

let cachedFacultyStudents = [];
let cachedFacultySubmissions = [];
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

window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  deferredInstallPrompt = e;
  const btn = document.getElementById("install-pwa-btn");
  if (btn) btn.textContent = "📲 Install App";
});

window.addEventListener("appinstalled", () => {
  deferredInstallPrompt = null;
  const btn = document.getElementById("install-pwa-btn");
  if (btn) btn.textContent = "✅ App Installed";
});

async function triggerPwaInstall() {
  if (deferredInstallPrompt) {
    deferredInstallPrompt.prompt();
    const choice = await deferredInstallPrompt.userChoice;
    if (choice && choice.outcome === "accepted") {
      deferredInstallPrompt = null;
    }
    return;
  }
  document.getElementById("pwa-install-modal")?.classList.remove("hidden");
}

function closePwaInstallModal() {
  document.getElementById("pwa-install-modal")?.classList.add("hidden");
}

function escapeHtml(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function safeUrl(url) {
  const raw = String(url ?? "").trim();
  if (!raw) return "#";
  if (raw.startsWith("/") && !raw.startsWith("//")) return raw;
  try {
    const parsed = new URL(raw, window.location.origin);
    if (parsed.protocol === "https:" || parsed.protocol === "http:") {
      return parsed.href;
    }
  } catch {
    return "#";
  }
  return "#";
}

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
  const fab = document.getElementById("bg-ai-fab");
  const statusEl = document.getElementById("bg-ai-status");
  if (!drawer) return;

  const shouldOpen = typeof open === "boolean" ? open : drawer.classList.contains("hidden");
  drawer.classList.toggle("hidden", !shouldOpen);
  if (backdrop) backdrop.classList.toggle("hidden", !shouldOpen);
  if (fab) fab.classList.toggle("hidden", shouldOpen);

  if (shouldOpen) {
    if (statusEl) statusEl.textContent = "BG-AI Assistant open • Ask anything about BGC Sangvi";
    setTimeout(() => document.getElementById("chat-input")?.focus(), 50);
  }
}

function clearChatHistory() {
  chatHistory = [];
  const box = document.getElementById("chat-messages");
  if (box) {
    box.innerHTML = `<div class="chat-msg bot">Namaskar! Ask me about Baburaoji Gholap College admissions, courses, scholarships, or exam schedules in English, Hindi, or Marathi.</div>`;
  }
}

function executeAiAction(action) {
  if (!action || !action.type) return;
  if (action.type === "open_login") {
    toggleChatDrawer(false);
    openLoginModal();
    return;
  }
  if (action.type === "scroll_section" && action.target) {
    backToHome();
    toggleChatDrawer(false);
    setTimeout(() => {
      document.getElementById(action.target)?.scrollIntoView({ behavior: "smooth" });
    }, 80);
  }
}

function renderHeaderControls() {
  const box = document.getElementById("header-auth-controls");
  if (!box) return;
  if (currentUser) {
    box.innerHTML = `
      <span class="session-badge">${escapeHtml(currentUser.full_name)} (${escapeHtml((currentUser.role || "").toUpperCase())})</span>
      <button type="button" class="btn btn-gold btn-sm" onclick="openActiveWorkspace()">Dashboard</button>
      <button type="button" class="btn btn-outline-light btn-sm" onclick="logoutSession()">Logout</button>
    `;
  } else if (currentStudent) {
    box.innerHTML = `
      <span class="session-badge">${escapeHtml(currentStudent.name)} (${escapeHtml(currentStudent.roll_id)})</span>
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
  currentStudentSecret = "";
  localStorage.removeItem("bgc_token");
  localStorage.removeItem("bgc_user");
  localStorage.removeItem("bgc_student");
  sessionStorage.removeItem("bgc_stu_secret");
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
      currentStudentSecret = "";
      localStorage.setItem("bgc_token", authToken);
      localStorage.setItem("bgc_user", JSON.stringify(currentUser));
      localStorage.removeItem("bgc_student");
      sessionStorage.removeItem("bgc_stu_secret");
    } else {
      currentStudent = data.student;
      currentStudentSecret = secret;
      currentUser = null;
      authToken = "";
      localStorage.setItem("bgc_student", JSON.stringify(currentStudent));
      sessionStorage.setItem("bgc_stu_secret", currentStudentSecret);
      localStorage.removeItem("bgc_user");
      localStorage.removeItem("bgc_token");
    }
    renderHeaderControls();
    await openActiveWorkspace();
  } catch {
    setLoginError("Unable to reach the server. Please check if backend service is running.");
  }
}

async function submitStudentPasswordChange(e) {
  e.preventDefault();
  const msgEl = document.getElementById("stu-pass-msg");
  const newPass = document.getElementById("stu-new-pass")?.value.trim() || "";
  const confirmPass = document.getElementById("stu-confirm-pass")?.value.trim() || "";

  if (newPass.length < 6) {
    if (msgEl) msgEl.innerHTML = `<span style="color:#DC2626;">Password must be at least 6 characters.</span>`;
    return;
  }
  if (newPass !== confirmPass) {
    if (msgEl) msgEl.innerHTML = `<span style="color:#DC2626;">New password and confirmation do not match.</span>`;
    return;
  }
  if (!currentStudent || !currentStudentSecret) {
    if (msgEl) msgEl.innerHTML = `<span style="color:#DC2626;">Please log in again to update your password.</span>`;
    return;
  }

  const res = await fetch("/api/student/change-password", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      roll_number: currentStudent.roll_id,
      current_secret: currentStudentSecret,
      new_password: newPass
    })
  });
  const data = await safeJson(res);
  if (!res.ok) {
    if (msgEl) msgEl.innerHTML = `<span style="color:#DC2626;">${escapeHtml(data.detail || "Password update failed")}</span>`;
    return;
  }

  currentStudentSecret = newPass;
  currentStudent.must_change_password = false;
  sessionStorage.setItem("bgc_stu_secret", currentStudentSecret);
  localStorage.setItem("bgc_student", JSON.stringify(currentStudent));
  e.target.reset();
  if (msgEl) msgEl.innerHTML = `<span style="color:#065F46;">${escapeHtml(data.message || "Password updated.")}</span>`;
  await refreshStudentWorkspace();
}

function printStudentReportCard() {
  const acad = cachedStudentAcademics;
  if (!acad || !acad.student) return;
  const s = acad.student;
  const avgMarks = acad.marks.length
    ? (acad.marks.reduce((acc, m) => acc + (m.marks_obtained / m.max_marks) * 100, 0) / acad.marks.length).toFixed(1)
    : "0.0";

  const win = window.open("", "_blank", "width=760,height=640");
  if (!win) return;
  win.document.write(`
    <html><head><title>BGC Student Pass & Summary - ${escapeHtml(s.roll_id)}</title>
    <style>body{font-family:Arial,sans-serif;padding:24px;color:#111}table{width:100%;border-collapse:collapse;margin-top:12px}th,td{border:1px solid #ccc;padding:8px;text-align:left}</style>
    </head><body>
      <h2>PDEA's Baburaoji Gholap College, Sangvi</h2>
      <p><strong>Student:</strong> ${escapeHtml(s.name)} | <strong>Roll ID:</strong> ${escapeHtml(s.roll_id)} | <strong>Class:</strong> ${escapeHtml(s.class_year)} | <strong>Dept:</strong> ${escapeHtml(s.department)}</p>
      <p><strong>Attendance:</strong> ${escapeHtml(acad.attendance.percentage)}% (${Number(acad.attendance.present)}/${Number(acad.attendance.total)}) | <strong>Internal Avg:</strong> ${escapeHtml(avgMarks)}%</p>
      <h4>Marks Record</h4>
      <table><thead><tr><th>Subject</th><th>Exam</th><th>Score</th></tr></thead><tbody>
        ${acad.marks.map(m => `<tr><td>${escapeHtml(m.subject)}</td><td>${escapeHtml(m.exam_type)}</td><td>${escapeHtml(m.marks_obtained)} / ${escapeHtml(m.max_marks)}</td></tr>`).join("") || "<tr><td colspan='3'>No marks recorded</td></tr>"}
      </tbody></table>
    </body></html>
  `);
  win.document.close();
  win.print();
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
    msg.textContent = data.message || "6-digit OTP sent to your registered email address.";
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
    .map(c => `<option value="${escapeHtml(c.name)}">${escapeHtml(c.name)} — ${escapeHtml(c.subject)}</option>`)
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
          <strong>${escapeHtml(c.name)}</strong> • <span>${escapeHtml(c.subject)}</span><br/>
          <small style="color:#6D28D9;">Teacher Screen: ${escapeHtml(c.teacher_screen)}</small>
        </div>
        ${c.id ? `<button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteClass(${Number(c.id)})">Delete</button>` : ""}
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
    sel.innerHTML = facultyCategoriesCache.map(r => `<option value="${escapeHtml(r.name)}">${escapeHtml(r.name)}</option>`).join("");
  }

  const listEl = document.getElementById("ws-faculty-categories-list");
  if (listEl) {
    listEl.innerHTML = facultyCategoriesCache.map(r => `
      <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px;">
        <div><strong>${escapeHtml(r.name)}</strong><br/><small style="color:#64748B;">${escapeHtml(r.description || "")}</small></div>
        ${r.id ? `<button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteFacultyCategory(${Number(r.id)})">Delete</button>` : ""}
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
    const heroImgUrl = safeUrl(hero.image_url);
    if (banner) {
      banner.style.backgroundImage = `linear-gradient(90deg, rgba(24,14,52,0.88), rgba(24,14,52,0.45)), url('${escapeHtml(heroImgUrl)}')`;
      banner.innerHTML = `
        <div class="hero-content">
          <div class="hero-tag">${escapeHtml(hero.tag || "CAMPUS HIGHLIGHT")}</div>
          <h2>${escapeHtml(hero.title)}</h2>
          <p>${escapeHtml(hero.description || "")}</p>
          <div style="display:flex;gap:10px;flex-wrap:wrap;">
            <a href="#events-gallery-section" class="btn btn-gold">VIEW CAMPUS EVENTS →</a>
            <button type="button" class="btn btn-outline-light" onclick="triggerPwaInstall()">📲 Download Mobile App</button>
          </div>
        </div>
      `;
    }
  }
  const grid = document.getElementById("events-grid");
  if (grid) {
    grid.innerHTML = rows.map(ev => {
      const imgUrl = safeUrl(ev.image_url);
      return `
      <div class="event-card">
        <img src="${escapeHtml(imgUrl)}" alt="${escapeHtml(ev.title)}" />
        <div class="event-body">
          <span class="tag-pill">${escapeHtml(ev.tag || "Event")}</span>
          <h4>${escapeHtml(ev.title)}</h4>
          <p>${escapeHtml(ev.description || "")}</p>
          <a href="${escapeHtml(imgUrl)}" download class="btn btn-outline btn-sm">↓ Download Photo</a>
        </div>
      </div>
    `;
    }).join("");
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
        <strong>${escapeHtml(c.event_date)} • ${escapeHtml(c.event_type)}</strong>
        <div>${escapeHtml(c.title)}</div>
        <small>${escapeHtml(c.details || "")}</small>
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
    el.innerHTML = rows.map(n => {
      const fileLink = n.file_url ? safeUrl(n.file_url) : "";
      return `
      <div class="info-card">
        <span class="tag-pill">${escapeHtml(n.category)} • ${escapeHtml(n.badge || "NEW")}</span>
        <h4>${escapeHtml(n.title)}</h4>
        <p>${escapeHtml(n.description)}</p>
        ${fileLink && fileLink !== "#" ? `<div style="margin-top:8px;"><a href="${escapeHtml(fileLink)}" target="_blank" rel="noopener noreferrer" class="btn btn-outline btn-sm">📄 View Circular Attachment</a></div>` : ""}
      </div>
    `;
    }).join("");
  }
}

function filterNotices(cat, btn) {
  document.querySelectorAll("#notices-section .chip").forEach(c => c.classList.remove("active"));
  if (btn) btn.classList.add("active");
  loadNotices(cat);
}

async function trackAdmissionStatus() {
  const refVal = document.getElementById("track-ref")?.value.trim() || "";
  const phoneVal = document.getElementById("track-phone")?.value.trim() || "";
  const box = document.getElementById("track-result");
  if (!refVal || !phoneVal) {
    if (box) box.innerHTML = `<span style="color:#DC2626;">Please enter both Reference ID and Registered Mobile Number.</span>`;
    return;
  }
  const res = await fetch(`/api/admissions/track?ref_id=${encodeURIComponent(refVal)}&phone=${encodeURIComponent(phoneVal)}`);
  const data = await safeJson(res);
  if (!res.ok) {
    box.innerHTML = `<span style="color:#DC2626;">${escapeHtml(data.detail || "Not found")}</span>`;
    return;
  }
  box.innerHTML = `
    <strong>${escapeHtml(data.full_name)}</strong> (${escapeHtml(data.ref_id)}) — <b>${escapeHtml(data.status)}</b><br/>
    Class/Program: ${escapeHtml(data.class_year)} • ${escapeHtml(data.program)}
    ${data.roll_number ? `<br/><b>Roll ID:</b> ${escapeHtml(data.roll_number)}` : ""}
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
      if (fb) fb.innerHTML = `<span style="color:#065F46;">Application submitted! Reference ID: <strong>${escapeHtml(data.application_ref)}</strong></span>`;
    } else {
      const detailText = Array.isArray(data.detail)
        ? data.detail.map(err => `${err.loc?.slice(-1)[0] || "field"}: ${err.msg}`).join(" • ")
        : (data.detail || `Submission failed (HTTP ${res.status})`);
      if (fb) fb.innerHTML = `<span style="color:#DC2626;font-weight:600;">${escapeHtml(detailText)}</span>`;
    }
  } catch {
    if (fb) fb.innerHTML = `<span style="color:#DC2626;font-weight:600;">Network error while submitting application.</span>`;
  }
}

async function refreshStudentWorkspace() {
  if (!currentStudent) return;
  if (!currentStudentSecret) {
    logoutSession();
    openLoginModal();
    setLoginError("Please sign in again to access your student records.");
    return;
  }

  document.getElementById("stu-ws-kicker").textContent = `STUDENT PORTAL • ${(currentStudent.department || "").toUpperCase()}`;
  document.getElementById("stu-ws-title").textContent = `${currentStudent.name} (${currentStudent.roll_id})`;

  const [acadRes, lecRes] = await Promise.all([
    fetch(`/api/student/academics?roll_id=${encodeURIComponent(currentStudent.roll_id)}&secret=${encodeURIComponent(currentStudentSecret)}`),
    fetch(`/api/lectures?department=${encodeURIComponent(currentStudent.department || "")}`)
  ]);
  if (acadRes.status === 401) {
    logoutSession();
    openLoginModal();
    setLoginError("Student session expired or password changed. Please sign in again.");
    return;
  }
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

  const forceBanner = document.getElementById("stu-force-pass-banner");
  if (forceBanner) {
    forceBanner.classList.toggle("hidden", !Boolean(s.must_change_password));
  }

  document.getElementById("stu-digital-pass").innerHTML = `
    <div>
      <div class="pass-kicker">PDEA'S BABURAOJI GHOLAP COLLEGE • DIGITAL STUDENT PASS</div>
      <h3>${escapeHtml(s.name)}</h3>
      <p>Roll ID: ${escapeHtml(s.roll_id)} • Dept: ${escapeHtml(s.department)} • Class/Std: ${escapeHtml(s.class_year)} ${clsInfo ? `(${escapeHtml(clsInfo.subject)})` : ""}</p>
    </div>
    <span class="pass-badge">Std: ${escapeHtml(s.class_year)}</span>
  `;

  const avgMarks = acad.marks.length
    ? (acad.marks.reduce((acc, m) => acc + (m.marks_obtained / m.max_marks) * 100, 0) / acad.marks.length).toFixed(1)
    : "0.0";

  document.getElementById("stu-kpi-row").innerHTML = `
    <div class="kpi-item"><strong>${escapeHtml(acad.attendance.percentage)}%</strong><span>Attendance (${Number(acad.attendance.present)}/${Number(acad.attendance.total)})</span></div>
    <div class="kpi-item"><strong>${escapeHtml(avgMarks)}%</strong><span>Internal / Practical Avg</span></div>
    <div class="kpi-item"><strong>${Number(acad.assignments.length)}</strong><span>Active Assignments</span></div>
    <div class="kpi-item"><strong>${Number(cachedStudentLectures.length)}</strong><span>Live Class Call Rooms</span></div>
  `;

  const filteredLectures = studentLectureScope === "std"
    ? cachedStudentLectures.filter(l => (l.course_class || "").toLowerCase().includes((s.class_year || "").toLowerCase()))
    : cachedStudentLectures;
  const listToShow = filteredLectures.length ? filteredLectures : cachedStudentLectures;

  document.getElementById("stu-lectures-list").innerHTML = listToShow.map(l => {
    const meetUrl = safeUrl(l.meeting_link);
    return `
    <div class="list-item">
      <strong>${escapeHtml(l.subject)}</strong> <span class="tag-pill">${escapeHtml(l.course_class)}</span>
      <div>Faculty: ${escapeHtml(l.teacher_name)} • ${escapeHtml(l.time_slot)} • ${escapeHtml(l.room_no)}</div>
      <div style="margin-top:6px;display:flex;gap:8px;flex-wrap:wrap;">
        <a href="${escapeHtml(meetUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-purple btn-sm">Google Meet</a>
        <button type="button" class="btn btn-outline btn-sm" data-lec-id="${Number(l.id)}" data-lec-subj="${escapeHtml(l.subject)}" onclick="openStudentDoubtRoom(Number(this.dataset.lecId), this.dataset.lecSubj)">Doubt Room (${Number(l.doubt_count || 0)})</button>
      </div>
    </div>
  `;
  }).join("") || "<p>No lectures scheduled.</p>";

  document.getElementById("stu-attendance-marks").innerHTML = `
    ${acad.attendance.records.map(r => `<div class="list-item"><b>${escapeHtml(r.subject)}</b> • ${escapeHtml(r.date)} — <span style="color:#059669;">${escapeHtml(r.status)}</span></div>`).join("")}
    ${acad.marks.map(m => `<div class="list-item"><b>${escapeHtml(m.subject)}</b> (${escapeHtml(m.exam_type)}): <b>${escapeHtml(m.marks_obtained)} / ${escapeHtml(m.max_marks)}</b></div>`).join("")}
  `;

  document.getElementById("stu-assignments-list").innerHTML = acad.assignments.map(w => {
    const aid = Number(w.id);
    const sub = w.submission;
    const subUrl = sub?.submission_link ? safeUrl(sub.submission_link) : "";
    return `
    <div class="list-item">
      <strong>${escapeHtml(w.title)}</strong> (${escapeHtml(w.course_class)})<br/>
      <small>Due: ${escapeHtml(w.due_date)} • ${escapeHtml(w.description || "")}</small>
      ${sub ? `
        <div style="margin-top:6px;padding:6px;background:#F8FAFC;border-radius:6px;font-size:12px;">
          <b>Status:</b> ${escapeHtml(sub.status)} ${sub.submitted_at ? `• <small>${escapeHtml(sub.submitted_at)}</small>` : ""}
          ${subUrl && subUrl !== "#" ? `<div><a href="${escapeHtml(subUrl)}" target="_blank" rel="noopener noreferrer">View Submitted Link</a></div>` : ""}
          ${sub.notes ? `<div>Notes: ${escapeHtml(sub.notes)}</div>` : ""}
          ${sub.teacher_remark ? `<div style="color:#059669;"><b>Faculty Remark:</b> ${escapeHtml(sub.teacher_remark)}</div>` : ""}
        </div>
      ` : ""}
      <form class="form-grid" style="margin-top:8px;" onsubmit="submitStudentAssignment(event, ${aid})">
        <input id="asg-sub-link-${aid}" value="${escapeHtml(sub?.submission_link || "")}" placeholder="Submission Link (Drive / GitHub / Docs)" />
        <input id="asg-sub-notes-${aid}" value="${escapeHtml(sub?.notes || "")}" placeholder="Submission notes / summary..." />
        <button type="submit" class="btn btn-purple btn-sm">${sub ? "Update Submission" : "Submit Assignment"}</button>
      </form>
    </div>
  `;
  }).join("") || "<p>No assignments for your class.</p>";

  fetch(`/api/materials?department=${encodeURIComponent(s.department)}`)
    .then(r => safeJson(r))
    .then(mats => {
      if (!Array.isArray(mats)) return;
      document.getElementById("stu-materials-list").innerHTML = `<h5>Study Notes</h5>` + mats.map(m => `
        <div class="list-item"><strong>${escapeHtml(m.title)}</strong> <small>(${escapeHtml(m.course_year)})</small><br/><a href="${escapeHtml(safeUrl(m.resource_link))}" target="_blank" rel="noopener noreferrer">Open / Download Notes</a></div>
      `).join("");
    });
}

async function submitStudentAssignment(e, assignmentId) {
  e.preventDefault();
  if (!currentStudent || !currentStudentSecret) return;
  const linkVal = document.getElementById(`asg-sub-link-${assignmentId}`)?.value.trim() || "";
  const notesVal = document.getElementById(`asg-sub-notes-${assignmentId}`)?.value.trim() || "";

  const res = await fetch(
    `/api/student/assignments/${assignmentId}/submit?secret=${encodeURIComponent(currentStudentSecret)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        student_roll: currentStudent.roll_id,
        submission_link: linkVal,
        notes: notesVal
      })
    }
  );
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Failed to submit assignment");
    return;
  }
  alert(data.updated ? "Assignment submission updated!" : "Assignment submitted!");
  await refreshStudentWorkspace();
}

async function openStudentDoubtRoom(lectureId, subjectName) {
  const res = await fetch(
    `/api/lectures/${lectureId}/doubts?student_roll=${encodeURIComponent(currentStudent.roll_id)}&student_secret=${encodeURIComponent(currentStudentSecret)}`
  );
  const data = await safeJson(res);
  const box = document.getElementById("stu-doubt-box");
  if (!res.ok) {
    box.innerHTML = `<p style="color:#DC2626;">${escapeHtml(data.detail || "Unable to open doubt room.")}</p>`;
    return;
  }
  box.innerHTML = `
    <h5>Doubt Room: ${escapeHtml(subjectName)}</h5>
    <form class="form-grid" onsubmit="submitStudentDoubt(event, ${Number(lectureId)})">
      <input id="dbt-topic" required placeholder="Topic Name *" />
      <textarea id="dbt-question" required placeholder="Ask your question..."></textarea>
      <button type="submit" class="btn btn-purple btn-sm">Post Doubt</button>
    </form>
    <div style="margin-top:10px;">
      ${(data.doubts || []).map(d => `
        <div class="list-item">
          <b>${escapeHtml(d.topic_name)}</b>: ${escapeHtml(d.question)}
          ${d.teacher_reply ? `<div style="color:#059669;margin-top:4px;"><b>Reply:</b> ${escapeHtml(d.teacher_reply)}</div>` : `<small> • ${escapeHtml(d.status)}</small>`}
        </div>
      `).join("")}
    </div>
  `;
}

async function submitStudentDoubt(e, lectureId) {
  e.preventDefault();
  await fetch(
    `/api/lectures/${lectureId}/doubts?student_secret=${encodeURIComponent(currentStudentSecret)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        student_roll: currentStudent.roll_id,
        student_name: currentStudent.name,
        student_class: currentStudent.class_year,
        topic_name: document.getElementById("dbt-topic").value.trim(),
        question: document.getElementById("dbt-question").value.trim()
      })
    }
  );
  await openStudentDoubtRoom(lectureId, "Lecture");
}

function fillAttendanceFromStudent(roll, name, clsYear) {
  const rollEl = document.getElementById("att-roll");
  const nameEl = document.getElementById("att-name");
  const clsEl = document.getElementById("att-class");
  if (rollEl) rollEl.value = roll || "";
  if (nameEl) nameEl.value = name || "";
  if (clsEl) clsEl.value = clsYear || "";
  rollEl?.focus();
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
    <input id="fac-stu-search" value="${escapeHtml(query)}" oninput="renderFacultyStudentsList(this.value)" placeholder="Search Roll No. or Student Name..." style="margin-bottom:8px;" />
    <div style="font-size:11px;color:#64748B;margin-bottom:8px;">Showing ${filtered.length} of ${cachedFacultyStudents.length} students ${q ? "(search active)" : "(Top 5)"}</div>
  `;

  const itemsHtml = filtered.map(s => `
    <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
      <div><strong>${escapeHtml(s.full_name)}</strong> (${escapeHtml(s.roll_number)})<br/><small>${escapeHtml(s.class_year)} • ${escapeHtml(s.phone)}</small></div>
      <button type="button" class="btn btn-outline btn-sm" data-roll="${escapeHtml(s.roll_number || "")}" data-name="${escapeHtml(s.full_name || "")}" data-cls="${escapeHtml(s.class_year || "")}" onclick="fillAttendanceFromStudent(this.dataset.roll, this.dataset.name, this.dataset.cls)">Fill Attendance</button>
    </div>
  `).join("") || "<p>No matching students found.</p>";

  el.innerHTML = searchHtml + itemsHtml;
}

function renderFacultySubmissionsList() {
  const el = document.getElementById("fac-submissions-list");
  if (!el) return;
  el.innerHTML = cachedFacultySubmissions.map(sub => {
    const sid = Number(sub.id);
    const linkSafe = sub.submission_link ? safeUrl(sub.submission_link) : "";
    return `
      <div class="list-item">
        <strong>${escapeHtml(sub.student_name)}</strong> (${escapeHtml(sub.student_roll)}) • <span class="tag-pill">${escapeHtml(sub.status)}</span><br/>
        <small><b>Assignment:</b> ${escapeHtml(sub.assignment_title)} • <b>Class:</b> ${escapeHtml(sub.course_class)}</small>
        ${linkSafe && linkSafe !== "#" ? `<div><a href="${escapeHtml(linkSafe)}" target="_blank" rel="noopener noreferrer">Open Submission Link</a></div>` : ""}
        ${sub.notes ? `<div><small>${escapeHtml(sub.notes)}</small></div>` : ""}
        <div style="display:flex;gap:6px;margin-top:6px;">
          <input id="sub-remark-${sid}" value="${escapeHtml(sub.teacher_remark || "")}" placeholder="Teacher remark..." />
          <button type="button" class="btn btn-purple btn-sm" onclick="facultyGradeSubmission(${sid})">Mark Checked</button>
        </div>
      </div>
    `;
  }).join("") || "<p>No student assignment submissions yet.</p>";
}

async function facultyGradeSubmission(submissionId) {
  const remark = document.getElementById(`sub-remark-${submissionId}`)?.value.trim() || "";
  const res = await fetch(`/api/staff/assignments/submissions/${submissionId}/grade`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ status: "Checked", teacher_remark: remark })
  });
  if (res.ok) await refreshFacultyWorkspace();
}

async function refreshFacultyWorkspace() {
  if (!currentUser || !authToken) return;
  const catLabel = currentUser.faculty_category || "Faculty";
  document.getElementById("fac-ws-kicker").textContent = `FACULTY WORKSPACE • ${catLabel.toUpperCase()} • ${(currentUser.department || "").toUpperCase()}`;
  document.getElementById("fac-ws-title").textContent = `${currentUser.full_name} — Faculty Dashboard`;

  const [stuRes, lecRes, dbtRes, subRes] = await Promise.all([
    fetch("/api/staff/students", { headers: { Authorization: `Bearer ${authToken}` } }),
    fetch(`/api/lectures?department=${encodeURIComponent(currentUser.department)}`),
    fetch("/api/staff/doubts", { headers: { Authorization: `Bearer ${authToken}` } }),
    fetch("/api/staff/assignments/submissions", { headers: { Authorization: `Bearer ${authToken}` } })
  ]);

  if (stuRes.ok) {
    const stuData = await safeJson(stuRes);
    cachedFacultyStudents = stuData.students || [];
    renderFacultyStudentsList(document.getElementById("fac-stu-search")?.value || "");
  }

  if (subRes.ok) {
    cachedFacultySubmissions = (await safeJson(subRes)) || [];
    renderFacultySubmissionsList();
  }

  if (lecRes.ok) {
    const lecs = await safeJson(lecRes);
    document.getElementById("fac-lectures-list").innerHTML = (lecs || []).map(l => {
      const meetUrl = safeUrl(l.meeting_link);
      return `
      <div class="list-item">
        <strong>${escapeHtml(l.subject)}</strong> (${escapeHtml(l.course_class)})<br/><small>${escapeHtml(l.time_slot)} • ${escapeHtml(l.room_no)}</small>
        <div style="margin-top:6px;display:flex;gap:6px;">
          <a href="${escapeHtml(meetUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-purple btn-sm">Start / Join Meet</a>
          <button type="button" class="btn btn-outline btn-sm" data-meet-link="${escapeHtml(meetUrl)}" onclick="navigator.clipboard?.writeText(this.dataset.meetLink)">Copy Link</button>
          <button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="facultyDeleteLecture(${Number(l.id)})">Delete</button>
        </div>
      </div>
    `;
    }).join("");
  }

  if (dbtRes.ok) {
    const doubts = await safeJson(dbtRes);
    document.getElementById("fac-doubts-list").innerHTML = (doubts || []).map(d => `
      <div class="list-item">
        <b>${escapeHtml(d.student_name)}</b> (${escapeHtml(d.topic_name)}): ${escapeHtml(d.question)}
        ${d.teacher_reply ? `<div style="color:#059669;">Reply: ${escapeHtml(d.teacher_reply)}</div>` : `
          <div style="display:flex;gap:6px;margin-top:6px;">
            <input id="reply-inp-${Number(d.id)}" placeholder="Write reply..." />
            <button type="button" class="btn btn-purple btn-sm" onclick="facultyReplyDoubt(${Number(d.id)})">Reply</button>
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
  const res = await fetch("/api/staff/materials/upload", {
    method: "POST",
    headers: { Authorization: `Bearer ${authToken}` },
    body: fd
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Upload failed");
    return;
  }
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
      <input id="admin-adm-search" value="${escapeHtml(query)}" oninput="renderAdminAdmittedAndInquiries(this.value)" placeholder="Search Roll No., Name or Ref ID..." style="margin-bottom:8px;" />
      <div style="font-size:11px;color:#64748B;margin-bottom:8px;">Total Admitted: ${admittedAll.length} • Showing ${filteredAdmitted.length} ${q ? "(search active)" : "(Top 5)"}</div>
      ${filteredAdmitted.map(s => `
        <div class="list-item">
          <div style="display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap;">
            <strong>${escapeHtml(s.roll_number || s.ref)}</strong> • ${escapeHtml(s.full_name)}
            <span class="tag-pill" style="background:#DCFCE7;color:#166534;">ADMITTED</span>
          </div>
          <small>Mobile: ${escapeHtml(s.phone)} • Dept: ${escapeHtml(s.department)} • Class/Std: ${escapeHtml(s.class_year)}</small><br/>
          <small>Program: ${escapeHtml(s.program || "-")} ${s.previous_percentage ? `• Marks: ${escapeHtml(s.previous_percentage)}` : ""}</small>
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
      <input id="admin-inq-search" value="${escapeHtml(query)}" oninput="renderAdminAdmittedAndInquiries(this.value)" placeholder="Search Student Name, Ref ID, Mobile or Roll No..." style="margin-bottom:8px;" />
      <div style="font-size:11px;color:#64748B;margin-bottom:8px;">Total Records: ${orderedInquiries.length} • Showing ${filteredInqs.length} ${q ? "(search active)" : "(Top 5, Pending First)"}</div>
      ${filteredInqs.map(i => {
        const isAdmitted = (i.status || "").toLowerCase() === "admitted";
        const idNum = Number(i.id);
        return `
        <div class="list-item">
          <div style="display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap;">
            <strong>${escapeHtml(i.full_name)}</strong>
            <span class="tag-pill" style="${isAdmitted ? "background:#DCFCE7;color:#166534;" : "background:#FEF3C7;color:#92400E;"}">${isAdmitted ? "ADMITTED" : escapeHtml(i.status)}</span>
          </div>
          <small><b>Ref:</b> ${escapeHtml(i.ref || "N/A")} • <b>Mobile:</b> ${escapeHtml(i.phone || "-")}</small><br/>
          <small><b>Dept:</b> ${escapeHtml(i.department || "-")} • <b>Class/Std:</b> ${escapeHtml(i.class_year || "-")} • <b>Program:</b> ${escapeHtml(i.program || "-")}</small>
          ${(i.previous_percentage || i.message) ? `<br/><small><b>Percentage:</b> ${escapeHtml(i.previous_percentage || "-")} • <b>Message:</b> ${escapeHtml(i.message || "-")}</small>` : ""}
          ${i.roll_number ? `<div><small style="color:#166534;"><b>Roll No:</b> ${escapeHtml(i.roll_number)}</small></div>` : ""}

          <div class="form-row-2" style="margin-top:8px;">
            <input id="inq-edit-name-${idNum}" value="${escapeHtml(i.full_name || "")}" placeholder="Student Name" />
            <input id="inq-edit-phone-${idNum}" value="${escapeHtml(i.phone || "")}" placeholder="Mobile" />
          </div>
          <div class="form-row-2" style="margin-top:6px;">
            <input id="inq-edit-year-${idNum}" value="${escapeHtml(i.class_year || "")}" placeholder="Class / Std" />
            <select id="inq-edit-status-${idNum}">
              <option value="Pending Verification" ${i.status === "Pending Verification" ? "selected" : ""}>Pending Verification</option>
              <option value="Pending Review" ${i.status === "Pending Review" ? "selected" : ""}>Pending Review</option>
              <option value="Docs Verified" ${i.status === "Docs Verified" ? "selected" : ""}>Docs Verified</option>
              <option value="Admitted" ${i.status === "Admitted" ? "selected" : ""}>Admitted</option>
              <option value="Rejected" ${i.status === "Rejected" ? "selected" : ""}>Rejected</option>
            </select>
          </div>
          <div style="display:flex;gap:6px;margin-top:6px;">
            <input id="inq-edit-remark-${idNum}" value="${escapeHtml(i.admin_remark || "")}" placeholder="Verification / Admin remark" />
            <button type="button" class="btn btn-outline btn-sm" onclick="adminEditInquiry(${idNum})">Save Edit</button>
          </div>

          <div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap;">
            <button type="button" class="btn btn-purple btn-sm" onclick="adminUpdateInquiryStatus(${idNum}, 'Admitted')">Approve &amp; Roll No.</button>
            <button type="button" class="btn btn-outline btn-sm" data-cur-year="${escapeHtml(i.class_year || "")}" onclick="adminPromoteYear(${idNum}, this.dataset.curYear)">Promote Class</button>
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
    return names.map(n => `<option value="${escapeHtml(n)}" ${n === nameVal ? "selected" : ""}>${escapeHtml(n)}</option>`).join("");
  };

  el.innerHTML = `
    <div class="list-item" style="background:#FAF5FF;border-color:#DDD6FE;">
      <strong>Set Password by Student Roll No. or Faculty ID / Email</strong>
      <div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap;">
        <input id="quick-reset-id" placeholder="Student Roll No. or Faculty ID/Email" style="flex:1;min-width:160px;" />
        <input id="quick-reset-pass" type="password" placeholder="New password (min 6 chars)" style="flex:1;min-width:140px;" />
        <button type="button" class="btn btn-gold btn-sm" onclick="adminQuickSetPasswordById()">Set Password</button>
      </div>
    </div>

    <input id="admin-stf-search" value="${escapeHtml(query)}" oninput="renderAdminStaffAndPasswordBox(this.value)" placeholder="Search Teacher Name, ID, Email or Dept..." style="margin-bottom:8px;" />
    <div style="font-size:11px;color:#64748B;margin-bottom:8px;">Showing ${filteredStaff.length} of ${cachedAdminStaff.length} teachers/staff ${q ? "(search active)" : "(Top 5)"}</div>

    ${filteredStaff.map(u => {
      const uid = Number(u.id);
      return `
      <div class="list-item">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
          <div>
            <strong>${escapeHtml(u.full_name)}</strong> (ID: #${uid}) • <span class="tag-pill">${escapeHtml(u.faculty_category || u.role)}</span><br/>
            <small><b>Email:</b> ${escapeHtml(u.email)} • <b>Mobile:</b> ${escapeHtml(u.phone || "-")} • <b>Role:</b> ${escapeHtml(u.role)}</small>
          </div>
          ${u.email !== currentUser.email ? `<button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteStaff(${uid})">Delete</button>` : ""}
        </div>

        <div class="form-row-2" style="margin-top:8px;">
          <input id="edit-stf-name-${uid}" value="${escapeHtml(u.full_name || "")}" placeholder="Teacher Name" />
          <input id="edit-stf-phone-${uid}" value="${escapeHtml(u.phone || "")}" placeholder="Mobile" />
        </div>
        <div class="form-row-2" style="margin-top:6px;">
          <select id="edit-stf-role-${uid}">
            <option value="faculty" ${u.role === "faculty" ? "selected" : ""}>Faculty (Teacher)</option>
            <option value="admin" ${u.role === "admin" ? "selected" : ""}>Admin</option>
          </select>
          <select id="edit-stf-cat-${uid}">
            ${catOptions(u.faculty_category || "Assistant Professor")}
          </select>
        </div>
        <div style="display:flex;gap:6px;margin-top:6px;">
          <input id="edit-stf-dept-${uid}" value="${escapeHtml(u.department || "")}" placeholder="Department" />
          <button type="button" class="btn btn-purple btn-sm" onclick="adminSaveStaffChanges(${uid})">Save Changes</button>
        </div>

        <div style="display:flex;gap:6px;margin-top:6px;">
          <input id="new-stf-pass-${uid}" type="password" placeholder="New password (min 6 chars)" />
          <button type="button" class="btn btn-gold btn-sm" onclick="adminSetStaffPassword(${uid})">Set Password</button>
        </div>
      </div>
    `;
    }).join("")}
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
  alert("Teacher details updated!");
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
      <div class="kpi-item"><strong>${Number(ov.total_admitted_students ?? 0)}</strong><span>Total Admitted Students</span></div>
      <div class="kpi-item"><strong>${Number(ov.pending_admissions ?? 0)}</strong><span>Pending Admissions</span></div>
      <div class="kpi-item"><strong>${Number(ov.active_staff ?? 0)}</strong><span>Active Staff</span></div>
      <div class="kpi-item"><strong>${Number(ov.open_doubts ?? 0)}</strong><span>Open Doubts</span></div>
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
        <span><b>${escapeHtml(n.title)}</b> (${escapeHtml(n.category)})${n.file_url ? " • [File]" : ""}</span>
        <button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteNotice(${Number(n.id)})">Delete</button>
      </div>
    `).join("");
  }

  if (calRes.ok) {
    const cals = await safeJson(calRes);
    document.getElementById("admin-calendar-list").innerHTML = (cals || []).map(c => `
      <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;">
        <span><b>${escapeHtml(c.event_date)}:</b> ${escapeHtml(c.title)}</span>
        <button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteCalendar(${Number(c.id)})">Delete</button>
      </div>
    `).join("");
  }

  if (evRes.ok) {
    const evs = await safeJson(evRes);
    document.getElementById("admin-events-list").innerHTML = (evs || []).map(ev => `
      <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;">
        <span><b>${escapeHtml(ev.title)}</b></span>
        <button type="button" class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteEvent(${Number(ev.id)})">Delete</button>
      </div>
    `).join("");
  }
}

async function adminQuickSetPasswordById() {
  const idVal = document.getElementById("quick-reset-id")?.value.trim() || "";
  const passVal = document.getElementById("quick-reset-pass")?.value.trim() || "";
  if (!idVal || passVal.length < 6) {
    alert("Enter a valid Student Roll No. or Faculty ID/Email and a password of at least 6 characters.");
    return;
  }

  if (idVal.includes("@") || /^\d+$/.test(idVal)) {
    const matchedStaff = cachedAdminStaff.find(
      u => u.email.toLowerCase() === idVal.toLowerCase() || String(u.id) === idVal.replace(/^#/, "")
    );
    if (!matchedStaff) {
      alert("Faculty ID or Email not found.");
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
    alert(`Faculty (${matchedStaff.email}) password updated!`);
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
  alert(`Student (${data.roll_number}) password updated!`);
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
    alert("Password must be at least 6 characters.");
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
  alert("Password updated!");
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
  const title = document.getElementById("not-title").value.trim();
  const category = document.getElementById("not-cat").value;
  const description = document.getElementById("not-desc").value.trim();
  const fileInp = document.getElementById("not-file");
  const file = fileInp?.files?.[0];

  let res;
  if (file) {
    const fd = new FormData();
    fd.append("title", title);
    fd.append("category", category);
    fd.append("description", description);
    fd.append("file", file);
    res = await fetch("/api/staff/notices/upload", {
      method: "POST",
      headers: { Authorization: `Bearer ${authToken}` },
      body: fd
    });
  } else {
    res = await fetch("/api/staff/notices", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
      body: JSON.stringify({ title, category, description })
    });
  }

  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Failed to publish circular");
    return;
  }
  e.target.reset();
  await Promise.all([refreshAdminWorkspace(), loadNotices(activeNoticeCategory)]);
}

async function adminDeleteNotice(id) {
  await fetch(`/api/admin/notices/${id}`, { method: "DELETE", headers: { Authorization: `Bearer ${authToken}` } });
  await Promise.all([refreshAdminWorkspace(), loadNotices(activeNoticeCategory)]);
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
  const res = await fetch("/api/admin/events/upload", {
    method: "POST",
    headers: { Authorization: `Bearer ${authToken}` },
    body: fd
  });
  const data = await safeJson(res);
  if (!res.ok) {
    alert(data.detail || "Upload failed");
    return;
  }
  e.target.reset();
  await refreshAdminWorkspace();
}

async function adminDeleteEvent(id) {
  await fetch(`/api/admin/events/${id}`, { method: "DELETE", headers: { Authorization: `Bearer ${authToken}` } });
  await refreshAdminWorkspace();
}

function appendChatMessage(text, sender = "bot", action = null) {
  const box = document.getElementById("chat-messages");
  if (!box) return;
  const div = document.createElement("div");
  div.className = `chat-msg ${sender}`;

  const textNode = document.createElement("div");
  textNode.textContent = text;
  div.appendChild(textNode);

  if (sender === "bot" && action && action.type && action.label) {
    const actBtn = document.createElement("button");
    actBtn.type = "button";
    actBtn.className = "btn btn-gold btn-sm";
    actBtn.style.marginTop = "8px";
    actBtn.textContent = `→ ${action.label}`;
    actBtn.onclick = () => executeAiAction(action);
    div.appendChild(actBtn);
  }

  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

async function sendQuickPrompt(prompt) {
  toggleChatDrawer(true);
  appendChatMessage(prompt, "user");
  chatHistory.push({ role: "user", text: prompt });

  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: prompt, history: chatHistory.slice(-6) })
  });
  const data = await safeJson(res);
  const replyText = data.reply || data.response || "Please contact BGC office for details.";
  chatHistory.push({ role: "bot", text: replyText });
  appendChatMessage(replyText, "bot", data.action || null);
}

async function sendChatMessage(e) {
  e.preventDefault();
  const inp = document.getElementById("chat-input");
  const text = inp.value.trim();
  if (!text) return;
  inp.value = "";
  appendChatMessage(text, "user");
  chatHistory.push({ role: "user", text });

  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: text, history: chatHistory.slice(-6) })
  });
  const data = await safeJson(res);
  const replyText = data.reply || data.response || "Unable to respond right now.";
  chatHistory.push({ role: "bot", text: replyText });
  appendChatMessage(replyText, "bot", data.action || null);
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
