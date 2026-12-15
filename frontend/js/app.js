// Production Frontend Controller (v8.5) - Pure Auto-Slide Hero + Standalone PWA + Public Time Table + About + Downloads
let heroSlides = [
  {
    tag: "DBT Star College & SPPU NEP 2020 Campus",
    title: "The Science and Soul of Higher Learning",
    desc: "From DBT Star science laboratories and AI/Python bootcamps to class lecture schedules and private teacher doubt rooms in New Sangvi, Pune.",
    ctaText: "VIEW CLASS TIME TABLE >",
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
let heroAutoRotateTimer = null;
let currentStudent = JSON.parse(localStorage.getItem("bgc_student") || "null");
let authToken = localStorage.getItem("bgc_staff_token") || "";
let currentStaff = JSON.parse(localStorage.getItem("bgc_staff_user") || "null");
let selectedRole = "faculty";
let activeLectureId = null;
let chatHistory = [];
let deferredPwaPrompt = null;

function syncStandaloneAppMode() {
  const isStandalone =
    window.matchMedia("(display-mode: standalone)").matches ||
    window.matchMedia("(display-mode: fullscreen)").matches ||
    window.navigator.standalone === true;
  document.body.classList.toggle("pwa-standalone", Boolean(isStandalone));
}

window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  deferredPwaPrompt = e;
  const btn = document.getElementById("pwa-install-btn");
  if (btn) btn.style.display = "inline-flex";
});

async function triggerPwaInstall() {
  if (!deferredPwaPrompt) {
    alert("App install karne ke liye browser ke menu (⋮ ya Share) se 'Install app' ya 'Add to Home Screen' chunein.");
    return;
  }
  deferredPwaPrompt.prompt();
  await deferredPwaPrompt.userChoice;
  deferredPwaPrompt = null;
  const btn = document.getElementById("pwa-install-btn");
  if (btn) btn.style.display = "none";
}

window.addEventListener("appinstalled", () => {
  const btn = document.getElementById("pwa-install-btn");
  if (btn) btn.style.display = "none";
  syncStandaloneAppMode();
});

// 15 Minutes Inactivity Limit (resets automatically while user interacts with page)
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

  const savedLastActive = Number(localStorage.getItem("bgc_last_activity") || lastActivityTime);
  if (Date.now() - savedLastActive > IDLE_TIMEOUT_MS) {
    logoutActiveSession("15 minute tak koi activity na hone ke karan aapko security ke liye logout kar diya gaya hai.");
    return;
  }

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

function renderHeroDots() {
  const dotsEl = document.getElementById("hero-dots");
  if (!dotsEl) return;
  dotsEl.innerHTML = heroSlides.map((_, i) => `
    <button type="button" class="hero-dot ${i === currentSlideIdx ? "active" : ""}" aria-label="Slide ${i + 1}" onclick="goToHeroSlide(${i})"></button>
  `).join("");
}

function applyHeroSlide(idx) {
  currentSlideIdx = (idx + heroSlides.length) % heroSlides.length;
  const s = heroSlides[currentSlideIdx];
  if (!s) return;
  document.getElementById("hero-tag").textContent = s.tag;
  document.getElementById("hero-title").textContent = s.title;
  document.getElementById("hero-desc").textContent = s.desc;
  const cta = document.getElementById("hero-cta");
  cta.textContent = s.ctaText;
  cta.href = s.ctaHref;
  document.getElementById("hero-bg").style.backgroundImage = s.bg;
  renderHeroDots();
}

function goToHeroSlide(idx) {
  applyHeroSlide(idx);
  startHeroAutoRotate(4500);
}

function startHeroAutoRotate(intervalMs = 4500) {
  if (heroAutoRotateTimer) clearInterval(heroAutoRotateTimer);
  heroAutoRotateTimer = setInterval(() => {
    if (heroSlides.length > 1) {
      applyHeroSlide(currentSlideIdx + 1);
    }
  }, intervalMs);
}

