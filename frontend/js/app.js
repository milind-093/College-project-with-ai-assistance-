// Production Frontend Controller (v8) - Active User Badge + Activity-Aware Auto Logout
let heroSlides = [
  {
    tag: "DBT Star College & SPPU NEP 2020 Campus",
    title: "The Science and Soul of Higher Learning",
    desc: "From DBT Star science laboratories and AI/Python bootcamps to live Google Meet lectures and private teacher doubt rooms in New Sangvi, Pune.",
    ctaText: "JOIN LIVE LECTURES & DOUBT ROOM >",
    ctaHref: "#lectures-section",
    bg: "url('https://images.unsplash.com/photo-1523050854058-8df90110c9f1?auto=format&fit=crop&w=1600&q=80')"
  },
  {
    tag: "24/7 Parent & Student Campus Helpdesk",
    title: "Multilingual Guidance in English, हिंदी & मराठी",
    desc: "Instant verified answers on SPPU NEP 2020 admissions, MahaDBT scholarships, and faculty study materials.",
    ctaText: "EXPLORE CAMPUS EVENTS >",
    ctaHref: "#events-gallery-section",
    bg: "url('https://images.unsplash.com/photo-1524178232363-1fb2b075b655?auto=format&fit=crop&w=1600&q=80')"
  }
];
let currentSlideIdx = 0;
let currentStudent = JSON.parse(localStorage.getItem("bgc_student") || "null");
let authToken = localStorage.getItem("bgc_staff_token") || "";
let currentStaff = JSON.parse(localStorage.getItem("bgc_staff_user") || "null");
let selectedRole = "faculty";
let activeLectureId = null;
let chatHistory = [];

// 15 Minutes Inactivity Limit (jab tak user active hai timer reset hota rahega)
const IDLE_TIMEOUT_MS = 15 * 60 * 1000;
let lastActivityTime = Number(localStorage.getItem("bgc_last_activity") || Date.now());

function recordUserActivity() {
  if (!authToken && !currentStudent) return;
  lastActivityTime = Date.now();
  localStorage.setItem("bgc_last_activity", String(lastActivityTime));
}

["click", "mousemove", "keydown", "scroll", "touchstart"].forEach((evt) => {
  window.addEventListener(evt, recordUserActivity, { passive: true });
});

function decodeTokenExpiry(token) {
  try {
    const payloadB64 = token.split(".")[0].replace(/-/g, "+").replace(/_/g, "/");
    const payload = JSON.parse(atob(payloadB64));
    return (payload.exp || 0) * 1000;
  } catch (e) {
    return 0;
  }
}

function renderActiveUserBanner() {
  const pill = document.getElementById("active-user-pill");
  const label = document.getElementById("active-user-label");
  if (!pill || !label) return;

  const isLoggedIn = Boolean((authToken && currentStaff) || currentStudent);
  if (!isLoggedIn) {
    pill.style.display = "none";
    return;
  }

  // Check 1: Kya user 15 min se bilkul inactive hai?
  const savedLastActive = Number(localStorage.getItem("bgc_last_activity") || lastActivityTime);
  if (Date.now() - savedLastActive > IDLE_TIMEOUT_MS) {
    logoutActiveSession("15 minute tak koi activity na hone ke karan aapko security ke liye logout kar diya gaya hai.");
    return;
  }

  // Check 2: Kya backend JWT token expire ho gaya hai?
  if (authToken && currentStaff) {
    const expMs = decodeTokenExpiry(authToken);
    if (expMs && Date.now() > expMs) {
      logoutActiveSession("Aapka login session expire ho gaya hai. Kripya dobara login karein.");
      return;
    }
    pill.style.display = "inline-flex";
    label.textContent = `👤 ${currentStaff.full_name} (${currentStaff.role.toUpperCase()} • ${currentStaff.department})`;
  } else if (currentStudent) {
    pill.style.display = "inline-flex";
    label.textContent = `🎓 ${currentStudent.name} (${currentStudent.roll_id})`;
  }
}

function logoutActiveSession(reasonMsg = "") {
  authToken = "";
  currentStaff = null;
  currentStudent = null;
  localStorage.removeItem("bgc_staff_token");
  localStorage.removeItem("bgc_staff_user");
  localStorage.removeItem("bgc_student");
  localStorage.removeItem("bgc_last_activity");
  renderActiveUserBanner();
  closeModal("workspace-modal");
  loadLectures();
  loadMaterials();
  if (reasonMsg) alert(reasonMsg);
}

// Har 15 second mein check karega ki user inactive toh nahi hai
setInterval(renderActiveUserBanner, 15000);

