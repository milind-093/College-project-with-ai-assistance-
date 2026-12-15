import hmac
import os
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Header, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database import (
    init_db,
    get_db,
    StaffUser,
    PasswordResetOTP,
    Notice,
    StudyMaterial,
    LectureSchedule,
    LectureDoubt,
    AcademicCalendarEvent,
    CampusEventPhoto,
    AdmissionInquiry,
)
from app.security import (
    hash_password,
    verify_password,
    generate_numeric_otp,
    hash_otp,
    create_access_token,
    decode_access_token,
)
from app.otp_service import dispatch_real_time_otp
from app.guardrails import inspect_and_sanitize_input
from app.ai_service import generate_campus_reply

IST = timezone(timedelta(hours=5, minutes=30))

app = FastAPI(
    title="PDEA's Baburaoji Gholap College Production API v8",
    description="Zero-Cost Production Web App & PWA with Unified Login, Real-Time Dual OTP, Course-Restricted Classes, Auto Roll Numbers & Event Gallery",
    version="8.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


def _normalize_indian_mobile(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return digits


class UnifiedLoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=150)
    secret: str = Field(..., min_length=4, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=150)
    password: str = Field(..., min_length=4, max_length=128)
    expected_role: Optional[str] = None


class StudentVerifyRequest(BaseModel):
    roll_id: str = Field(..., min_length=4, max_length=64)
    phone: str = Field(..., min_length=10, max_length=15)


class ForgotOtpRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=150)
    phone: str = Field(..., min_length=10, max_length=15)


class ForgotOtpVerifyReset(BaseModel):
    email: str = Field(..., min_length=4, max_length=150)
    phone: str = Field(..., min_length=10, max_length=15)
    otp: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=6, max_length=128)


class StaffCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    phone: str = Field(..., min_length=10, max_length=15)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(..., pattern="^(admin|faculty)$")
    department: str = Field(..., min_length=2, max_length=100)


class AdminPasswordResetRequest(BaseModel):
    new_password: str = Field(..., min_length=6, max_length=128)


class ChatTurn(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: Optional[List[ChatTurn]] = []


class DoubtCreate(BaseModel):
    student_roll: str = Field(..., min_length=4, max_length=64)
    student_name: str = Field(..., min_length=2, max_length=120)
    student_class: str = Field(..., min_length=2, max_length=80)
    topic_name: str = Field(..., min_length=2, max_length=160)
    question: str = Field(..., min_length=3, max_length=1500)


class DoubtReplyCreate(BaseModel):
    teacher_reply: str = Field(..., min_length=2, max_length=2000)


class InquiryCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(default="student@bgc.edu.in", max_length=150)
    phone: str = Field(..., min_length=10, max_length=20)
    department: str = Field(..., min_length=2, max_length=80)
    dept_code: str = Field(default="GEN", max_length=20)
    class_year: str = Field(default="FY", max_length=16)
    program: str = Field(..., min_length=2, max_length=120)
    previous_percentage: Optional[str] = ""
    message: Optional[str] = ""


class InquiryStatusUpdate(BaseModel):
    status: str = Field(..., min_length=2, max_length=40)


class NoticeCreate(BaseModel):
    title: str = Field(..., min_length=4, max_length=255)
    category: str = Field(default="General", max_length=64)
    description: str = Field(..., min_length=5)
    badge: Optional[str] = Field(default="NEW", max_length=32)


class MaterialCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    department: str = Field(..., min_length=2, max_length=100)
    course_year: str = Field(..., min_length=2, max_length=64)
    subject: str = Field(..., min_length=2, max_length=120)
    resource_link: str = Field(default="https://www.pdeabgcollege.edu.in/", max_length=500)
    notes_summary: Optional[str] = ""


class LectureCreate(BaseModel):
    subject: str = Field(..., min_length=2, max_length=150)
    course_class: str = Field(..., min_length=2, max_length=80)
    day_of_week: str = Field(default="Mon - Sat", max_length=32)
    start_time: str = Field(default="10:30", max_length=16)
    end_time: str = Field(default="11:30", max_length=16)
    room_no: str = Field(default="Google Meet Live", max_length=64)
    meeting_link: Optional[str] = "https://meet.google.com/new"


class CalendarEventCreate(BaseModel):
    event_date: str = Field(..., min_length=3, max_length=40)
    title: str = Field(..., min_length=3, max_length=200)
    event_type: str = Field(default="Academic", max_length=64)
    details: str = Field(..., min_length=4)


class EventPhotoUrlCreate(BaseModel):
    tag: str = Field(..., min_length=2, max_length=80)
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=2)
    image_url: str = Field(..., min_length=5, max_length=500)
    featured_in_hero: bool = True


