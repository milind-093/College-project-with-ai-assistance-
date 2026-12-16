import os
import re
import httpx
from sqlalchemy.orm import Session
from app.config import settings
from app.models import (
    AcademicCalendarEvent,
    AcademicClass,
    CampusNotice,
    KnowledgeChunk,
    LiveLecture,
)


def _detect_website_action(message: str) -> dict | None:
    q = (message or "").lower()

    if any(k in q for k in ["login", "sign in", "dashboard", "portal kholo", "लॉगिन", "लॉगिन करा"]):
        return {"type": "open_login", "label": "Open Campus Login"}

    if any(k in q for k in ["track", "status", "reference id", "ref id", "application status", "ट्रैक", "स्टेटस"]):
        return {"type": "scroll_section", "target": "admissions-calendar-section", "label": "Go to Admission Tracker"}

    if any(k in q for k in ["admission", "apply", "enroll", "form", "fees", "प्रवेश", "एडमिशन"]):
        return {"type": "scroll_section", "target": "admissions-calendar-section", "label": "Open Admission Form"}

    if any(k in q for k in ["notice", "circular", "exam form", "abc id", "result", "परिपत्रक", "नोटिस"]):
        return {"type": "scroll_section", "target": "notices-section", "label": "View Live Circulars"}

    if any(k in q for k in ["course", "department", "bcs", "bcom", "bsc", "faculty", "कोर्स", "विभाग"]):
        return {"type": "scroll_section", "target": "courses-directory-section", "label": "Explore Courses & Faculty"}

    if any(k in q for k in ["event", "gallery", "photo", "fest", "इव्हेंट", "फोटो"]):
        return {"type": "scroll_section", "target": "events-gallery-section", "label": "View Events Gallery"}

    if any(k in q for k in ["scholarship", "mahadbt", "ebc", "शिष्यवृत्ती", "स्कॉलरशिप"]):
        return {"type": "scroll_section", "target": "about-scholarships-section", "label": "Scholarship Info"}

    return None


def _build_live_campus_context(db: Session, query: str) -> str:
    q_words = set(re.findall(r"[a-zA-Z0-9\u0900-\u097F]{2,}", (query or "").lower()))

    chunks = db.query(KnowledgeChunk).all()
    scored_chunks = []
    for ch in chunks:
        hay = f"{ch.title} {ch.content}".lower()
        score = sum(1 for w in q_words if w in hay)
        scored_chunks.append((score, ch))
    scored_chunks.sort(key=lambda x: x[0], reverse=True)
    top_chunks = [c for _, c in scored_chunks[:4]]

    notices = db.query(CampusNotice).order_by(CampusNotice.id.desc()).limit(4).all()
    events = db.query(AcademicCalendarEvent).order_by(AcademicCalendarEvent.id.desc()).limit(4).all()
    classes = db.query(AcademicClass).order_by(AcademicClass.sort_order.asc()).limit(12).all()
    lectures = db.query(LiveLecture).filter(LiveLecture.is_active == True).limit(4).all()  # noqa: E712

    lines = [
        "INSTITUTE: PDEA's Baburaoji Gholap College, New Sangvi, Pune - 411027 (Affiliated to SPPU).",
    ]

    if top_chunks:
        lines.append("CAMPUS KNOWLEDGE BASE:")
        for c in top_chunks:
            lines.append(f"- {c.title}: {c.content}")

    if classes:
        cls_names = ", ".join(c.name for c in classes)
        lines.append(f"ACTIVE CLASSES / STANDARDS: {cls_names}")

    if notices:
        lines.append("LATEST CIRCULARS & NOTICES:")
        for n in notices:
            lines.append(f"- [{n.category}] {n.title}: {n.description}")

    if events:
        lines.append("UPCOMING ACADEMIC CALENDAR:")
        for ev in events:
            lines.append(f"- {ev.event_date} ({ev.event_type}): {ev.title} — {ev.details}")

    if lectures:
        lines.append("ACTIVE LIVE LECTURES:")
        for l in lectures:
            lines.append(f"- {l.subject} ({l.course_class}) by {l.teacher_name} at {l.time_slot}")

    return "\n".join(lines)


