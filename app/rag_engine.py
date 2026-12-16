from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import Session
from app.database import Base


class CampusKnowledgeItem(Base):
    __tablename__ = "campus_knowledge_items"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(120), default="BGC Sangvi Handbook")
    category = Column(String(60), default="General")
    text = Column(Text, nullable=False)


DEFAULT_CAMPUS_FACTS = [
    (
        "BGC Sangvi Prospectus",
        "Admissions",
        "PDEA's Baburaoji Gholap College is located in New Sangvi, Pune - 411027, affiliated with Savitribai Phule Pune University (SPPU) under NEP 2020. Office hours: Mon-Sat, 10:00 AM to 5:30 PM.",
    ),
    (
        "Admission Documents",
        "Admissions",
        "Documents required for admission: 10th and 12th Marksheets, Original Leaving Certificate (LC), Aadhaar Card with bank seeding, ABC ID, Caste & Validity Certificate (if applicable), Non-Creamy Layer, and Income Certificate.",
    ),
    (
        "Scholarships & Fees",
        "Scholarship",
        "Eligible students can apply on MahaDBT for Post-Matric Scholarships, Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti (EBC), and applicable category/minority schemes.",
    ),
    (
        "Academic Programs",
        "Courses",
        "The college offers 35+ UG, PG, and B.Voc programs including B.Sc. Computer Science (BCS), B.Com, B.Sc., B.A., and 7 SPPU Ph.D. research centres with DBT Star science laboratories.",
    ),
    (
        "SPPU Exams & ABC ID",
        "Exams",
        "Students must link their Digilocker ABC ID on their SPPU profile before submitting semester examination forms and carry hall tickets and certified lab journals for practicals.",
    ),
]


def seed_default_knowledge(db: Session) -> None:
    Base.metadata.create_all(bind=db.get_bind())
    if db.query(CampusKnowledgeItem).count() > 0:
        return
    for src, cat, txt in DEFAULT_CAMPUS_FACTS:
        db.add(CampusKnowledgeItem(source=src, category=cat, text=txt))
    db.commit()


def retrieve_relevant_context(query: str, db: Session, top_k: int = 4) -> list[dict]:
    seed_default_knowledge(db)
    items = db.query(CampusKnowledgeItem).all()
    if not items:
        return [{"source": s, "text": t} for s, _, t in DEFAULT_CAMPUS_FACTS[:top_k]]

    q_words = {w.strip(".,?!:;()\"'").lower() for w in query.split() if len(w.strip(".,?!:;()\"'")) > 2}
    scored = []
    for item in items:
        hay = f"{item.source} {item.category} {item.text}".lower()
        score = sum(1 for w in q_words if w in hay)
        scored.append((score, item))

    scored.sort(key=lambda pair: (-pair[0], pair[1].id))
    chosen = [it for sc, it in scored if sc > 0][:top_k]
    if not chosen:
        chosen = [it for _, it in scored[:top_k]]

    return [{"source": it.source, "text": it.text} for it in chosen]