def get_current_staff(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization Bearer token")
    token = authorization.split(" ", 1)[1].strip()
    user_data = decode_access_token(token)
    if not user_data:
        raise HTTPException(status_code=401, detail="Session expired or invalid token. Please login again.")
    return user_data


def require_admin(user: dict = Depends(get_current_staff)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user


@app.get("/api/health")
def health_check():
    now_ist = datetime.now(IST)
    return {
        "status": "ok",
        "college": "PDEA's Baburaoji Gholap College, Sangvi, Pune",
        "server_time_ist": now_ist.strftime("%A, %d %b %Y • %I:%M:%S %p IST"),
        "smtp_otp_configured": bool(settings.SMTP_USER and settings.SMTP_APP_PASSWORD),
        "firebase_phone_configured": bool(settings.FIREBASE_WEB_API_KEY),
    }


@app.post("/api/unified-login")
def unified_login(payload: UnifiedLoginRequest, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    secret = payload.secret.strip()

    staff = db.query(StaffUser).filter(StaffUser.email == ident.lower()).first()
    if staff:
        if not verify_password(secret, staff.password_hash):
            raise HTTPException(status_code=401, detail="Invalid Email or Password")
        token = create_access_token(
            user_id=staff.id,
            email=staff.email,
            role=staff.role,
            name=staff.full_name,
            department=staff.department,
        )
        return {
            "account_type": "staff",
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": staff.id,
                "full_name": staff.full_name,
                "email": staff.email,
                "phone": staff.phone,
                "role": staff.role,
                "department": staff.department,
            },
        }

    phone_10 = _normalize_indian_mobile(secret)
    stu = (
        db.query(AdmissionInquiry)
        .filter(
            AdmissionInquiry.roll_number == ident.upper(),
            AdmissionInquiry.status == "Admitted",
        )
        .first()
    )
    if stu and _normalize_indian_mobile(stu.phone) == phone_10 and len(phone_10) >= 10:
        return {
            "account_type": "student",
            "student": {
                "roll_id": stu.roll_number,
                "name": stu.full_name,
                "department": stu.department,
                "class_year": stu.class_year,
                "program": stu.program,
            },
        }

    raise HTTPException(status_code=401, detail="Invalid Email/Password or Roll ID/Mobile")


@app.post("/api/student/verify")
def verify_admitted_student(payload: StudentVerifyRequest, db: Session = Depends(get_db)):
    roll_clean = payload.roll_id.strip().upper()
    phone_10 = _normalize_indian_mobile(payload.phone)
    stu = (
        db.query(AdmissionInquiry)
        .filter(
            AdmissionInquiry.roll_number == roll_clean,
            AdmissionInquiry.status == "Admitted",
        )
        .first()
    )
    if not stu or _normalize_indian_mobile(stu.phone) != phone_10:
        raise HTTPException(
            status_code=401,
            detail="Enrollment not found. Only admitted students with an Office-approved Roll Number can access department classes.",
        )
    return {
        "roll_id": stu.roll_number,
        "name": stu.full_name,
        "department": stu.department,
        "class_year": stu.class_year,
        "program": stu.program,
    }


@app.get("/api/admissions/track")
def track_admission(q: str, db: Session = Depends(get_db)):
    clean = q.strip()
    phone_10 = _normalize_indian_mobile(clean)
    rows = db.query(AdmissionInquiry).all()
    for r in rows:
        ref = f"BGC-2026-{r.id:04d}"
        if ref.lower() == clean.lower() or (r.roll_number and r.roll_number.lower() == clean.lower()) or _normalize_indian_mobile(r.phone) == phone_10:
            return {
                "ref_id": ref,
                "full_name": r.full_name,
                "program": r.program,
                "department": r.department,
                "class_year": r.class_year,
                "status": r.status,
                "roll_number": r.roll_number,
                "phone": r.phone,
            }
    raise HTTPException(status_code=404, detail="No admission record found for that Reference ID or Mobile Number.")


@app.post("/api/auth/login")
def staff_login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(StaffUser).filter(StaffUser.email == payload.email.strip().lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid Email or Password")

    if payload.expected_role and user.role != payload.expected_role:
        raise HTTPException(
            status_code=403,
            detail=f"This account belongs to '{user.role.upper()}', not '{payload.expected_role.upper()}'. Switch tab.",
        )

    token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
        name=user.full_name,
        department=user.department,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "phone": user.phone,
            "role": user.role,
            "department": user.department,
        },
    }


@app.post("/api/auth/forgot-password/request-otp")
async def request_password_reset_otp(payload: ForgotOtpRequest, db: Session = Depends(get_db)):
    email_clean = payload.email.strip().lower()
    phone_10 = _normalize_indian_mobile(payload.phone)

    user = db.query(StaffUser).filter(StaffUser.email == email_clean).first()
    if not user or _normalize_indian_mobile(user.phone) != phone_10:
        raise HTTPException(
            status_code=404,
            detail="Email and registered mobile number do not match any Faculty/Admin record.",
        )

    otp_code = generate_numeric_otp(6)
    otp_record = PasswordResetOTP(
        email=email_clean,
        phone=phone_10,
        otp_hash=hash_otp(otp_code, email_clean),
        expires_at=int(time.time()) + 300,
        attempts=0,
        used=False,
    )
    db.add(otp_record)
    db.commit()

    delivery = await dispatch_real_time_otp(email_clean, otp_code, user.full_name)
    masked_phone = f"XXXXXX{phone_10[-4:]}"
    return {
        "status": "otp_sent",
        "message": (
            f"6-digit OTP sent to {email_clean} (verified with mobile {masked_phone}). Valid for 5 minutes."
            if delivery["email_delivered"]
            else f"6-digit OTP generated for {email_clean} / {masked_phone} (valid 5 min)."
        ),
        "channel": delivery["delivery_channel"],
        "demo_otp": None if delivery["email_delivered"] else otp_code,
    }


@app.post("/api/auth/forgot-password/verify-reset")
def verify_otp_and_reset_password(payload: ForgotOtpVerifyReset, db: Session = Depends(get_db)):
    email_clean = payload.email.strip().lower()
    phone_10 = _normalize_indian_mobile(payload.phone)

    record = (
        db.query(PasswordResetOTP)
        .filter(
            PasswordResetOTP.email == email_clean,
            PasswordResetOTP.phone == phone_10,
            PasswordResetOTP.used == False,  # noqa: E712
        )
        .order_by(PasswordResetOTP.id.desc())
        .first()
    )

    if not record:
        raise HTTPException(status_code=400, detail="No active OTP request found. Request a new OTP.")
    if int(time.time()) > record.expires_at:
        record.used = True
        db.commit()
        raise HTTPException(status_code=400, detail="OTP expired. Request a new OTP.")
    if record.attempts >= 3:
        record.used = True
        db.commit()
        raise HTTPException(status_code=429, detail="Maximum attempts exceeded. Request a new OTP.")

    if not hmac.compare_digest(hash_otp(payload.otp, email_clean), record.otp_hash):
        record.attempts += 1
        db.commit()
        raise HTTPException(status_code=400, detail=f"Invalid OTP. Attempts left: {3 - record.attempts}")

    user = db.query(StaffUser).filter(StaffUser.email == email_clean).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.password_hash = hash_password(payload.new_password)
    record.used = True
    db.commit()
    return {"status": "password_reset_success", "message": "OTP verified! New password encrypted & saved."}


@app.post("/api/chat")
async def chat_endpoint(payload: ChatRequest, db: Session = Depends(get_db)):
    history_dicts = [{"role": h.role, "content": h.content} for h in (payload.history or [])]
    return await generate_campus_reply(payload.message, db, history_dicts)


@app.get("/api/lectures")
def list_lectures(department: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(LectureSchedule).order_by(LectureSchedule.id.desc())
    if department:
        q = q.filter(LectureSchedule.department == department)
    rows = q.all()
    return [
        {
            "id": r.id,
            "teacher_email": r.teacher_email,
            "teacher_name": r.teacher_name,
            "department": r.department,
            "subject": r.subject,
            "course_class": r.course_class,
            "time_slot": f"{r.start_time} – {r.end_time} IST",
            "room_no": r.room_no,
            "meeting_link": r.meeting_link,
            "doubt_count": db.query(LectureDoubt).filter(LectureDoubt.lecture_id == r.id).count(),
        }
        for r in rows
    ]


@app.get("/api/lectures/{lecture_id}/doubts")
def list_lecture_doubts(lecture_id: int, student_roll: Optional[str] = None, db: Session = Depends(get_db)):
    lec = db.query(LectureSchedule).filter(LectureSchedule.id == lecture_id).first()
    if not lec:
        raise HTTPException(status_code=404, detail="Lecture not found")
    q = db.query(LectureDoubt).filter(LectureDoubt.lecture_id == lecture_id)
    if student_roll:
        q = q.filter(LectureDoubt.student_roll == student_roll.strip().upper())
    doubts = q.order_by(LectureDoubt.id.asc()).all()
    return {
        "lecture": {
            "id": lec.id,
            "subject": lec.subject,
            "teacher_name": lec.teacher_name,
            "course_class": lec.course_class,
            "meeting_link": lec.meeting_link,
        },
        "doubts": [
            {
                "id": d.id,
                "student_roll": d.student_roll,
                "student_name": d.student_name,
                "student_class": d.student_class,
                "topic_name": d.topic_name,
                "question": d.question,
                "teacher_reply": d.teacher_reply,
                "replied_by": d.replied_by,
                "status": d.status,
                "created_at": d.created_at,
            }
            for d in doubts
        ],
    }


@app.post("/api/lectures/{lecture_id}/doubts")
def post_student_doubt(lecture_id: int, payload: DoubtCreate, db: Session = Depends(get_db)):
    lec = db.query(LectureSchedule).filter(LectureSchedule.id == lecture_id).first()
    if not lec:
        raise HTTPException(status_code=404, detail="Lecture not found")

    guard = inspect_and_sanitize_input(payload.question)
    if not guard.allowed:
        raise HTTPException(status_code=400, detail=guard.block_reason)

    doubt = LectureDoubt(
        lecture_id=lecture_id,
        student_roll=payload.student_roll.strip().upper(),
        student_name=payload.student_name.strip(),
        student_class=payload.student_class.strip(),
        topic_name=payload.topic_name.strip(),
        question=guard.sanitized_text,
        status="Open",
    )
    db.add(doubt)
    db.commit()
    db.refresh(doubt)
    return {"status": "posted", "id": doubt.id}


@app.get("/api/events")
def list_event_photos(db: Session = Depends(get_db)):
    rows = db.query(CampusEventPhoto).order_by(CampusEventPhoto.id.desc()).all()
    return [
        {
            "id": e.id,
            "tag": e.tag,
            "title": e.title,
            "description": e.description,
            "image_url": e.image_url,
            "featured_in_hero": e.featured_in_hero,
        }
        for e in rows
    ]


@app.get("/api/calendar")
def list_calendar(db: Session = Depends(get_db)):
    return [
        {"id": e.id, "event_date": e.event_date, "title": e.title, "event_type": e.event_type, "details": e.details}
        for e in db.query(AcademicCalendarEvent).order_by(AcademicCalendarEvent.id.desc()).all()
    ]


@app.get("/api/notices")
def list_notices(db: Session = Depends(get_db)):
    return [
        {
            "id": n.id,
            "title": n.title,
            "category": n.category,
            "description": n.description,
            "badge": n.badge,
            "posted_by": n.posted_by,
            "created_at": n.created_at.strftime("%d %b %Y"),
        }
        for n in db.query(Notice).order_by(Notice.created_at.desc()).all()
    ]


@app.get("/api/materials")
def list_study_materials(department: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(StudyMaterial).order_by(StudyMaterial.created_at.desc())
    if department:
        q = q.filter(StudyMaterial.department == department)
    return [
        {
            "id": m.id,
            "title": m.title,
            "department": m.department,
            "course_year": m.course_year,
            "subject": m.subject,
            "resource_link": m.resource_link,
            "notes_summary": m.notes_summary,
            "faculty_name": m.faculty_name,
        }
        for m in q.all()
    ]


@app.post("/api/inquiries")
def submit_inquiry(payload: InquiryCreate, db: Session = Depends(get_db)):
    entry = AdmissionInquiry(
        full_name=payload.full_name,
        email=payload.email,
        phone=_normalize_indian_mobile(payload.phone),
        department=payload.department,
        dept_code=payload.dept_code,
        class_year=payload.class_year,
        program=payload.program,
        previous_percentage=payload.previous_percentage,
        message=payload.message,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {
        "status": "success",
        "application_ref": f"BGC-2026-{entry.id:04d}",
        "message": "Admission application submitted! Track status or wait for Office Admin approval to receive your Class Roll Number.",
    }


@app.get("/api/staff/students")
def staff_list_admitted_students(user: dict = Depends(get_current_staff), db: Session = Depends(get_db)):
    q = db.query(AdmissionInquiry).filter(AdmissionInquiry.status == "Admitted")
    if user["role"] != "admin":
        q = q.filter(AdmissionInquiry.department == user["department"])
    rows = q.order_by(AdmissionInquiry.roll_number.asc()).all()
    return {
        "total_students": len(rows),
        "department": "All Departments" if user["role"] == "admin" else user["department"],
        "students": [
            {
                "id": r.id,
                "roll_number": r.roll_number,
                "full_name": r.full_name,
                "department": r.department,
                "class_year": r.class_year,
                "program": r.program,
                "phone": r.phone,
            }
            for r in rows
        ],
    }


@app.get("/api/staff/doubts")
def staff_list_my_doubts(user: dict = Depends(get_current_staff), db: Session = Depends(get_db)):
    lecs = db.query(LectureSchedule).all()
    my_lec_ids = {
        l.id for l in lecs if user["role"] == "admin" or l.teacher_email == user["email"] or l.department == user["department"]
    }
    lec_map = {l.id: l for l in lecs}
    rows = db.query(LectureDoubt).filter(LectureDoubt.lecture_id.in_(my_lec_ids)).order_by(LectureDoubt.id.desc()).all()
    return [
        {
            "id": d.id,
            "lecture_id": d.lecture_id,
            "subject": lec_map[d.lecture_id].subject if d.lecture_id in lec_map else "General",
            "student_name": d.student_name,
            "student_class": d.student_class,
            "topic_name": d.topic_name,
            "question": d.question,
            "teacher_reply": d.teacher_reply,
            "replied_by": d.replied_by,
            "status": d.status,
        }
        for d in rows
    ]


@app.post("/api/staff/doubts/{doubt_id}/reply")
def staff_reply_doubt(
    doubt_id: int, payload: DoubtReplyCreate, user: dict = Depends(get_current_staff), db: Session = Depends(get_db)
):
    doubt = db.query(LectureDoubt).filter(LectureDoubt.id == doubt_id).first()
    if not doubt:
        raise HTTPException(status_code=404, detail="Doubt not found")
    doubt.teacher_reply = payload.teacher_reply.strip()
    doubt.replied_by = user["name"]
    doubt.status = "Resolved"
    db.commit()
    return {"status": "resolved", "id": doubt.id}


@app.post("/api/staff/lectures")
def staff_create_lecture(payload: LectureCreate, user: dict = Depends(get_current_staff), db: Session = Depends(get_db)):
    lec = LectureSchedule(
        teacher_email=user["email"],
        teacher_name=user["name"],
        department=user["department"],
        subject=payload.subject,
        course_class=payload.course_class,
        day_of_week=payload.day_of_week,
        start_time=payload.start_time,
        end_time=payload.end_time,
        room_no=payload.room_no,
        meeting_link=(payload.meeting_link or "https://meet.google.com/new").strip(),
    )
    db.add(lec)
    db.commit()
    db.refresh(lec)
    return {"status": "created", "id": lec.id}


@app.delete("/api/staff/lectures/{lecture_id}")
def staff_delete_lecture(lecture_id: int, user: dict = Depends(get_current_staff), db: Session = Depends(get_db)):
    item = db.query(LectureSchedule).filter(LectureSchedule.id == lecture_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if user["role"] != "admin" and item.teacher_email != user["email"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
    db.delete(item)
    db.commit()
    return {"status": "deleted"}


@app.post("/api/staff/notices")
def staff_create_notice(payload: NoticeCreate, user: dict = Depends(get_current_staff), db: Session = Depends(get_db)):
    notice = Notice(
        title=payload.title,
        category=payload.category,
        description=payload.description,
        badge=payload.badge or "NEW",
        posted_by=user["name"],
    )
    db.add(notice)
    db.commit()
    return {"status": "created", "id": notice.id}


@app.post("/api/staff/materials")
def staff_upload_material(payload: MaterialCreate, user: dict = Depends(get_current_staff), db: Session = Depends(get_db)):
    mat = StudyMaterial(
        title=payload.title,
        department=payload.department,
        course_year=payload.course_year,
        subject=payload.subject,
        resource_link=payload.resource_link,
        notes_summary=payload.notes_summary,
        faculty_name=user["name"],
    )
    db.add(mat)
    db.commit()
    return {"status": "created", "id": mat.id}


@app.post("/api/admin/events/url")
def admin_add_event_photo_url(payload: EventPhotoUrlCreate, _: dict = Depends(require_admin), db: Session = Depends(get_db)):
    ev = CampusEventPhoto(
        tag=payload.tag,
        title=payload.title,
        description=payload.description,
        image_url=payload.image_url,
        featured_in_hero=payload.featured_in_hero,
    )
    db.add(ev)
    db.commit()
    return {"status": "created", "id": ev.id}


@app.post("/api/admin/events/upload")
async def admin_upload_event_photo_file(
    tag: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    featured_in_hero: bool = Form(True),
    file: UploadFile = File(...),
    _: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename or "event.jpg")[1] or ".jpg"
    safe_name = f"event_{int(time.time())}{ext}"
    upload_dir = Path(__file__).resolve().parent.parent / "frontend" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / safe_name
    content = await file.read()
    dest.write_bytes(content)

    ev = CampusEventPhoto(
        tag=tag,
        title=title,
        description=description,
        image_url=f"/uploads/{safe_name}",
        featured_in_hero=featured_in_hero,
    )
    db.add(ev)
    db.commit()
    return {"status": "uploaded", "image_url": ev.image_url}


@app.post("/api/admin/calendar")
def admin_add_calendar_event(payload: CalendarEventCreate, _: dict = Depends(require_admin), db: Session = Depends(get_db)):
    ev = AcademicCalendarEvent(
        event_date=payload.event_date,
        title=payload.title,
        event_type=payload.event_type,
        details=payload.details,
    )
    db.add(ev)
    db.commit()
    return {"status": "created", "id": ev.id}


@app.get("/api/admin/inquiries")
def admin_list_inquiries(_: dict = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(AdmissionInquiry).order_by(AdmissionInquiry.id.desc()).all()
    return [
        {
            "id": r.id,
            "ref": f"BGC-2026-{r.id:04d}",
            "full_name": r.full_name,
            "phone": r.phone,
            "department": r.department,
            "class_year": r.class_year,
            "program": r.program,
            "previous_percentage": r.previous_percentage,
            "status": r.status,
            "roll_number": r.roll_number,
        }
        for r in rows
    ]


@app.patch("/api/admin/inquiries/{inquiry_id}")
def admin_update_inquiry_status(
    inquiry_id: int, payload: InquiryStatusUpdate, _: dict = Depends(require_admin), db: Session = Depends(get_db)
):
    row = db.query(AdmissionInquiry).filter(AdmissionInquiry.id == inquiry_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Inquiry not found")
    row.status = payload.status
    if payload.status == "Admitted" and not row.roll_number:
        admitted_count = db.query(AdmissionInquiry).filter(AdmissionInquiry.roll_number.isnot(None)).count()
        row.roll_number = f"BGC-{row.dept_code}-{row.class_year}-2026-{admitted_count + 1:02d}"
    db.commit()
    return {"status": "updated", "new_status": row.status, "roll_number": row.roll_number}


@app.delete("/api/admin/notices/{notice_id}")
def admin_delete_notice(notice_id: int, _: dict = Depends(require_admin), db: Session = Depends(get_db)):
    row = db.query(Notice).filter(Notice.id == notice_id).first()
    if row:
        db.delete(row)
        db.commit()
    return {"status": "deleted"}


@app.get("/api/admin/staff")
def admin_list_staff(_: dict = Depends(require_admin), db: Session = Depends(get_db)):
    return [
        {"id": u.id, "full_name": u.full_name, "email": u.email, "phone": u.phone, "role": u.role, "department": u.department}
        for u in db.query(StaffUser).order_by(StaffUser.id.asc()).all()
    ]


@app.post("/api/admin/staff")
def admin_create_staff(payload: StaffCreateRequest, _: dict = Depends(require_admin), db: Session = Depends(get_db)):
    email_clean = payload.email.strip().lower()
    if db.query(StaffUser).filter(StaffUser.email == email_clean).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    user = StaffUser(
        full_name=payload.full_name,
        email=email_clean,
        phone=_normalize_indian_mobile(payload.phone),
        password_hash=hash_password(payload.password),
        role=payload.role,
        department=payload.department,
    )
    db.add(user)
    db.commit()
    return {"status": "created", "id": user.id}


@app.patch("/api/admin/staff/{staff_id}/password")
def admin_set_staff_password(
    staff_id: int,
    payload: AdminPasswordResetRequest,
    _: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target_user = db.query(StaffUser).filter(StaffUser.id == staff_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Staff user not found")
    target_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"status": "password_updated", "message": f"Password updated for {target_user.full_name}"}


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend" if (BASE_DIR / "frontend" / "index.html").exists() else BASE_DIR

(FRONTEND_DIR / "uploads").mkdir(parents=True, exist_ok=True)
if (FRONTEND_DIR / "css").exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
if (FRONTEND_DIR / "js").exists():
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
if (FRONTEND_DIR / "icons").exists():
    app.mount("/icons", StaticFiles(directory=str(FRONTEND_DIR / "icons")), name="icons")
app.mount("/uploads", StaticFiles(directory=str(FRONTEND_DIR / "uploads")), name="uploads")


@app.get("/css/style.css")
def fallback_css():
    p = FRONTEND_DIR / "css" / "style.css"
    return FileResponse(str(p if p.exists() else BASE_DIR / "style.css"), media_type="text/css")


@app.get("/js/app.js")
def fallback_js():
    p = FRONTEND_DIR / "js" / "app.js"
    return FileResponse(str(p if p.exists() else BASE_DIR / "app.js"), media_type="application/javascript")


@app.get("/manifest.webmanifest")
def serve_manifest():
    p = FRONTEND_DIR / "manifest.webmanifest"
    return FileResponse(str(p if p.exists() else BASE_DIR / "manifest.webmanifest"), media_type="application/manifest+json")


@app.get("/sw.js")
def serve_service_worker():
    p = FRONTEND_DIR / "sw.js"
    return FileResponse(str(p if p.exists() else BASE_DIR / "sw.js"), media_type="application/javascript")


@app.get("/")
def serve_home():
    p = FRONTEND_DIR / "index.html"
    return FileResponse(str(p if p.exists() else BASE_DIR / "index.html"))
