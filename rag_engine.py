import math
import re
from collections import Counter
from sqlalchemy.orm import Session
from app.database import Notice, StudyMaterial, LectureSchedule, LectureDoubt, AcademicCalendarEvent

STATIC_CAMPUS_CHUNKS = [
    {
        "source": "Institutional Profile",
        "text": (
            "PDEA's Baburaoji Gholap College, Sangvi, Pune - 411027 (pdeabgcollege.edu.in) was established in June 1989 "
            "by Pune District Education Association (PDEA). Permanently affiliated to Savitribai Phule Pune University (SPPU), "
            "College Code AYU0149, NAAC Re-accredited, DBT Star College, DST-FIST supported, with 7 SPPU Ph.D. Research Centres."
        ),
    },
    {
        "source": "Programs & NEP 2020",
        "text": (
            "Programs offered: B.Sc. Computer Science (BCS), M.Sc. Computer Science, B.Sc. (Chemistry, Biotech, Physics, Botany, Env. Science), "
            "B.Com, BBA (CA), M.Com, B.A. & M.A. (English, Marathi, Economics, History, Politics), and UGC B.Voc (Software Dev, Fashion Tech, Retail)."
        ),
    },
    {
        "source": "Admissions & Documents",
        "text": (
            "Documents required for admission: 10th & 12th Marksheets, Original Leaving Certificate (LC), Aadhaar Card, "
            "DigiLocker ABC ID, Caste & Validity Certificate (if applicable), Non-Creamy Layer, and Income Certificate. "
            "Office timing: Mon-Sat 10:00 AM to 5:30 PM, Sangvi Campus."
        ),
    },
    {
        "source": "MahaDBT Scholarships",
        "text": (
            "MahaDBT Post-Matric Scholarships (SC/ST/OBC/VJNT/SBC), Rajarshi Shahu Maharaj EBC Fee Concession (income below Rs 8 Lakh), "
            "Minority Scholarship, and SPPU Earn & Learn Scheme."
        ),
    },
]


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9\u0900-\u097f]{2,}", text.lower())


def retrieve_relevant_context(query: str, db: Session, top_k: int = 4) -> list[dict]:
    corpus = list(STATIC_CAMPUS_CHUNKS)

    for n in db.query(Notice).order_by(Notice.created_at.desc()).limit(5).all():
        corpus.append({"source": f"Circular ({n.category})", "text": f"{n.title}: {n.description}"})

    for lec in db.query(LectureSchedule).all():
        corpus.append({
            "source": f"Timetable ({lec.department})",
            "text": f"{lec.teacher_name} teaches {lec.subject} for {lec.course_class} ({lec.start_time}-{lec.end_time} IST).",
        })

    for d in db.query(LectureDoubt).filter(LectureDoubt.status == "Resolved").all():
        if d.teacher_reply:
            corpus.append({
                "source": f"Faculty Answer ({d.topic_name})",
                "text": f"Q: {d.question} | Answer by {d.replied_by}: {d.teacher_reply}",
            })

    for ev in db.query(AcademicCalendarEvent).all():
        corpus.append({"source": f"Calendar ({ev.event_date})", "text": f"{ev.event_date}: {ev.title} - {ev.details}"})

    for mat in db.query(StudyMaterial).limit(5).all():
        corpus.append({"source": f"Notes ({mat.department})", "text": f"{mat.title} by {mat.faculty_name}: {mat.notes_summary}"})

    q_tokens = _tokenize(query)
    if not q_tokens:
        return corpus[:top_k]

    doc_tokens = [_tokenize(c["text"] + " " + c["source"]) for c in corpus]
    n_docs = len(doc_tokens)
    df = Counter()
    for tokens in doc_tokens:
        for t in set(tokens):
            df[t] += 1

    idf = {t: math.log((n_docs + 1) / (freq + 1)) + 1.0 for t, freq in df.items()}
    q_tf = Counter(q_tokens)
    q_vec = {t: (cnt / len(q_tokens)) * idf.get(t, 1.0) for t, cnt in q_tf.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    scored = []
    for idx, tokens in enumerate(doc_tokens):
        if not tokens:
            continue
        tf = Counter(tokens)
        d_vec = {t: (cnt / len(tokens)) * idf.get(t, 1.0) for t, cnt in tf.items()}
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        dot = sum(q_vec.get(t, 0.0) * d_vec.get(t, 0.0) for t in q_vec)
        scored.append((dot / (q_norm * d_norm), corpus[idx]))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:top_k]]