function startIstClock() {
  const el = document.getElementById("live-ist-clock");
  const tick = () => {
    el.textContent = new Date().toLocaleString("en-IN", {
      timeZone: "Asia/Kolkata", weekday: "short", day: "2-digit", month: "short", year: "numeric",
      hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: true
    }) + " IST";
  };
  tick();
  setInterval(tick, 1000);
}

function changeHeroSlide(delta) {
  currentSlideIdx = (currentSlideIdx + delta + heroSlides.length) % heroSlides.length;
  const s = heroSlides[currentSlideIdx];
  document.getElementById("hero-tag").textContent = s.tag;
  document.getElementById("hero-title").textContent = s.title;
  document.getElementById("hero-desc").textContent = s.desc;
  const cta = document.getElementById("hero-cta");
  cta.textContent = s.ctaText;
  cta.href = s.ctaHref;
  document.getElementById("hero-bg").style.backgroundImage = s.bg;
}

function openStudentModal() {
  document.getElementById("student-auth-modal").classList.add("open");
}

function fillStudentDemo(roll, phone) {
  document.getElementById("stu-roll-input").value = roll;
  document.getElementById("stu-phone-input").value = phone;
}

async function verifyStudent(e) {
  e.preventDefault();
  const roll_id = document.getElementById("stu-roll-input").value.trim();
  const phone = document.getElementById("stu-phone-input").value.trim();
  const res = await fetch("/api/student/verify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ roll_id, phone })
  });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "Verification failed");
    return;
  }
  currentStudent = data;
  localStorage.setItem("bgc_student", JSON.stringify(data));
  recordUserActivity();
  renderActiveUserBanner();
  closeModal("student-auth-modal");
  await loadLectures();
  await loadMaterials();
}

function logoutStudent() {
  logoutActiveSession();
}

async function loadLectures() {
  const deptParam = currentStudent ? `?department=${encodeURIComponent(currentStudent.department)}` : "";
  const res = await fetch(`/api/lectures${deptParam}`);
  const lectures = await res.json();
  const banner = document.getElementById("student-banner");

  if (currentStudent) {
    banner.className = "alert-banner alert-success";
    banner.innerHTML = `<span>✓ Verified Student: <strong>${currentStudent.name}</strong> (<code>${currentStudent.roll_id}</code>) • Showing <strong>${currentStudent.department}</strong> classes only.</span> <button class="btn btn-outline btn-sm" onclick="logoutStudent()">Logout</button>`;
  } else {
    banner.className = "alert-banner alert-warn";
    banner.innerHTML = `<span>🔒 Only admitted students of a specific course can view its Google Meet links &amp; private Doubt Rooms.</span> <button class="btn btn-purple btn-sm" onclick="openStudentModal()">Verify Student Roll ID</button>`;
  }

  document.getElementById("lectures-grid").innerHTML = lectures.map(l => {
    const allowed = Boolean(currentStudent || currentStaff);
    return `
      <div class="card">
        <div>
          <span style="font-size:11px;font-weight:800;color:#4B2882;background:#F4F0FA;padding:4px 9px;border-radius:6px;">${l.department}</span>
          <h3 style="font-size:17px;margin:10px 0 6px;">${l.subject}</h3>
          <p style="font-size:13px;color:#475569;"><strong>Faculty:</strong> ${l.teacher_name}<br><strong>Class:</strong> ${l.course_class}<br><strong>Time:</strong> ${l.time_slot}</p>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px;padding-top:12px;border-top:1px solid #E2E8F0;">
          ${allowed
            ? `<a href="${l.meeting_link}" target="_blank" class="btn btn-purple btn-sm">📹 Google Meet</a>
               <button class="btn btn-outline btn-sm" onclick="openDoubtModal(${l.id})">💬 Doubt Room (${l.doubt_count})</button>`
            : `<button class="btn btn-outline btn-sm" onclick="openStudentModal()">🔒 Enrolled Only</button>
               <button class="btn btn-outline btn-sm" onclick="openStudentModal()">🔒 Doubt Room</button>`
          }
        </div>
      </div>`;
  }).join("");
}

async function openDoubtModal(lectureId) {
  activeLectureId = lectureId;
  document.getElementById("doubt-modal").classList.add("open");
  if (currentStudent) {
    document.getElementById("dbt-student").value = currentStudent.name;
    document.getElementById("dbt-class").value = currentStudent.program;
  }
  await refreshDoubts();
}