function openUnifiedLoginModal() {
  if (authToken && currentStaff) {
    openWorkspaceModal();
    return;
  }
  document.getElementById("auth-login-view").style.display = "block";
  document.getElementById("auth-otp-view").style.display = "none";
  document.getElementById("auth-modal").classList.add("open");
}

function openAuthModal(role = "faculty") {
  selectedRole = role;
  openUnifiedLoginModal();
}

function fillUnifiedDemo(type) {
  const idEl = document.getElementById("unified-id");
  const secEl = document.getElementById("unified-secret");
  if (type === "student") {
    idEl.value = "BGC-BCS-SY-2026-01";
    secEl.value = "9850112233";
  } else if (type === "admin") {
    idEl.value = "admin@bgc.edu.in";
    secEl.value = "Admin@BGC2026";
  } else {
    idEl.value = "faculty.cs@bgc.edu.in";
    secEl.value = "Faculty@BGC2026";
  }
}

async function submitUnifiedLogin(e) {
  e.preventDefault();
  const identifier = document.getElementById("unified-id").value.trim();
  const secret = document.getElementById("unified-secret").value.trim();

  const res = await fetch("/api/unified-login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ identifier, secret })
  });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "Invalid credentials");
    return;
  }

  closeModal("auth-modal");
  recordUserActivity();

  if (data.account_type === "student") {
    currentStudent = data.student;
    localStorage.setItem("bgc_student", JSON.stringify(currentStudent));
    renderActiveUserBanner();
    await loadLectures();
    await loadMaterials();
    document.getElementById("lectures-section").scrollIntoView({ behavior: "smooth" });
  } else {
    authToken = data.access_token;
    currentStaff = data.user;
    localStorage.setItem("bgc_staff_token", authToken);
    localStorage.setItem("bgc_staff_user", JSON.stringify(currentStaff));
    renderActiveUserBanner();
    await loadLectures();
    await loadMaterials();
    await openWorkspaceModal();
  }
}

function logoutStudent() {
  logoutActiveSession();
}