def _fallback_campus_reply(message: str, context_text: str) -> str:
    q = (message or "").lower()
    if any(k in q for k in ["document", "admission", "प्रवेश", "कागदपत्रे", "दस्तावेज"]):
        return (
            "For BGC Sangvi admissions, keep your 10th/12th marksheet, Leaving Certificate (LC/TC), "
            "Aadhaar card, passport-size photos, ABC ID, and Caste/Income/Domicile certificates (if applicable) ready. "
            "You can submit your inquiry in the Admissions section on this page and track it using your BGC-2026 reference ID."
        )
    if any(k in q for k in ["scholarship", "mahadbt", "ebc", "शिष्यवृत्ती", "स्कॉलरशिप"]):
        return (
            "Eligible students at Baburaoji Gholap College can apply through the MahaDBT portal for Post-Matric "
            "Scholarships and EBC schemes. Ensure Aadhaar bank seeding, income certificate, and biometric verification "
            "at Admin Block Counter 3 before the deadline."
        )
    if any(k in q for k in ["course", "bcs", "bcom", "bsc", "department", "कोर्स"]):
        return (
            "BGC Sangvi offers 35+ UG, PG, B.Voc, and SPPU Ph.D. programs across Computer Science (BCS/M.Sc.), "
            "Commerce (B.Com NEP Honours/M.Com), Science (Chemistry, Biotech), and Arts & Humanities, along with 1st to 10th Std modules."
        )
    if any(k in q for k in ["exam", "sppu", "abc id", "circular", "notice", "परीक्षा"]):
        return (
            "Students must link their DigiLocker ABC ID on their SPPU student profile before submitting semester exam forms. "
            "Check the Live SPPU Circulars section below for the latest dates and PDF attachments."
        )
    return (
        "Namaskar! Welcome to PDEA's Baburaoji Gholap College, New Sangvi, Pune. "
        "I can help you with admissions, application tracking, courses, MahaDBT scholarships, SPPU exam circulars, and portal login."
    )


async def generate_campus_reply(message: str, db: Session, history: list[dict] | None = None) -> dict:
    clean_msg = (message or "").strip()
    if not clean_msg:
        return {"reply": "Please type a question about BGC Sangvi campus.", "action": None}

    context_text = _build_live_campus_context(db, clean_msg)
    action = _detect_website_action(clean_msg)
    api_key = (settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")).strip()

    if not api_key:
        return {
            "reply": _fallback_campus_reply(clean_msg, context_text),
            "action": action,
            "source": "campus_kb",
        }

    system_prompt = (
        "You are BG-AI, the official bilingual/trilingual campus assistant for PDEA's Baburaoji Gholap College, "
        "New Sangvi, Pune (affiliated to SPPU). Reply in the same language as the user (English, Hindi, or Marathi). "
        "Keep answers accurate, concise (3-5 lines), warm, and grounded strictly in the provided live campus context.\n\n"
        f"{context_text}"
    )

    contents = []
    for item in (history or [])[-6:]:
        role = "model" if item.get("role") in {"bot", "model", "assistant"} else "user"
        txt = str(item.get("text") or item.get("content") or "").strip()
        if txt:
            contents.append({"role": role, "parts": [{"text": txt}]})
    contents.append({"role": "user", "parts": [{"text": clean_msg}]})

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={api_key}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.35, "maxOutputTokens": 350},
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts") or []
                    reply_text = "".join(p.get("text", "") for p in parts).strip()
                    if reply_text:
                        return {
                            "reply": reply_text,
                            "action": action,
                            "source": "gemini_live",
                        }
    except Exception:
        pass

    return {
        "reply": _fallback_campus_reply(clean_msg, context_text),
        "action": action,
        "source": "campus_kb_fallback",
    }