async function refreshDoubts() {
  const rollQ = currentStudent ? `?student_roll=${encodeURIComponent(currentStudent.roll_id)}` : "";
  const res = await fetch(`/api/lectures/${activeLectureId}/doubts${rollQ}`);
  const data = await res.json();
  document.getElementById("doubt-modal-title").textContent = `${data.lecture.subject} — Private Doubt Room`;
  document.getElementById("doubt-thread-list").innerHTML = data.doubts.length
    ? data.doubts.map(d => `
        <div class="list-item">
          <div style="font-size:11.5px;font-weight:700;color:#4B2882;">${d.topic_name} • ${d.student_name}</div>
          <p style="font-weight:600;margin:4px 0;">Q: ${d.question}</p>
          ${d.teacher_reply ? `<div class="alert-banner alert-success" style="margin-top:6px;margin-bottom:0;"><strong>✓ ${d.replied_by}:</strong> ${d.teacher_reply}</div>` : `<span style="font-size:11px;color:#D97706;font-weight:700;">⏳ Awaiting faculty reply</span>`}
        </div>`).join("")
    : `<p style="font-size:13px;color:#64748B;">No private doubts yet. Ask your topic question below.</p>`;
}

async function postStudentDoubt(e) {
  e.preventDefault();
  if (!currentStudent) return;
  const res = await fetch(`/api/lectures/${activeLectureId}/doubts`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      student_roll: currentStudent.roll_id,
      student_name: currentStudent.name,
      student_class: currentStudent.program,
      topic_name: document.getElementById("dbt-topic").value.trim(),
      question: document.getElementById("dbt-question").value.trim()
    })
  });
  if (res.ok) {
    document.getElementById("dbt-topic").value = "";
    document.getElementById("dbt-question").value = "";
    await refreshDoubts();
    await loadLectures();
  }
}

async function loadEventsGallery() {
  const res = await fetch("/api/events");
  const events = await res.json();
  document.getElementById("events-gallery-grid").innerHTML = events.map(ev => `
    <div class="event-card">
      <img src="${ev.image_url}" alt="${ev.title}" onerror="this.src='https://placehold.co/800x450/4B2882/FDE68A?text=BGC+Sangvi+Campus+Event';" />
      <div style="padding:18px;">
        <span style="font-size:11px;font-weight:700;color:#4B2882;background:#F4F0FA;padding:4px 9px;border-radius:6px;">${ev.tag}</span>
        <h4 style="font-size:16px;margin:8px 0 4px;">${ev.title}</h4>
        <p style="font-size:13px;color:#475569;">${ev.description}</p>
      </div>
    </div>`).join("");

  events.filter(e => e.featured_in_hero).forEach(ev => {
    if (!heroSlides.some(h => h.title === ev.title)) {
      heroSlides.push({
        tag: ev.tag, title: ev.title, desc: ev.description,
        ctaText: "VIEW CAMPUS EVENTS >", ctaHref: "#events-gallery-section", bg: `url('${ev.image_url}')`
      });
    }
  });
}

async function loadCalendar() {
  const res = await fetch("/api/calendar");
  const items = await res.json();
  document.getElementById("calendar-list").innerHTML = items.map(e => `
    <div class="list-item">
      <div style="font-size:11.5px;font-weight:700;color:#4B2882;">📅 ${e.event_date} • ${e.event_type}</div>
      <h4>${e.title}</h4>
      <p style="font-size:13px;color:#475569;">${e.details}</p>
    </div>`).join("");
}

async function loadNotices() {
  const res = await fetch("/api/notices");
  const items = await res.json();
  document.getElementById("notices-list").innerHTML = items.map(n => `
    <div class="list-item">
      <div style="font-size:11.5px;font-weight:700;color:#4B2882;">${n.category} • ${n.created_at}</div>
      <h4>${n.title}</h4>
      <p style="font-size:13px;color:#475569;">${n.description}</p>
    </div>`).join("");
}

async function loadMaterials() {
  const deptQ = currentStudent ? `?department=${encodeURIComponent(currentStudent.department)}` : "";
  const res = await fetch(`/api/materials${deptQ}`);
  const items = await res.json();
  document.getElementById("materials-list").innerHTML = items.map(m => `
    <div class="list-item">
      <div style="font-size:11.5px;font-weight:700;color:#4B2882;">${m.department} • ${m.course_year}</div>
      <h4>${m.title}</h4>
      <p style="font-size:13px;color:#475569;">${m.notes_summary || ""}</p>
    </div>`).join("");
}