async function loadLectures() {
  const deptParam = currentStudent ? `?department=${encodeURIComponent(currentStudent.department)}` : "";
  const res = await fetch(`/api/lectures${deptParam}`);
  const lectures = await res.json();
  const banner = document.getElementById("student-banner");
  const isLoggedIn = Boolean(currentStudent || currentStaff);

  if (currentStudent) {
    banner.className = "alert-banner alert-success";
    banner.innerHTML = `<span>✓ Logged in as <strong>${currentStudent.name}</strong> (<code>${currentStudent.roll_id}</code>) • <strong>${currentStudent.department}</strong> Live Meet links &amp; Private Doubt Rooms unlocked.</span>`;
  } else if (currentStaff) {
    banner.className = "alert-banner alert-success";
    banner.innerHTML = `<span>✓ Logged in as <strong>${currentStaff.full_name}</strong> (${currentStaff.role.toUpperCase()} • ${currentStaff.department}) • Full lecture &amp; doubt room access active.</span> <button class="btn btn-purple btn-sm" onclick="openWorkspaceModal()">Open Workspace</button>`;
  } else {
    banner.className = "alert-banner alert-info";
    banner.innerHTML = `<span>📅 <strong>Public Class Lecture Time Table:</strong> Neeche sabhi classes ke lecture schedule diye gaye hain. Live Google Meet aur Doubt Room ke liye Student ya Staff account se login karein.</span> <button class="btn btn-purple btn-sm" onclick="openUnifiedLoginModal()">Student / Staff Login</button>`;
  }

  if (!isLoggedIn) {
    document.getElementById("lectures-grid").style.display = "block";
    document.getElementById("lectures-grid").innerHTML = `
      <div class="panel-box" style="padding:0;overflow-x:auto;">
        <table style="width:100%;border-collapse:collapse;font-size:13.5px;text-align:left;">
          <thead>
            <tr style="background:#F4F0FA;color:#4B2882;border-bottom:1px solid #E2E8F0;">
              <th style="padding:12px 14px;">Class / Std</th>
              <th style="padding:12px 14px;">Department</th>
              <th style="padding:12px 14px;">Lecture / Subject</th>
              <th style="padding:12px 14px;">Faculty</th>
              <th style="padding:12px 14px;">Time Slot</th>
            </tr>
          </thead>
          <tbody>
            ${lectures.map(l => `
              <tr style="border-bottom:1px solid #E2E8F0;">
                <td style="padding:12px 14px;font-weight:700;color:#0F172A;">${l.course_class}</td>
                <td style="padding:12px 14px;"><span style="font-size:11px;font-weight:700;color:#4B2882;background:#F4F0FA;padding:3px 8px;border-radius:6px;">${l.department}</span></td>
                <td style="padding:12px 14px;font-weight:600;">${l.subject}</td>
                <td style="padding:12px 14px;color:#475569;">${l.teacher_name}</td>
                <td style="padding:12px 14px;font-weight:600;color:#334155;">🕒 ${l.time_slot}</td>
              </tr>
            `).join("") || `<tr><td colspan="5" style="padding:16px;color:#64748B;">Abhi koi lecture schedule available nahi hai.</td></tr>`}
          </tbody>
        </table>
      </div>`;
    return;
  }

  document.getElementById("lectures-grid").style.display = "grid";
  document.getElementById("lectures-grid").innerHTML = lectures.map(l => `
    <div class="card">
      <div>
        <span style="font-size:11px;font-weight:800;color:#4B2882;background:#F4F0FA;padding:4px 9px;border-radius:6px;">${l.department}</span>
        <h3 style="font-size:17px;margin:10px 0 6px;">${l.subject}</h3>
        <p style="font-size:13px;color:#475569;"><strong>Class / Std:</strong> ${l.course_class}<br><strong>Faculty:</strong> ${l.teacher_name}<br><strong>Time:</strong> ${l.time_slot}</p>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px;padding-top:12px;border-top:1px solid #E2E8F0;">
        <a href="${l.meeting_link}" target="_blank" class="btn btn-purple btn-sm">📹 Google Meet</a>
        <button class="btn btn-outline btn-sm" onclick="openDoubtModal(${l.id})">💬 Doubt Room (${l.doubt_count})</button>
      </div>
    </div>
  `).join("");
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

async function downloadEventPhoto(url, filename) {
  try {
    const res = await fetch(url);
    const blob = await res.blob();
    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = filename || "bgc-event-photo.jpg";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 2000);
  } catch (e) {
    window.open(url, "_blank");
  }
}

function downloadCircularLetter(title, category, dateStr, description) {
  const safeName = (title || "circular-letter")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "") + ".txt";

  const content = [
    "PDEA's Baburaoji Gholap College, New Sangvi, Pune - 411027",
    "Affiliated to Savitribai Phule Pune University (SPPU)",
    "==========================================================",
    `Category : ${category}`,
    `Date     : ${dateStr}`,
    `Subject  : ${title}`,
    "==========================================================",
    "",
    description || ""
  ].join("\n");

  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = safeName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