async function submitAdmission(e) {
  e.preventDefault();
  const [program, department, dept_code] = document.getElementById("adm-program").value.split("|");
  const res = await fetch("/api/inquiries", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      full_name: document.getElementById("adm-name").value.trim(),
      phone: document.getElementById("adm-phone").value.trim(),
      department,
      dept_code,
      class_year: document.getElementById("adm-year").value,
      program,
      previous_percentage: document.getElementById("adm-score").value.trim(),
      message: document.getElementById("adm-note").value.trim()
    })
  });
  const data = await res.json();
  const box = document.getElementById("adm-confirmation");
  box.style.display = "block";
  box.innerHTML = `✓ Application Submitted! Reference ID: <strong>${data.application_ref}</strong>. Once Office Admin approves your documents, your Class Roll Number will be generated.`;
  e.target.reset();
}

async function trackAdmission() {
  const q = document.getElementById("track-query-input").value.trim();
  if (!q) return;
  const box = document.getElementById("track-result-box");
  const res = await fetch(`/api/admissions/track?q=${encodeURIComponent(q)}`);
  const data = await res.json();
  box.style.display = "block";
  if (!res.ok) {
    box.innerHTML = `<span style="color:#DC2626;font-weight:700;">${data.detail}</span>`;
    return;
  }
  box.innerHTML = data.roll_number
    ? `<div class="alert-banner alert-success" style="margin:0;"><strong>🎉 Admitted!</strong> ${data.full_name} (${data.program}) • Roll Number: <code>${data.roll_number}</code></div>`
    : `<div class="alert-banner alert-info" style="margin:0;"><strong>${data.ref_id}</strong> (${data.full_name}) • Status: <strong>${data.status}</strong></div>`;
}

function toggleAiChat(force) {
  const popup = document.getElementById("ai-chat-popup");
  if (typeof force === "boolean") popup.classList.toggle("open", force);
  else popup.classList.toggle("open");
}

function sendAiPrompt(text) {
  toggleAiChat(true);
  document.getElementById("ai-input").value = text;
  handleAiSubmit(new Event("submit"));
}

async function handleAiSubmit(e) {
  e.preventDefault();
  const inp = document.getElementById("ai-input");
  const msg = inp.value.trim();
  if (!msg) return;
  inp.value = "";

  const box = document.getElementById("ai-messages");
  box.innerHTML += `<div class="msg-bubble msg-user">${msg}</div>`;
  chatHistory.push({ role: "user", content: msg });

  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: msg, history: chatHistory })
  });
  const data = await res.json();
  box.innerHTML += `<div class="msg-bubble msg-bot">${data.reply.replace(/\n/g, "<br>")}</div>`;
  box.scrollTop = box.scrollHeight;
  chatHistory.push({ role: "assistant", content: data.reply });
}

function openAuthModal(role = "faculty") {
  if (authToken && currentStaff) {
    openWorkspaceModal();
    return;
  }
  selectLoginRole(role);
  document.getElementById("auth-login-view").style.display = "block";
  document.getElementById("auth-otp-view").style.display = "none";
  document.getElementById("auth-modal").classList.add("open");
}

function selectLoginRole(role) {
  selectedRole = role;
  document.getElementById("role-tab-faculty").classList.toggle("active", role === "faculty");
  document.getElementById("role-tab-admin").classList.toggle("active", role === "admin");
}

function autoFillDemo() {
  if (selectedRole === "faculty") {
    document.getElementById("login-email").value = "faculty.cs@bgc.edu.in";
    document.getElementById("login-pass").value = "Faculty@BGC2026";
  } else {
    document.getElementById("login-email").value = "admin@bgc.edu.in";
    document.getElementById("login-pass").value = "Admin@BGC2026";
  }
}

async function submitStaffLogin(e) {
  e.preventDefault();
  const res = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: document.getElementById("login-email").value.trim(),
      password: document.getElementById("login-pass").value,
      expected_role: selectedRole
    })
  });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "Login failed");
    return;
  }
  authToken = data.access_token;
  currentStaff = data.user;
  localStorage.setItem("bgc_staff_token", authToken);
  localStorage.setItem("bgc_staff_user", JSON.stringify(currentStaff));
  recordUserActivity();
  renderActiveUserBanner();
  closeModal("auth-modal");
  openWorkspaceModal();
}

function showOtpView() {
  document.getElementById("auth-login-view").style.display = "none";
  document.getElementById("auth-otp-view").style.display = "block";
}

async function requestRealOtp(e) {
  e.preventDefault();
  const email = document.getElementById("otp-email").value.trim();
  const phone = document.getElementById("otp-phone").value.trim();
  const res = await fetch("/api/auth/forgot-password/request-otp", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, phone })
  });
  const data = await res.json();
  const statusBox = document.getElementById("otp-status-box");
  statusBox.style.display = "block";
  if (!res.ok) {
    statusBox.className = "alert-banner alert-err";
    statusBox.textContent = data.detail;
    return;
  }
  statusBox.className = "alert-banner alert-success";
  statusBox.innerHTML = data.demo_otp
    ? `${data.message}<br><strong>Demo Mode OTP:</strong> <code>${data.demo_otp}</code>`
    : `${data.message} (${data.channel})`;
  document.getElementById("otp-step2-form").style.display = "grid";
}

async function verifyRealOtpReset(e) {
  e.preventDefault();
  const res = await fetch("/api/auth/forgot-password/verify-reset", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: document.getElementById("otp-email").value.trim(),
      phone: document.getElementById("otp-phone").value.trim(),
      otp: document.getElementById("otp-code-input").value.trim(),
      new_password: document.getElementById("otp-new-pass").value
    })
  });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "OTP reset failed");
    return;
  }
  alert(data.message);
  document.getElementById("auth-otp-view").style.display = "none";
  document.getElementById("auth-login-view").style.display = "block";
}

async function openWorkspaceModal() {
  document.getElementById("ws-title").textContent = `${currentStaff.full_name} (${currentStaff.role.toUpperCase()})`;
  document.getElementById("faculty-workspace").style.display = currentStaff.role === "faculty" ? "block" : "none";
  document.getElementById("admin-workspace").style.display = currentStaff.role === "admin" ? "block" : "none";
  document.getElementById("workspace-modal").classList.add("open");

  if (currentStaff.role === "faculty") {
    const res = await fetch("/api/staff/doubts", { headers: { Authorization: `Bearer ${authToken}` } });
    if (res.status === 401) { logoutActiveSession("Session expire ho gaya hai."); return; }
    const doubts = await res.json();
    document.getElementById("ws-doubts-inbox").innerHTML = doubts.map(d => `
      <div class="list-item">
        <div style="font-size:11.5px;font-weight:700;color:#4B2882;">${d.subject} • ${d.topic_name} (${d.student_name})</div>
        <p style="font-weight:600;margin:4px 0;">Q: ${d.question}</p>
        ${d.status === "Resolved"
          ? `<div class="alert-banner alert-success" style="margin:0;">✓ Resolved: ${d.teacher_reply}</div>`
          : `<div style="display:flex;gap:8px;"><input id="rep-${d.id}" placeholder="Write reply..." /><button class="btn btn-purple btn-sm" onclick="replyDoubt(${d.id})">Reply</button></div>`
        }
      </div>`).join("") || "<p>No student doubts yet.</p>";
  } else {
    const res = await fetch("/api/admin/inquiries", { headers: { Authorization: `Bearer ${authToken}` } });
    if (res.status === 401) { logoutActiveSession("Session expire ho gaya hai."); return; }
    const rows = await res.json();
    document.getElementById("ws-inquiries-list").innerHTML = rows.map(r => `
      <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
        <div><strong>${r.ref}</strong> • ${r.full_name} (${r.program}) ${r.roll_number ? `• <span style="color:#059669;font-weight:700;">Roll: ${r.roll_number}</span>` : ""}</div>
        <select style="width:auto;" onchange="adminUpdateStatus(${r.id}, this.value)">
          <option ${r.status === "Pending Review" ? "selected" : ""}>Pending Review</option>
          <option ${r.status === "Docs Verified" ? "selected" : ""}>Docs Verified</option>
          <option ${r.status === "Admitted" ? "selected" : ""}>Admitted</option>
        </select>
      </div>`).join("");
  }
}

async function replyDoubt(id) {
  const teacher_reply = document.getElementById(`rep-${id}`).value.trim();
  if (!teacher_reply) return;
  await fetch(`/api/staff/doubts/${id}/reply`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ teacher_reply })
  });
  openWorkspaceModal();
  loadLectures();
}

async function adminUpdateStatus(id, status) {
  await fetch(`/api/admin/inquiries/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ status })
  });
  openWorkspaceModal();
}

async function adminUploadEventFile(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const res = await fetch("/api/admin/events/upload", {
    method: "POST",
    headers: { Authorization: `Bearer ${authToken}` },
    body: fd
  });
  if (res.ok) {
    e.target.reset();
    await loadEventsGallery();
    alert("Event photo uploaded & added to Gallery!");
  }
}

function logoutStaff() {
  logoutActiveSession();
}

function closeModal(id) {
  document.getElementById(id).classList.remove("open");
}

document.addEventListener("DOMContentLoaded", () => {
  startIstClock();
  renderActiveUserBanner();
  loadLectures();
  loadEventsGallery();
  loadCalendar();
  loadNotices();
  loadMaterials();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
});