async function loadEventsGallery() {
  const res = await fetch("/api/events");
  const events = await res.json();
  document.getElementById("events-gallery-grid").innerHTML = events.map((ev, idx) => {
    const cleanSlug = (ev.title || `event-${idx + 1}`).toLowerCase().replace(/[^a-z0-9]+/g, "-");
    const safeUrl = (ev.image_url || "").replace(/'/g, "\\'");
    return `
      <div class="event-card">
        <img src="${ev.image_url}" alt="${ev.title}" onerror="this.src='https://placehold.co/800x450/4B2882/FDE68A?text=BGC+Sangvi+Campus+Event';" />
        <div style="padding:18px;">
          <span style="font-size:11px;font-weight:700;color:#4B2882;background:#F4F0FA;padding:4px 9px;border-radius:6px;">${ev.tag}</span>
          <h4 style="font-size:16px;margin:8px 0 4px;">${ev.title}</h4>
          <p style="font-size:13px;color:#475569;">${ev.description}</p>
          <div style="margin-top:12px;">
            <button type="button" class="btn btn-outline btn-sm" onclick="downloadEventPhoto('${safeUrl}', '${cleanSlug}.jpg')">⬇ Download Photo</button>
          </div>
        </div>
      </div>`;
  }).join("");

  events.filter(e => e.featured_in_hero).forEach(ev => {
    if (!heroSlides.some(h => h.title === ev.title)) {
      heroSlides.push({
        tag: ev.tag, title: ev.title, desc: ev.description,
        ctaText: "VIEW CAMPUS EVENTS >", ctaHref: "#events-gallery-section", bg: `url('${ev.image_url}')`
      });
    }
  });
  applyHeroSlide(currentSlideIdx);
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
  document.getElementById("notices-list").innerHTML = items.map(n => {
    const encTitle = encodeURIComponent(n.title || "Circular");
    const encCat = encodeURIComponent(n.category || "Notice");
    const encDate = encodeURIComponent(n.created_at || "");
    const encDesc = encodeURIComponent(n.description || "");
    const externalUrl = n.file_url || n.link || n.attachment_url || "";
    const extraLinkBtn = externalUrl
      ? `<a href="${externalUrl}" target="_blank" rel="noopener" class="btn btn-purple btn-sm">📄 Open Attachment</a>`
      : "";

    return `
      <div class="list-item">
        <div style="font-size:11.5px;font-weight:700;color:#4B2882;">${n.category} • ${n.created_at}</div>
        <h4>${n.title}</h4>
        <p style="font-size:13px;color:#475569;">${n.description}</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px;">
          <button type="button" class="btn btn-outline btn-sm" onclick="downloadCircularLetter(decodeURIComponent('${encTitle}'), decodeURIComponent('${encCat}'), decodeURIComponent('${encDate}'), decodeURIComponent('${encDesc}'))">⬇ Download Circular</button>
          ${extraLinkBtn}
        </div>
      </div>`;
  }).join("");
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

function renderAdmissionProgressHtml(record) {
  const st = record.status || "Pending Review";
  const s1 = "done";
  const s2 = (st === "Docs Verified" || st === "Admitted") ? "done" : "active";
  const s3 = st === "Admitted" ? "done" : "";
  const rollText = record.roll_number ? ` • <strong>Roll No:</strong> <code>${record.roll_number}</code>` : "";

  return `
    <div class="alert-banner alert-info" style="margin-bottom:0;display:block;">
      <div><strong>${record.full_name}</strong> (${record.program} • ${record.class_year}) • <strong>Ref:</strong> <code>${record.ref_id}</code>${rollText}</div>
      <div style="margin-top:4px;font-size:12px;">Current Stage: <strong>${st}</strong></div>
      <div class="progress-steps">
        <div class="step-pill ${s1}">1. Form Submitted ✓</div>
        <div class="step-pill ${s2}">2. Docs Verification</div>
        <div class="step-pill ${s3}">3. Admitted &amp; Roll No.</div>
      </div>
    </div>`;
}

async function submitAdmission(e) {
  e.preventDefault();
  const [program, department, dept_code] = document.getElementById("adm-program").value.split("|");
  const full_name = document.getElementById("adm-name").value.trim();
  const class_year = document.getElementById("adm-year").value;
  const res = await fetch("/api/inquiries", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      full_name,
      phone: document.getElementById("adm-phone").value.trim(),
      department,
      dept_code,
      class_year,
      program,
      previous_percentage: document.getElementById("adm-score").value.trim(),
      message: document.getElementById("adm-note").value.trim()
    })
  });
  const data = await res.json();
  const box = document.getElementById("adm-confirmation");
  box.style.display = "block";
  box.innerHTML = renderAdmissionProgressHtml({
    ref_id: data.application_ref,
    full_name,
    program,
    class_year,
    status: "Pending Review",
    roll_number: null
  });
  document.getElementById("track-query-input").value = data.application_ref;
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
    box.innerHTML = `<div class="alert-banner alert-err" style="margin:0;">${data.detail}</div>`;
    return;
  }
  box.innerHTML = renderAdmissionProgressHtml(data);
}

function toggleAiChat(force) {
  const popup = document.getElementById("ai-chat-popup");
  const launcher = document.querySelector(".sticky-ai-launcher");
  const isOpen = typeof force === "boolean" ? force : !popup.classList.contains("open");
  popup.classList.toggle("open", isOpen);
  if (launcher) launcher.style.display = isOpen ? "none" : "inline-flex";
  if (isOpen) {
    setTimeout(() => {
      const inp = document.getElementById("ai-input");
      if (inp) inp.focus();
    }, 80);
  }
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
    await refreshFacultyWorkspace();
  } else {
    await refreshAdminWorkspace();
  }
}

async function refreshFacultyWorkspace() {
  const stuRes = await fetch("/api/staff/students", { headers: { Authorization: `Bearer ${authToken}` } });
  if (stuRes.status === 401) { logoutActiveSession("Session expire ho gaya hai."); return; }
  const stuData = await stuRes.json();
  document.getElementById("fac-stu-count").textContent = stuData.total_students;
  document.getElementById("ws-faculty-students").innerHTML = stuData.students.map(s => `
    <div class="list-item" style="font-size:12px;">
      <strong>${s.roll_number}</strong> • ${s.full_name}<br>
      <span style="color:#475569;">${s.class_year} (${s.program}) • 📱 ${s.phone}</span>
    </div>`).join("") || "<p style='font-size:13px;color:#64748B;'>No admitted students in your department yet.</p>";

  const lecRes = await fetch(`/api/lectures?department=${encodeURIComponent(currentStaff.department)}`);
  const lecs = await lecRes.json();
  document.getElementById("ws-my-lectures").innerHTML = lecs.map(l => `
    <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
      <div style="font-size:12px;"><strong>${l.subject}</strong> (${l.course_class})<br>${l.time_slot}</div>
      <button class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="facultyDeleteLecture(${l.id})">Delete</button>
    </div>`).join("");

  const res = await fetch("/api/staff/doubts", { headers: { Authorization: `Bearer ${authToken}` } });
  const doubts = await res.json();
  document.getElementById("ws-doubts-inbox").innerHTML = doubts.map(d => `
    <div class="list-item">
      <div style="font-size:11.5px;font-weight:700;color:#4B2882;">${d.subject} • ${d.topic_name} (${d.student_name})</div>
      <p style="font-weight:600;margin:4px 0;">Q: ${d.question}</p>
      ${d.status === "Resolved"
        ? `<div class="alert-banner alert-success" style="margin:0;">✓ Resolved: ${d.teacher_reply}</div>`
        : `<div style="display:flex;gap:8px;"><input id="rep-${d.id}" placeholder="Write reply..." /><button class="btn btn-purple btn-sm" onclick="replyDoubt(${d.id})">Reply</button></div>`
      }
    </div>`).join("") || "<p style='font-size:13px;color:#64748B;'>No student doubts yet.</p>";
}

async function facultyCreateLecture(e) {
  e.preventDefault();
  const res = await fetch("/api/staff/lectures", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      subject: document.getElementById("lec-subject").value.trim(),
      course_class: document.getElementById("lec-class").value.trim(),
      start_time: document.getElementById("lec-start").value,
      end_time: document.getElementById("lec-end").value,
      room_no: document.getElementById("lec-room").value.trim(),
      meeting_link: document.getElementById("lec-link").value.trim()
    })
  });
  if (res.ok) {
    e.target.reset();
    await refreshFacultyWorkspace();
    await loadLectures();
    alert("Lecture published!");
  }
}

async function facultyDeleteLecture(id) {
  await fetch(`/api/staff/lectures/${id}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${authToken}` }
  });
  await refreshFacultyWorkspace();
  await loadLectures();
}

async function facultyUploadMaterial(e) {
  e.preventDefault();
  const res = await fetch("/api/staff/materials", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      title: document.getElementById("mat-title").value.trim(),
      department: currentStaff.department,
      course_year: document.getElementById("mat-year").value.trim(),
      subject: document.getElementById("mat-subject").value.trim(),
      resource_link: document.getElementById("mat-link").value.trim(),
      notes_summary: document.getElementById("mat-summary").value.trim()
    })
  });
  if (res.ok) {
    e.target.reset();
    await loadMaterials();
    alert("Study Notes published!");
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
  await refreshFacultyWorkspace();
  await loadLectures();
}

async function refreshAdminWorkspace() {
  const stuRes = await fetch("/api/staff/students", { headers: { Authorization: `Bearer ${authToken}` } });
  if (stuRes.status === 401) { logoutActiveSession("Session expire ho gaya hai."); return; }
  const stuData = await stuRes.json();
  document.getElementById("adm-total-stu-count").textContent = stuData.total_students;
  document.getElementById("ws-admin-all-students").innerHTML = stuData.students.map(s => `
    <div class="list-item" style="font-size:12px;">
      <strong>${s.roll_number}</strong> • ${s.full_name}<br>
      <span style="color:#475569;">${s.department} (${s.class_year}) • 📱 ${s.phone}</span>
    </div>`).join("") || "<p style='font-size:13px;color:#64748B;'>No admitted students yet.</p>";

  const stfRes = await fetch("/api/admin/staff", { headers: { Authorization: `Bearer ${authToken}` } });
  const staffRows = await stfRes.json();
  document.getElementById("ws-staff-list").innerHTML = staffRows.map(u => `
    <div class="list-item" style="font-size:12px;">
      <strong>${u.full_name}</strong> (${u.role.toUpperCase()})<br>
      <span style="color:#475569;">${u.department} • ${u.email} • 📱 ${u.phone}</span>
      <div style="display:flex;gap:6px;margin-top:6px;">
        <input id="newpass-${u.id}" type="text" placeholder="New password (min 6 chars)" style="padding:5px 8px;font-size:11.5px;" />
        <button type="button" class="btn btn-gold btn-sm" onclick="adminSetStaffPassword(${u.id}, '${u.full_name.replace(/'/g, "\\'")}')">Set Password</button>
      </div>
    </div>`).join("");

  const inqRes = await fetch("/api/admin/inquiries", { headers: { Authorization: `Bearer ${authToken}` } });
  const rows = await inqRes.json();
  document.getElementById("ws-inquiries-list").innerHTML = rows.map(r => `
    <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
      <div style="font-size:12.5px;"><strong>${r.ref}</strong> • ${r.full_name} (${r.program})<br>📱 ${r.phone} ${r.roll_number ? `• <span style="color:#059669;font-weight:700;">Roll: ${r.roll_number}</span>` : ""}</div>
      <select style="width:auto;" onchange="adminUpdateStatus(${r.id}, this.value)">
        <option ${r.status === "Pending Review" ? "selected" : ""}>Pending Review</option>
        <option ${r.status === "Docs Verified" ? "selected" : ""}>Docs Verified</option>
        <option ${r.status === "Admitted" ? "selected" : ""}>Admitted</option>
      </select>
    </div>`).join("");

  const notRes = await fetch("/api/notices");
  const notices = await notRes.json();
  document.getElementById("ws-notices-list").innerHTML = notices.map(n => `
    <div class="list-item" style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
      <div style="font-size:12px;"><strong>${n.title}</strong> (${n.category})</div>
      <button class="btn btn-outline btn-sm" style="color:#DC2626;" onclick="adminDeleteNotice(${n.id})">Delete</button>
    </div>`).join("");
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
      password: document.getElementById("stf-pass").value,
      role: document.getElementById("stf-role").value,
      department: document.getElementById("stf-dept").value
    })
  });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "Failed to add staff");
    return;
  }
  e.target.reset();
  await refreshAdminWorkspace();
  alert("Teacher / Staff login created successfully!");
}

async function adminSetStaffPassword(staffId, staffName) {
  const input = document.getElementById(`newpass-${staffId}`);
  const new_password = input.value.trim();
  if (new_password.length < 6) {
    alert("Password kam se kam 6 characters ka hona chahiye.");
    return;
  }
  const res = await fetch(`/api/admin/staff/${staffId}/password`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ new_password })
  });
  const data = await res.json();
  if (!res.ok) {
    alert(data.detail || "Failed to update password");
    return;
  }
  input.value = "";
  alert(`${staffName} ka naya password save ho gaya hai!`);
}

async function adminDirectEnrollStudent(e) {
  e.preventDefault();
  const [program, department, dept_code] = document.getElementById("adm-direct-program").value.split("|");
  const createRes = await fetch("/api/inquiries", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      full_name: document.getElementById("adm-direct-name").value.trim(),
      phone: document.getElementById("adm-direct-phone").value.trim(),
      department,
      dept_code,
      class_year: document.getElementById("adm-direct-year").value,
      program,
      previous_percentage: "Office Direct Admission",
      message: "Enrolled by Office Admin"
    })
  });
  const created = await createRes.json();
  const newId = Number(created.application_ref.split("-").pop());
  await fetch(`/api/admin/inquiries/${newId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ status: "Admitted" })
  });
  e.target.reset();
  await refreshAdminWorkspace();
  alert("Student enrolled & Class Roll Number generated!");
}

async function adminUpdateStatus(id, status) {
  await fetch(`/api/admin/inquiries/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({ status })
  });
  await refreshAdminWorkspace();
}

async function adminCreateNotice(e) {
  e.preventDefault();
  const res = await fetch("/api/staff/notices", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      title: document.getElementById("not-title").value.trim(),
      category: document.getElementById("not-cat").value,
      description: document.getElementById("not-desc").value.trim(),
      badge: "NEW"
    })
  });
  if (res.ok) {
    e.target.reset();
    await refreshAdminWorkspace();
    await loadNotices();
    alert("Notice published!");
  }
}

async function adminDeleteNotice(id) {
  await fetch(`/api/admin/notices/${id}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${authToken}` }
  });
  await refreshAdminWorkspace();
  await loadNotices();
}

async function adminCreateCalendar(e) {
  e.preventDefault();
  const res = await fetch("/api/admin/calendar", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` },
    body: JSON.stringify({
      event_date: document.getElementById("cal-date").value.trim(),
      event_type: document.getElementById("cal-type").value,
      title: document.getElementById("cal-title").value.trim(),
      details: document.getElementById("cal-details").value.trim()
    })
  });
  if (res.ok) {
    e.target.reset();
    await loadCalendar();
    alert("Calendar event added!");
  }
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
  syncStandaloneAppMode();
  startIstClock();
  applyHeroSlide(0);
  startHeroAutoRotate(4500);

  const heroEl = document.getElementById("hero-section");
  if (heroEl) {
    heroEl.addEventListener("mouseenter", () => {
      if (heroAutoRotateTimer) clearInterval(heroAutoRotateTimer);
    });
    heroEl.addEventListener("mouseleave", () => startHeroAutoRotate(4500));
    heroEl.addEventListener("touchstart", () => {
      if (heroAutoRotateTimer) clearInterval(heroAutoRotateTimer);
    }, { passive: true });
    heroEl.addEventListener("touchend", () => startHeroAutoRotate(4500), { passive: true });
  }

  document.querySelectorAll('.sub-nav .nav-links a[href^="#"]').forEach((link) => {
    link.addEventListener("click", () => {
      link.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "center" });
    });
  });

  renderActiveUserBanner();
  loadLectures();
  loadEventsGallery();
  loadCalendar();
  loadNotices();
  loadMaterials();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
});
