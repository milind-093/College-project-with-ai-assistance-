import csv
import io
import os
import struct
import uuid
import zlib
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, Header, Query, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai_service import generate_campus_reply
from app.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
    request_password_reset_otp,
    verify_otp_and_reset_password,
)
from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import (
    AcademicCalendarEvent,
    AcademicClass,
    AdmissionInquiry,
    AssignmentItem,
    AssignmentSubmission,
    AttendanceRecord,
    CampusEventPhoto,
    CampusNotice,
    FacultyCategory,
    LectureDoubt,
    LiveLecture,
    StaffUser,
    StudentMark,
    StudyMaterial,
)
from app.rag_engine import seed_default_knowledge
from app.schemas import (
    AssignmentCreate,
    AssignmentSubmissionCreate,
    AssignmentSubmissionGrade,
    AttendanceCreate,
    CalendarCreate,
    ChatRequest,
    ClassCreate,
    DoubtCreate,
    DoubtReply,
    FacultyCategoryCreate,
    ForgotPasswordOtpRequest,
    ForgotPasswordVerifyResetRequest,
    InquiryCreate,
    InquiryStatusUpdate,
    LectureCreate,
    MarkCreate,
    MaterialCreate,
    NoticeCreate,
    StaffCreate,
    StaffPasswordUpdate,
    StaffUpdate,
    UnifiedLoginRequest,
)


class StudentPasswordUpdate(BaseModel):
    roll_number: str
    new_password: str


class StudentSelfPasswordChange(BaseModel):
    roll_number: str
    current_secret: str
    new_password: str


ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
ALLOWED_UPLOAD_MIME_TYPES = {"application/pdf", "image/jpeg", "image/png"}
MAX_UPLOAD_BYTES = max(1, int(settings.MAX_UPLOAD_MB)) * 1024 * 1024

os.makedirs("frontend/uploads", exist_ok=True)


def _build_pwa_png(size: int) -> bytes:
    """Generate a crisp purple-and-gold BGC 1989 crest PNG icon of `size x size` pixels."""
    border = max(4, size // 18)
    inner_border = max(2, size // 44)
    purple = (76, 29, 149)      # #4C1D95
    gold = (245, 158, 11)       # #F59E0B
    deep = (24, 14, 52)         # #180E34
    white = (255, 255, 255)     # #FFFFFF

    glyphs_main = {
        "B": [
            "11110",
            "10001",
            "10001",
            "11110",
            "10001",
            "10001",
            "11110",
        ],
        "G": [
            "01111",
            "10000",
            "10000",
            "10111",
            "10001",
            "10001",
            "01111",
        ],
        "C": [
            "01111",
            "10000",
            "10000",
            "10000",
            "10000",
            "10000",
            "01111",
        ],
    }

    glyphs_year = {
        "1": ["010", "110", "010", "010", "111"],
        "9": ["111", "101", "111", "001", "111"],
        "8": ["111", "101", "111", "101", "111"],
    }

    grid = [[purple for _ in range(size)] for _ in range(size)]

    for y in range(size):
        for x in range(size):
            if x < border or x >= size - border or y < border or y >= size - border:
                grid[y][x] = gold
            elif (
                (border + 2 <= x < border + 2 + inner_border and border + 2 <= y < size - border - 2)
                or (size - border - 2 - inner_border <= x < size - border - 2 and border + 2 <= y < size - border - 2)
                or (border + 2 <= y < border + 2 + inner_border and border + 2 <= x < size - border - 2)
                or (size - border - 2 - inner_border <= y < size - border - 2 and border + 2 <= x < size - border - 2)
            ):
                grid[y][x] = deep

    def _draw_bitmap(bitmap: list[str], start_x: int, start_y: int, scale: int, color: tuple[int, int, int]) -> None:
        for r_idx, row in enumerate(bitmap):
            for c_idx, ch in enumerate(row):
                if ch == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            py = start_y + r_idx * scale + dy
                            px = start_x + c_idx * scale + dx
                            if 0 <= py < size and 0 <= px < size:
                                grid[py][px] = color

    main_scale = max(3, size // 28)
    char_w = 5 * main_scale
    char_gap = max(2, main_scale)
    total_main_w = 3 * char_w + 2 * char_gap
    main_x = (size - total_main_w) // 2
    main_y = int(size * 0.28)
    for idx, letter in enumerate(["B", "G", "C"]):
        _draw_bitmap(glyphs_main[letter], main_x + idx * (char_w + char_gap), main_y, main_scale, white)

    div_y = main_y + 7 * main_scale + max(4, size // 24)
    div_h = max(2, size // 56)
    for y in range(div_y, min(size, div_y + div_h)):
        for x in range(int(size * 0.24), int(size * 0.76)):
            grid[y][x] = gold

    yr_scale = max(2, size // 42)
    yr_w = 3 * yr_scale
    yr_gap = max(2, yr_scale)
    total_yr_w = 4 * yr_w + 3 * yr_gap
    yr_x = (size - total_yr_w) // 2
    yr_y = div_y + div_h + max(4, size // 26)
    for idx, digit in enumerate(["1", "9", "8", "9"]):
        _draw_bitmap(glyphs_year[digit], yr_x + idx * (yr_w + yr_gap), yr_y, yr_scale, gold)

    raw_rows = bytearray()
    for y in range(size):
        raw_rows.append(0)
        for r, g, b in grid[y]:
            raw_rows.extend((r, g, b))

    def _chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack("!I", len(payload)) + tag + payload + struct.pack("!I", crc)

    ihdr = struct.pack("!IIBBBBB", size, size, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


ICON_192_BYTES = _build_pwa_png(192)
ICON_512_BYTES = _build_pwa_png(512)

app = FastAPI(
    title="PDEA's Baburaoji Gholap College, Sangvi — Campus Portal API",
    version="9.6.2",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _now_ist_str() -> str:
    return datetime.now(timezone.utc).strftime("%d %b %Y %H:%M UTC")


def _format_slot(start_t: str | None, end_t: str | None, fallback: str | None) -> str:
    if fallback and fallback.strip():
        return fallback.strip()
    return f"{start_t or '10:00'} - {end_t or '11:00'} IST"


async def _validate_and_read_upload(file: UploadFile) -> tuple[bytes, str]:
    filename = file.filename or ""
    ext = os.path.splitext(filename)[1].lower()
    content_type = (file.content_type or "").lower()

    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only PDF, JPG, and PNG files are allowed")
    if content_type and content_type not in ALLOWED_UPLOAD_MIME_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type. Only PDF, JPG, and PNG are supported")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File size exceeds the {settings.MAX_UPLOAD_MB} MB limit",
        )
    return data, ext


def _verify_student_secret(student: AdmissionInquiry, secret: str) -> bool:
    clean_secret = (secret or "").strip()
    if not clean_secret:
        return False
    stored_hash = getattr(student, "password_hash", None) or ""
    if stored_hash:
        return verify_password(clean_secret, stored_hash)
    return (student.phone or "").strip() == clean_secret


def _get_verified_student(
    roll_id: str,
    secret: str,
    db: Session,
) -> AdmissionInquiry:
    clean_roll = (roll_id or "").strip()
    clean_secret = (secret or "").strip()
    if not clean_roll or not clean_secret:
        raise HTTPException(status_code=401, detail="Student Roll ID and password/mobile are required")

    student = (
        db.query(AdmissionInquiry)
        .filter(AdmissionInquiry.roll_number.ilike(clean_roll), AdmissionInquiry.status == "Admitted")
        .first()
    )
    if not student or not _verify_student_secret(student, clean_secret):
        raise HTTPException(status_code=401, detail="Invalid student Roll ID or password")
    return student


def _ensure_missing_columns() -> None:
    table_column_patches = {
        "staff_users": [
            ("is_active", "BOOLEAN DEFAULT TRUE"),
            ("faculty_category", "VARCHAR(100) DEFAULT 'Assistant Professor'"),
            ("must_change_password", "BOOLEAN DEFAULT FALSE"),
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "admission_inquiries": [
            ("ref_code", "VARCHAR(40)"),
            ("roll_number", "VARCHAR(50)"),
            ("password_hash", "VARCHAR(255)"),
            ("must_change_password", "BOOLEAN DEFAULT TRUE"),
            ("dept_code", "VARCHAR(20) DEFAULT 'GEN'"),
            ("class_year", "VARCHAR(80) DEFAULT '1st Std'"),
            ("previous_percentage", "VARCHAR(40) DEFAULT ''"),
            ("message", "TEXT DEFAULT ''"),
            ("admin_remark", "VARCHAR(255) DEFAULT ''"),
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "live_lectures": [
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "lecture_doubts": [
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "campus_notices": [
            ("file_url", "VARCHAR(255) DEFAULT ''"),
            ("posted_by", "VARCHAR(120) DEFAULT 'Admin Office'"),
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "campus_event_photos": [
            ("uploaded_by", "VARCHAR(120) DEFAULT 'Admin'"),
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "academic_calendar_events": [
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "study_materials": [
            ("uploaded_by", "VARCHAR(120) DEFAULT 'Faculty'"),
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "attendance_records": [
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "student_marks": [
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "assignment_items": [
            ("created_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "assignment_submissions": [
            ("submission_link", "VARCHAR(300) DEFAULT ''"),
            ("notes", "TEXT DEFAULT ''"),
            ("status", "VARCHAR(40) DEFAULT 'Submitted'"),
            ("teacher_remark", "VARCHAR(255) DEFAULT ''"),
            ("submitted_at", "VARCHAR(60) DEFAULT ''"),
        ],
        "academic_classes": [
            ("subject", "VARCHAR(140) DEFAULT 'General Science & Mathematics'"),
            ("teacher_screen", "VARCHAR(120) DEFAULT 'Live Classroom, Attendance & Doubts'"),
            ("sort_order", "INTEGER DEFAULT 100"),
            ("department", "VARCHAR(100) DEFAULT 'General'"),
            ("created_by", "VARCHAR(120) DEFAULT 'Admin'"),
        ],
        "faculty_categories": [
            ("description", "VARCHAR(220) DEFAULT 'Teaching & Academic Faculty'"),
            ("created_by", "VARCHAR(120) DEFAULT 'Admin'"),
        ],
        "otp_requests": [
            ("attempts", "INTEGER DEFAULT 0"),
        ],
        "password_reset_otps": [
            ("attempts", "INTEGER DEFAULT 0"),
        ],
    }

    for table_name, cols in table_column_patches.items():
        for col_name, col_ddl in cols:
            try:
                with engine.begin() as conn:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS {col_name} {col_ddl}"))
            except Exception:
                try:
                    with engine.begin() as conn:
                        conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_ddl}"))
                except Exception:
                    pass

    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE admission_inquiries "
                    "SET ref_code = 'BGC-2026-' || printf('%04d', id) "
                    "WHERE ref_code IS NULL OR ref_code = ''"
                )
            )
    except Exception:
        try:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "UPDATE admission_inquiries "
                        "SET ref_code = 'BGC-2026-' || LPAD(id::text, 4, '0') "
                        "WHERE ref_code IS NULL OR ref_code = ''"
                    )
                )
        except Exception:
            pass

    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE study_materials "
                    "SET uploaded_by = COALESCE(NULLIF(uploaded_by, ''), faculty_name, 'Faculty') "
                    "WHERE uploaded_by IS NULL OR uploaded_by = ''"
                )
            )
    except Exception:
        pass

    for stmt in [
        "ALTER TABLE admission_inquiries ALTER COLUMN email DROP NOT NULL",
        "ALTER TABLE study_materials ALTER COLUMN faculty_name DROP NOT NULL",
    ]:
        try:
            with engine.begin() as conn:
                conn.execute(text(stmt))
        except Exception:
            pass


def _seed_default_classes(db: Session, created_by: str = "System") -> None:
    defaults = [
        ("1st Std", "English, Marathi & Basic Math", "Primary Classroom & Attendance", 1),
        ("2nd Std", "English, Marathi & Number Sense", "Primary Classroom & Attendance", 2),
        ("3rd Std", "Environmental Studies & Math", "Primary Classroom & Activity Log", 3),
        ("4th Std", "General Science & Mathematics", "Primary Classroom & Assignments", 4),
        ("5th Std", "Science, Math & Social Studies", "Upper Primary Classroom & Quiz", 5),
        ("6th Std", "General Science, Maths & Geography", "Middle School Lab & Attendance", 6),
        ("7th Std", "Science, Algebra & Geometry", "Middle School Lab & Assignments", 7),
        ("8th Std", "General Science, Maths & Civics", "Middle School Lab & Marks Entry", 8),
        ("9th Std", "Science & Technology, Maths-I & II", "High School Practical & Doubt Room", 9),
        ("10th Std", "SSC Board Science, Maths & Board Prep", "Board Prep Live Room & Marks", 10),
    ]
    existing = {c.name.lower() for c in db.query(AcademicClass).all()}
    added = False
    for label, subj, screen_mode, order in defaults:
        if label.lower() not in existing:
            db.add(
                AcademicClass(
                    name=label,
                    subject=subj,
                    teacher_screen=screen_mode,
                    sort_order=order,
                    department="General",
                    created_by=created_by,
                )
            )
            added = True
    if added:
        db.commit()


def _seed_default_faculty_categories(db: Session, created_by: str = "System") -> None:
    defaults = [
        ("HOD (Head of Department)", "Department head & academic lead"),
        ("Assistant Professor", "Regular / NEP teaching faculty"),
        ("Associate Professor", "Senior teaching & research faculty"),
        ("Professor", "Senior professor & research guide"),
        ("Lab Instructor / Demonstrator", "Practical lab & technical demonstration staff"),
        ("Visiting / Guest Faculty", "Subject specialist & visiting lecturer"),
        ("Placement & Exam Coordinator", "Academic coordination & student cell"),
    ]
    existing = {c.name.lower() for c in db.query(FacultyCategory).all()}
    added = False
    for name, desc in defaults:
        if name.lower() not in existing:
            db.add(FacultyCategory(name=name, description=desc, created_by=created_by))
            added = True
    if added:
        db.commit()


def _is_legacy_hash(stored_hash: str | None) -> bool:
    if not stored_hash or "$" not in stored_hash:
        return True
    if stored_hash.startswith(("pbkdf2_", "sha256$", "bcrypt$", "$2a$", "$2b$")):
        return True
    return False


def _seed_initial_data(db: Session) -> None:
    try:
        Base.metadata.create_all(bind=engine, checkfirst=True)
    except Exception:
        pass

    _ensure_missing_columns()
    seed_default_knowledge(db)
    _seed_default_classes(db)
    _seed_default_faculty_categories(db)

    admin_email = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@bgc.edu.in").strip().lower()
    admin_pass = settings.DEFAULT_ADMIN_PASSWORD or os.getenv("DEFAULT_ADMIN_PASSWORD", "").strip()
    faculty_pass = settings.DEFAULT_FACULTY_PASSWORD or os.getenv("DEFAULT_FACULTY_PASSWORD", "").strip()
    force_admin_reset = os.getenv("FORCE_ADMIN_RESET", "").strip().lower() in {"1", "true", "yes"}

    if admin_pass:
        admin_user = db.query(StaffUser).filter(StaffUser.role == "admin").first()
        if not admin_user:
            db.add(
                StaffUser(
                    full_name="Dr. A. Deshmukh (Office Admin)",
                    email=admin_email,
                    phone="9823010001",
                    password_hash=hash_password(admin_pass),
                    role="admin",
                    faculty_category="HOD (Head of Department)",
                    department="Central Administration",
                    must_change_password=False,
                )
            )
            db.commit()
        elif force_admin_reset or _is_legacy_hash(admin_user.password_hash):
            admin_user.email = admin_email
            admin_user.password_hash = hash_password(admin_pass)
            admin_user.is_active = True
            db.commit()

    if faculty_pass:
        faculty_users = db.query(StaffUser).filter(StaffUser.role == "faculty").all()
        if not faculty_users:
            db.add_all([
                StaffUser(
                    full_name="Prof. S. Kulkarni",
                    email="faculty.cs@bgc.edu.in",
                    phone="9823010002",
                    password_hash=hash_password(faculty_pass),
                    role="faculty",
                    faculty_category="Assistant Professor",
                    department="Computer Science",
                    must_change_password=False,
                ),
                StaffUser(
                    full_name="Prof. M. Deshpande",
                    email="faculty.com@bgc.edu.in",
                    phone="9823010003",
                    password_hash=hash_password(faculty_pass),
                    role="faculty",
                    faculty_category="Associate Professor",
                    department="Commerce",
                    must_change_password=False,
                ),
            ])
            db.commit()
        else:
            migrated_any = False
            for fac in faculty_users:
                if force_admin_reset or _is_legacy_hash(fac.password_hash):
                    fac.password_hash = hash_password(faculty_pass)
                    migrated_any = True
            if migrated_any:
                db.commit()

    student_pass = settings.DEFAULT_STUDENT_PASSWORD or os.getenv("DEFAULT_STUDENT_PASSWORD", "").strip()

    if db.query(AdmissionInquiry).count() == 0:
        db.add_all([
            AdmissionInquiry(
                ref_code="BGC-2026-0001",
                roll_number="BGC-BCS-SY-2026-01",
                full_name="Rohan Shinde",
                phone="9850112233",
                password_hash=hash_password(student_pass or "9850112233"),
                must_change_password=True,
                department="Computer Science",
                dept_code="BCS",
                class_year="SY",
                program="B.Sc. Computer Science (BCS)",
                previous_percentage="86.40% (Open)",
                message="Enrolled SY CS student",
                status="Admitted",
            ),
            AdmissionInquiry(
                ref_code="BGC-2026-0002",
                roll_number=None,
                full_name="Snehal Pawar",
                phone="9850112244",
                password_hash=hash_password(student_pass or "9850112244"),
                must_change_password=True,
                department="Commerce",
                dept_code="BCOM",
                class_year="FY",
                program="B.Com (NEP 2020 Honours)",
                previous_percentage="81.20% (OBC)",
                message="MahaDBT scholarship inquiry",
                status="Docs Verified",
            ),
        ])
        db.commit()

    if db.query(LiveLecture).count() == 0:
        db.add_all([
            LiveLecture(
                subject="AI & Python Programming (NEP Major)",
                department="Computer Science",
                course_class="SY B.Sc. Computer Science",
                teacher_name="Prof. S. Kulkarni",
                teacher_email="faculty.cs@bgc.edu.in",
                time_slot="10:00 - 11:30 IST",
                room_no="Lab 2 / Google Meet",
                meeting_link="https://meet.google.com/new",
            ),
            LiveLecture(
                subject="Corporate Accounting & FinTech",
                department="Commerce",
                course_class="TY B.Com (NEP Honours)",
                teacher_name="Prof. M. Deshpande",
                teacher_email="faculty.com@bgc.edu.in",
                time_slot="11:30 - 12:30 IST",
                room_no="Room 104 / Google Meet",
                meeting_link="https://meet.google.com/new",
            ),
        ])
        db.commit()

    if db.query(CampusNotice).count() == 0:
        db.add_all([
            CampusNotice(
                title="SPPU Winter Semester Exam Form & ABC ID Notice",
                category="SPPU Exam",
                description="Students must link Digilocker ABC ID on SPPU profile before submitting exam forms.",
                badge="NEW",
            ),
            CampusNotice(
                title="FY B.Sc. (Computer Science) & B.Com NEP Merit List",
                category="Admission",
                description="Second merit list for First Year UG admissions at New Sangvi campus is published.",
                badge="ACTIVE",
            ),
        ])
        db.commit()

    if db.query(AcademicCalendarEvent).count() == 0:
        db.add_all([
            AcademicCalendarEvent(
                event_date="24 Dec 2026",
                title="MahaDBT & EBC Scholarship Biometric Verification",
                event_type="Scholarship",
                details="Admin Block Counter 3 • Carry Aadhaar seeding & income/caste documents.",
            ),
            AcademicCalendarEvent(
                event_date="18 Jan 2027",
                title="SPPU Practical & Viva Examination Schedule",
                event_type="Exam",
                details="Science & CS laboratories • Carry certified journals & hall ticket.",
            ),
        ])
        db.commit()

    if db.query(CampusEventPhoto).count() == 0:
        db.add_all([
            CampusEventPhoto(
                title="SPPU Degree Distribution & Merit Felicitation",
                tag="Convocation • Sangvi",
                description="Honouring university rankers across Science, Commerce, Arts, and B.Voc programs.",
                image_url="https://images.unsplash.com/photo-1523050854058-8df90110c9f1?auto=format&fit=crop&w=1200&q=80",
                featured_in_hero=True,
            ),
            CampusEventPhoto(
                title="DBT Star Science & Innovation Exhibition",
                tag="Science Fest • Sangvi",
                description="Students presenting working AI, IoT, and analytical science models.",
                image_url="https://images.unsplash.com/photo-1532094349884-543bc11b234d?auto=format&fit=crop&w=1200&q=80",
                featured_in_hero=False,
            ),
        ])
        db.commit()

    if db.query(StudyMaterial).count() == 0:
        db.add_all([
            StudyMaterial(
                title="Python & RAG Fundamentals — Unit 1 to 3 Notes",
                department="Computer Science",
                course_year="SY B.Sc. CS",
                subject="AI & Python Programming",
                resource_link="https://www.pdeabgcollege.edu.in/",
                notes_summary="Functions, file handling, data structures, and practical lab questions.",
                uploaded_by="Prof. S. Kulkarni",
            ),
            StudyMaterial(
                title="Corporate Accounting Solved Problems",
                department="Commerce",
                course_year="TY B.Com",
                subject="Corporate Accounting & FinTech",
                resource_link="https://www.pdeabgcollege.edu.in/",
                notes_summary="Share capital, amalgamation basics, and financial statement notes.",
                uploaded_by="Prof. M. Deshpande",
            ),
        ])
        db.commit()

    if db.query(AttendanceRecord).count() == 0:
        db.add_all([
            AttendanceRecord(
                student_roll="BGC-BCS-SY-2026-01",
                student_name="Rohan Shinde",
                department="Computer Science",
                course_class="SY B.Sc. Computer Science",
                subject="AI & Python Programming (NEP Major)",
                attendance_date="14 Dec 2026",
                status="Present",
                marked_by="Prof. S. Kulkarni",
            ),
            AttendanceRecord(
                student_roll="BGC-BCS-SY-2026-01",
                student_name="Rohan Shinde",
                department="Computer Science",
                course_class="SY B.Sc. Computer Science",
                subject="AI & Python Programming (NEP Major)",
                attendance_date="15 Dec 2026",
                status="Present",
                marked_by="Prof. S. Kulkarni",
            ),
        ])
        db.commit()

    if db.query(StudentMark).count() == 0:
        db.add_all([
            StudentMark(
                student_roll="BGC-BCS-SY-2026-01",
                student_name="Rohan Shinde",
                department="Computer Science",
                course_class="SY B.Sc. Computer Science",
                subject="AI & Python Programming (NEP Major)",
                exam_type="Internal Assessment",
                marks_obtained=42.0,
                max_marks=50.0,
                graded_by="Prof. S. Kulkarni",
            ),
        ])
        db.commit()

    if db.query(AssignmentItem).count() == 0:
        db.add_all([
            AssignmentItem(
                title="Practical 4: Build a CLI/Web Task & Notes Module",
                department="Computer Science",
                course_class="SY B.Sc. Computer Science",
                subject="AI & Python Programming (NEP Major)",
                due_date="28 Dec 2026",
                description="Submit clean modular code with test cases and output screenshots.",
                created_by="Prof. S. Kulkarni",
            ),
        ])
        db.commit()


@app.on_event("startup")
def on_startup():
    if not (settings.AUTH_SECRET_KEY or os.getenv("AUTH_SECRET_KEY", "").strip()):
        raise RuntimeError("AUTH_SECRET_KEY environment variable must be set before starting the application")
    db = SessionLocal()
    try:
        _seed_initial_data(db)
    finally:
        db.close()


def get_current_staff(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> StaffUser:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Bearer token")
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token)
    if not payload or not payload.get("email"):
        raise HTTPException(status_code=401, detail="Session expired or invalid token")
    user = db.query(StaffUser).filter(StaffUser.email == payload["email"], StaffUser.is_active == True).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=401, detail="Staff account not found or inactive")
    return user


def require_admin(user: StaffUser = Depends(get_current_staff)) -> StaffUser:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user


# ==================== PUBLIC CLASSES, CATEGORIES & AUTH ====================

@app.get("/api/classes")
def list_classes(db: Session = Depends(get_db)):
    rows = db.query(AcademicClass).order_by(AcademicClass.sort_order.asc(), AcademicClass.id.asc()).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "subject": c.subject,
            "teacher_screen": c.teacher_screen,
            "sort_order": c.sort_order,
            "department": c.department,
            "created_by": c.created_by,
        }
        for c in rows
    ]


@app.get("/api/faculty-categories")
def list_faculty_categories(db: Session = Depends(get_db)):
    rows = db.query(FacultyCategory).order_by(FacultyCategory.id.asc()).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "description": r.description,
            "created_by": r.created_by,
        }
        for r in rows
    ]


@app.post("/api/unified-login")
def unified_login(payload: UnifiedLoginRequest, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    secret = payload.secret.strip()

    if "@" in ident:
        staff = db.query(StaffUser).filter(StaffUser.email.ilike(ident), StaffUser.is_active == True).first()  # noqa: E712
        if not staff or not verify_password(secret, staff.password_hash):
            raise HTTPException(status_code=401, detail="Invalid staff/admin email or password")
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
            "must_change_password": bool(getattr(staff, "must_change_password", False)),
            "user": {
                "id": staff.id,
                "full_name": staff.full_name,
                "email": staff.email,
                "role": staff.role,
                "faculty_category": staff.faculty_category or "Assistant Professor",
                "department": staff.department,
                "must_change_password": bool(getattr(staff, "must_change_password", False)),
            },
        }

    student = (
        db.query(AdmissionInquiry)
        .filter(AdmissionInquiry.roll_number.ilike(ident), AdmissionInquiry.status == "Admitted")
        .first()
    )
    if not student or not _verify_student_secret(student, secret):
        raise HTTPException(status_code=401, detail="Invalid Roll ID or password")

    if not getattr(student, "password_hash", None):
        student.password_hash = hash_password(secret)
        db.commit()

    must_change = bool(getattr(student, "must_change_password", True))
    return {
        "account_type": "student",
        "must_change_password": must_change,
        "student": {
            "name": student.full_name,
            "roll_id": student.roll_number,
            "department": student.department,
            "class_year": student.class_year,
            "program": student.program,
            "must_change_password": must_change,
        },
    }


@app.post("/api/student/change-password")
def student_change_password(payload: StudentSelfPasswordChange, db: Session = Depends(get_db)):
    clean_new = payload.new_password.strip()
    if len(clean_new) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters")

    student = _get_verified_student(payload.roll_number, payload.current_secret, db)
    student.password_hash = hash_password(clean_new)
    student.must_change_password = False
    db.commit()
    return {"updated": True, "must_change_password": False, "message": "Password updated successfully"}


@app.post("/api/auth/forgot-password/request-otp")
def forgot_password_request_otp(payload: ForgotPasswordOtpRequest, db: Session = Depends(get_db)):
    return request_password_reset_otp(db, payload.email, payload.phone)


@app.post("/api/auth/forgot-password/verify-reset")
def forgot_password_verify_reset(payload: ForgotPasswordVerifyResetRequest, db: Session = Depends(get_db)):
    return verify_otp_and_reset_password(db, payload.email, payload.phone, payload.otp, payload.new_password)


@app.get("/api/lectures")
def list_lectures(department: str | None = None, db: Session = Depends(get_db)):
    q = db.query(LiveLecture).filter(LiveLecture.is_active == True)  # noqa: E712
    if department and department.strip():
        q = q.filter(LiveLecture.department.ilike(department.strip()))
    lectures = q.order_by(LiveLecture.id.desc()).all()
    result = []
    for l in lectures:
        doubt_count = db.query(LectureDoubt).filter(LectureDoubt.lecture_id == l.id).count()
        result.append({
            "id": l.id,
            "subject": l.subject,
            "department": l.department,
            "course_class": l.course_class,
            "teacher_name": l.teacher_name,
            "time_slot": l.time_slot,
            "room_no": l.room_no,
            "meeting_link": l.meeting_link,
            "doubt_count": doubt_count,
        })
    return result


@app.get("/api/lectures/{lecture_id}/doubts")
def get_lecture_doubts(
    lecture_id: int,
    student_roll: str = Query(..., min_length=2),
    student_secret: str = Query(..., min_length=4),
    db: Session = Depends(get_db),
):
    student = _get_verified_student(student_roll, student_secret, db)
    lecture = db.query(LiveLecture).filter(LiveLecture.id == lecture_id).first()
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")

    doubts = (
        db.query(LectureDoubt)
        .filter(
            LectureDoubt.lecture_id == lecture_id,
            LectureDoubt.student_roll.ilike(student.roll_number),
        )
        .order_by(LectureDoubt.id.desc())
        .all()
    )
    return {
        "lecture": {"id": lecture.id, "subject": lecture.subject, "course_class": lecture.course_class},
        "doubts": [
            {
                "id": d.id,
                "topic_name": d.topic_name,
                "student_name": d.student_name,
                "student_roll": d.student_roll,
                "question": d.question,
                "teacher_reply": d.teacher_reply,
                "replied_by": d.replied_by,
                "status": d.status,
            }
            for d in doubts
        ],
    }


@app.post("/api/lectures/{lecture_id}/doubts")
def create_lecture_doubt(
    lecture_id: int,
    payload: DoubtCreate,
    student_secret: str = Query(..., min_length=4),
    db: Session = Depends(get_db),
):
    student = _get_verified_student(payload.student_roll, student_secret, db)
    lecture = db.query(LiveLecture).filter(LiveLecture.id == lecture_id).first()
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")
    doubt = LectureDoubt(
        lecture_id=lecture_id,
        student_roll=student.roll_number,
        student_name=student.full_name,
        student_class=(payload.student_class or student.class_year or "").strip(),
        topic_name=payload.topic_name.strip(),
        question=payload.question.strip(),
        created_at=_now_ist_str(),
    )
    db.add(doubt)
    db.commit()
    db.refresh(doubt)
    return {"id": doubt.id, "status": "Open"}


@app.get("/api/events")
def list_events(db: Session = Depends(get_db)):
    rows = db.query(CampusEventPhoto).order_by(CampusEventPhoto.id.desc()).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "tag": r.tag,
            "description": r.description,
            "image_url": r.image_url,
            "featured_in_hero": r.featured_in_hero,
        }
        for r in rows
    ]


@app.get("/api/calendar")
def list_calendar(db: Session = Depends(get_db)):
    rows = db.query(AcademicCalendarEvent).order_by(AcademicCalendarEvent.id.desc()).all()
    return [
        {
            "id": r.id,
            "event_date": r.event_date,
            "title": r.title,
            "event_type": r.event_type,
            "details": r.details,
        }
        for r in rows
    ]


@app.get("/api/notices")
def list_notices(category: str | None = None, db: Session = Depends(get_db)):
    q = db.query(CampusNotice)
    if category and category.strip() and category.strip().upper() != "ALL":
        q = q.filter(CampusNotice.category.ilike(category.strip()))
    rows = q.order_by(CampusNotice.id.desc()).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "category": r.category,
            "description": r.description,
            "file_url": r.file_url,
            "badge": r.badge,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@app.get("/api/materials")
def list_materials(department: str | None = None, db: Session = Depends(get_db)):
    q = db.query(StudyMaterial)
    if department and department.strip():
        q = q.filter(StudyMaterial.department.ilike(department.strip()))
    rows = q.order_by(StudyMaterial.id.desc()).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "department": r.department,
            "course_year": r.course_year,
            "subject": r.subject,
            "resource_link": r.resource_link,
            "notes_summary": r.notes_summary,
            "uploaded_by": r.uploaded_by,
        }
        for r in rows
    ]


@app.post("/api/inquiries")
def create_inquiry(payload: InquiryCreate, db: Session = Depends(get_db)):
    try:
        seq = db.query(AdmissionInquiry).count() + 1
        ref_code = f"BGC-2026-{seq:04d}"
        default_stu_pass = settings.DEFAULT_STUDENT_PASSWORD or os.getenv("DEFAULT_STUDENT_PASSWORD", "").strip()
        row = AdmissionInquiry(
            ref_code=ref_code,
            full_name=payload.full_name.strip(),
            phone=payload.phone.strip(),
            password_hash=hash_password(default_stu_pass or payload.phone.strip()),
            must_change_password=True,
            department=payload.department.strip(),
            dept_code=(payload.dept_code or "GEN").strip().upper(),
            class_year=(payload.class_year or "1st Std").strip(),
            program=payload.program.strip(),
            previous_percentage=(payload.previous_percentage or "").strip(),
            message=(payload.message or "").strip(),
            status="Pending Review",
            created_at=_now_ist_str(),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return {"id": row.id, "application_ref": row.ref_code, "status": row.status}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Could not save admission inquiry: {str(exc)}")


@app.get("/api/admissions/track")
def track_admission(
    ref_id: str = Query(..., min_length=3),
    phone: str = Query(..., min_length=7),
    db: Session = Depends(get_db),
):
    clean_ref = ref_id.strip()
    clean_phone = phone.strip()
    row = (
        db.query(AdmissionInquiry)
        .filter(AdmissionInquiry.ref_code.ilike(clean_ref), AdmissionInquiry.phone == clean_phone)
        .order_by(AdmissionInquiry.id.desc())
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="No matching admission record found for this Reference ID and Mobile")
    return {
        "ref_id": row.ref_code,
        "full_name": row.full_name,
        "program": row.program,
        "class_year": row.class_year,
        "status": row.status,
        "roll_number": row.roll_number,
        "admin_remark": row.admin_remark,
    }


@app.post("/api/chat")
async def chat_endpoint(payload: ChatRequest, db: Session = Depends(get_db)):
    return await generate_campus_reply(payload.message, db, payload.history)


# ==================== STUDENT ACADEMIC ENDPOINTS ====================

@app.get("/api/student/academics")
def get_student_academics(
    roll_id: str = Query(..., min_length=3),
    secret: str = Query(..., min_length=4),
    db: Session = Depends(get_db),
):
    student = _get_verified_student(roll_id, secret, db)
    roll = student.roll_number

    att_rows = db.query(AttendanceRecord).filter(AttendanceRecord.student_roll.ilike(roll)).all()
    present_cnt = sum(1 for a in att_rows if a.status.lower() == "present")
    total_cnt = len(att_rows)
    att_pct = round((present_cnt / total_cnt) * 100, 1) if total_cnt > 0 else 0.0

    marks_rows = db.query(StudentMark).filter(StudentMark.student_roll.ilike(roll)).all()
    stu_class = (student.class_year or "").strip().lower()
    all_dept_assigns = (
        db.query(AssignmentItem)
        .filter(AssignmentItem.department.ilike(student.department))
        .order_by(AssignmentItem.id.desc())
        .all()
    )
    assign_rows = [
        w for w in all_dept_assigns
        if not stu_class or stu_class in (w.course_class or "").strip().lower() or (w.course_class or "").strip().lower() in stu_class
    ]

    submissions = (
        db.query(AssignmentSubmission)
        .filter(AssignmentSubmission.student_roll.ilike(roll))
        .order_by(AssignmentSubmission.id.desc())
        .all()
    )
    sub_by_assign = {s.assignment_id: s for s in submissions}

    return {
        "student": {
            "name": student.full_name,
            "roll_id": student.roll_number,
            "department": student.department,
            "class_year": student.class_year,
            "program": student.program,
            "status": student.status,
            "must_change_password": bool(getattr(student, "must_change_password", True)),
        },
        "attendance": {
            "present": present_cnt,
            "total": total_cnt,
            "percentage": att_pct,
            "records": [
                {
                    "date": a.attendance_date,
                    "subject": a.subject,
                    "course_class": a.course_class,
                    "status": a.status,
                }
                for a in att_rows
            ],
        },
        "marks": [
            {
                "id": m.id,
                "subject": m.subject,
                "exam_type": m.exam_type,
                "marks_obtained": m.marks_obtained,
                "max_marks": m.max_marks,
                "graded_by": m.graded_by,
            }
            for m in marks_rows
        ],
        "assignments": [
            {
                "id": w.id,
                "title": w.title,
                "subject": w.subject,
                "course_class": w.course_class,
                "due_date": w.due_date,
                "description": w.description,
                "created_by": w.created_by,
                "submission": (
                    {
                        "id": sub_by_assign[w.id].id,
                        "submission_link": sub_by_assign[w.id].submission_link,
                        "notes": sub_by_assign[w.id].notes,
                        "status": sub_by_assign[w.id].status,
                        "teacher_remark": sub_by_assign[w.id].teacher_remark,
                        "submitted_at": sub_by_assign[w.id].submitted_at,
                    }
                    if w.id in sub_by_assign
                    else None
                ),
            }
            for w in assign_rows
        ],
    }


@app.post("/api/student/assignments/{assignment_id}/submit")
def student_submit_assignment(
    assignment_id: int,
    payload: AssignmentSubmissionCreate,
    secret: str = Query(..., min_length=4),
    db: Session = Depends(get_db),
):
    student = _get_verified_student(payload.student_roll, secret, db)
    assignment = db.query(AssignmentItem).filter(AssignmentItem.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    clean_link = (payload.submission_link or "").strip()
    clean_notes = (payload.notes or "").strip()
    if not clean_link and not clean_notes:
        raise HTTPException(status_code=400, detail="Provide a submission link or notes before submitting")

    existing = (
        db.query(AssignmentSubmission)
        .filter(
            AssignmentSubmission.assignment_id == assignment_id,
            AssignmentSubmission.student_roll.ilike(student.roll_number),
        )
        .first()
    )
    if existing:
        existing.submission_link = clean_link
        existing.notes = clean_notes
        existing.status = "Submitted"
        existing.submitted_at = _now_ist_str()
        db.commit()
        db.refresh(existing)
        return {"id": existing.id, "status": existing.status, "updated": True}

    sub = AssignmentSubmission(
        assignment_id=assignment_id,
        student_roll=student.roll_number,
        student_name=student.full_name,
        department=student.department,
        course_class=student.class_year,
        submission_link=clean_link,
        notes=clean_notes,
        status="Submitted",
        submitted_at=_now_ist_str(),
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return {"id": sub.id, "status": sub.status, "updated": False}


# ==================== STAFF & ADMIN ENDPOINTS ====================

@app.get("/api/staff/students")
def staff_list_students(user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    q = db.query(AdmissionInquiry).filter(AdmissionInquiry.status == "Admitted")
    if user.role != "admin":
        q = q.filter(AdmissionInquiry.department.ilike(user.department))
    students = q.order_by(AdmissionInquiry.id.desc()).all()
    return {
        "total_students": len(students),
        "students": [
            {
                "id": s.id,
                "full_name": s.full_name,
                "roll_number": s.roll_number,
                "phone": s.phone,
                "department": s.department,
                "class_year": s.class_year,
                "program": s.program,
            }
            for s in students
        ],
    }


@app.get("/api/staff/assignments/submissions")
def staff_list_assignment_submissions(user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    assigns = db.query(AssignmentItem).all()
    assign_map = {a.id: a for a in assigns}
    subs = db.query(AssignmentSubmission).order_by(AssignmentSubmission.id.desc()).all()
    items = []
    for s in subs:
        if user.role != "admin" and (s.department or "").lower() != (user.department or "").lower():
            continue
        a = assign_map.get(s.assignment_id)
        items.append({
            "id": s.id,
            "assignment_id": s.assignment_id,
            "assignment_title": a.title if a else "Assignment",
            "subject": a.subject if a else "",
            "student_roll": s.student_roll,
            "student_name": s.student_name,
            "course_class": s.course_class,
            "submission_link": s.submission_link,
            "notes": s.notes,
            "status": s.status,
            "teacher_remark": s.teacher_remark,
            "submitted_at": s.submitted_at,
        })
    return items


@app.post("/api/staff/assignments/submissions/{submission_id}/grade")
def staff_grade_submission(
    submission_id: int,
    payload: AssignmentSubmissionGrade,
    user: StaffUser = Depends(get_current_staff),
    db: Session = Depends(get_db),
):
    sub = db.query(AssignmentSubmission).filter(AssignmentSubmission.id == submission_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found")
    if user.role != "admin" and (sub.department or "").lower() != (user.department or "").lower():
        raise HTTPException(status_code=403, detail="Cannot grade submission from another department")
    sub.status = payload.status.strip() or "Checked"
    sub.teacher_remark = payload.teacher_remark.strip()
    db.commit()
    return {"id": sub.id, "status": sub.status, "teacher_remark": sub.teacher_remark}


@app.post("/api/staff/lectures")
def staff_create_lecture(payload: LectureCreate, user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    dept = payload.department.strip() if (payload.department and user.role == "admin") else user.department
    slot = _format_slot(payload.start_time, payload.end_time, payload.time_slot)
    lec = LiveLecture(
        subject=payload.subject.strip(),
        department=dept,
        course_class=payload.course_class.strip(),
        teacher_name=user.full_name,
        teacher_email=user.email,
        time_slot=slot,
        room_no=(payload.room_no or "Google Meet Live").strip(),
        meeting_link=payload.meeting_link.strip(),
    )
    db.add(lec)
    db.commit()
    db.refresh(lec)
    return {"id": lec.id, "status": "published"}


@app.delete("/api/staff/lectures/{lecture_id}")
def staff_delete_lecture(lecture_id: int, user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    lec = db.query(LiveLecture).filter(LiveLecture.id == lecture_id).first()
    if not lec:
        raise HTTPException(status_code=404, detail="Lecture not found")
    if user.role != "admin" and lec.department.lower() != user.department.lower():
        raise HTTPException(status_code=403, detail="Cannot delete lecture from another department")
    db.delete(lec)
    db.commit()
    return {"deleted": True}


@app.post("/api/staff/materials")
def staff_create_material(payload: MaterialCreate, user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    dept = payload.department.strip() if (payload.department and user.role == "admin") else user.department
    mat = StudyMaterial(
        title=payload.title.strip(),
        department=dept,
        course_year=payload.course_year.strip(),
        subject=payload.subject.strip(),
        resource_link=payload.resource_link.strip(),
        notes_summary=(payload.notes_summary or "").strip(),
        uploaded_by=user.full_name,
    )
    db.add(mat)
    db.commit()
    db.refresh(mat)
    return {"id": mat.id, "status": "published"}


@app.post("/api/staff/materials/upload")
async def staff_upload_material_file(
    title: str = Form(...),
    course_year: str = Form(...),
    subject: str = Form(...),
    notes_summary: str = Form(""),
    file: UploadFile = File(...),
    user: StaffUser = Depends(get_current_staff),
    db: Session = Depends(get_db),
):
    content, ext = await _validate_and_read_upload(file)
    safe_name = f"notes_{uuid.uuid4().hex[:10]}{ext}"
    out_path = os.path.join("frontend/uploads", safe_name)
    with open(out_path, "wb") as f:
        f.write(content)

    mat = StudyMaterial(
        title=title.strip(),
        department=user.department,
        course_year=course_year.strip(),
        subject=subject.strip(),
        resource_link=f"/uploads/{safe_name}",
        notes_summary=notes_summary.strip() or f"Uploaded file: {file.filename}",
        uploaded_by=user.full_name,
    )
    db.add(mat)
    db.commit()
    db.refresh(mat)
    return {"id": mat.id, "resource_link": mat.resource_link}


@app.get("/api/staff/doubts")
def staff_list_doubts(user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    lectures = db.query(LiveLecture).all()
    lec_map = {l.id: l for l in lectures}
    doubts = db.query(LectureDoubt).order_by(LectureDoubt.id.desc()).all()
    items = []
    for d in doubts:
        lec = lec_map.get(d.lecture_id)
        dept = lec.department if lec else ""
        if user.role != "admin" and dept.lower() != user.department.lower():
            continue
        items.append({
            "id": d.id,
            "subject": lec.subject if lec else "General",
            "topic_name": d.topic_name,
            "student_name": d.student_name,
            "student_roll": d.student_roll,
            "question": d.question,
            "teacher_reply": d.teacher_reply,
            "status": d.status,
        })
    return items


@app.post("/api/staff/doubts/{doubt_id}/reply")
def staff_reply_doubt(doubt_id: int, payload: DoubtReply, user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    doubt = db.query(LectureDoubt).filter(LectureDoubt.id == doubt_id).first()
    if not doubt:
        raise HTTPException(status_code=404, detail="Doubt not found")
    doubt.teacher_reply = payload.teacher_reply.strip()
    doubt.replied_by = user.full_name
    doubt.status = "Resolved"
    db.commit()
    return {"id": doubt.id, "status": "Resolved"}


@app.post("/api/staff/attendance")
def staff_mark_attendance(payload: AttendanceCreate, user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    rec = AttendanceRecord(
        student_roll=payload.student_roll.strip(),
        student_name=payload.student_name.strip(),
        department=user.department,
        course_class=payload.course_class.strip(),
        subject=payload.subject.strip(),
        attendance_date=payload.attendance_date.strip(),
        status=payload.status.strip(),
        marked_by=user.full_name,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "status": rec.status}


@app.post("/api/staff/marks")
def staff_add_marks(payload: MarkCreate, user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    mark = StudentMark(
        student_roll=payload.student_roll.strip(),
        student_name=payload.student_name.strip(),
        department=user.department,
        course_class=payload.course_class.strip(),
        subject=payload.subject.strip(),
        exam_type=payload.exam_type.strip(),
        marks_obtained=payload.marks_obtained,
        max_marks=payload.max_marks,
        graded_by=user.full_name,
    )
    db.add(mark)
    db.commit()
    db.refresh(mark)
    return {"id": mark.id}


@app.post("/api/staff/assignments")
def staff_create_assignment(payload: AssignmentCreate, user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    item = AssignmentItem(
        title=payload.title.strip(),
        department=user.department,
        course_class=payload.course_class.strip(),
        subject=payload.subject.strip(),
        due_date=payload.due_date.strip(),
        description=(payload.description or "").strip(),
        created_by=user.full_name,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id}


@app.post("/api/staff/notices")
def staff_create_notice(payload: NoticeCreate, user: StaffUser = Depends(get_current_staff), db: Session = Depends(get_db)):
    row = CampusNotice(
        title=payload.title.strip(),
        category=payload.category.strip(),
        description=payload.description.strip(),
        file_url=(payload.file_url or "").strip(),
        badge=payload.badge.strip() or "NEW",
        posted_by=user.full_name,
        created_at=_now_ist_str(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "status": "published"}


@app.post("/api/staff/notices/upload")
async def staff_upload_notice_file(
    title: str = Form(...),
    category: str = Form("SPPU Exam"),
    description: str = Form(...),
    badge: str = Form("NEW"),
    file: UploadFile = File(...),
    user: StaffUser = Depends(get_current_staff),
    db: Session = Depends(get_db),
):
    content, ext = await _validate_and_read_upload(file)
    safe_name = f"notice_{uuid.uuid4().hex[:10]}{ext}"
    out_path = os.path.join("frontend/uploads", safe_name)
    with open(out_path, "wb") as f:
        f.write(content)

    row = CampusNotice(
        title=title.strip(),
        category=category.strip(),
        description=description.strip(),
        file_url=f"/uploads/{safe_name}",
        badge=(badge or "NEW").strip(),
        posted_by=user.full_name,
        created_at=_now_ist_str(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "file_url": row.file_url, "status": "published"}


# ==================== ADMIN ENDPOINTS ====================

@app.post("/api/admin/classes")
def admin_create_class(payload: ClassCreate, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    clean_name = payload.name.strip()
    existing = db.query(AcademicClass).filter(AcademicClass.name.ilike(clean_name)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Class / Standard already exists")
    row = AcademicClass(
        name=clean_name,
        subject=(payload.subject or "General Science & Mathematics").strip(),
        teacher_screen=(payload.teacher_screen or "Live Classroom, Attendance & Doubts").strip(),
        sort_order=payload.sort_order if payload.sort_order is not None else 100,
        department=(payload.department or "General").strip(),
        created_by=user.full_name,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "name": row.name,
        "subject": row.subject,
        "teacher_screen": row.teacher_screen,
    }


@app.post("/api/admin/classes/seed-1-to-10")
def admin_seed_1_to_10(user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    _seed_default_classes(db, created_by=user.full_name)
    classes = db.query(AcademicClass).order_by(AcademicClass.sort_order.asc(), AcademicClass.id.asc()).all()
    return {"total": len(classes), "classes": [c.name for c in classes]}


@app.delete("/api/admin/classes/{class_id}")
def admin_delete_class(class_id: int, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    row = db.query(AcademicClass).filter(AcademicClass.id == class_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Class not found")
    db.delete(row)
    db.commit()
    return {"deleted": True}


@app.post("/api/admin/faculty-categories")
def admin_create_faculty_category(payload: FacultyCategoryCreate, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    clean = payload.name.strip()
    if db.query(FacultyCategory).filter(FacultyCategory.name.ilike(clean)).first():
        raise HTTPException(status_code=400, detail="Faculty category already exists")
    row = FacultyCategory(
        name=clean,
        description=(payload.description or "Teaching & Academic Faculty").strip(),
        created_by=user.full_name,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "name": row.name, "description": row.description}


@app.delete("/api/admin/faculty-categories/{cat_id}")
def admin_delete_faculty_category(cat_id: int, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    row = db.query(FacultyCategory).filter(FacultyCategory.id == cat_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Faculty category not found")
    db.delete(row)
    db.commit()
    return {"deleted": True}


@app.get("/api/admin/overview")
def admin_overview(user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    total_admitted = db.query(AdmissionInquiry).filter(AdmissionInquiry.status == "Admitted").count()
    pending_inquiries = db.query(AdmissionInquiry).filter(AdmissionInquiry.status != "Admitted", AdmissionInquiry.status != "Rejected").count()
    total_staff = db.query(StaffUser).filter(StaffUser.is_active == True).count()  # noqa: E712
    open_doubts = db.query(LectureDoubt).filter(LectureDoubt.status != "Resolved").count()
    return {
        "total_admitted_students": total_admitted,
        "pending_admissions": pending_inquiries,
        "active_staff": total_staff,
        "open_doubts": open_doubts,
    }


@app.get("/api/admin/staff")
def admin_list_staff(user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(StaffUser).order_by(StaffUser.id.asc()).all()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "phone": u.phone,
            "role": u.role,
            "faculty_category": u.faculty_category or "Assistant Professor",
            "department": u.department,
            "is_active": u.is_active,
            "must_change_password": bool(getattr(u, "must_change_password", False)),
        }
        for u in rows
    ]


@app.post("/api/admin/staff")
def admin_create_staff(payload: StaffCreate, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    existing = db.query(StaffUser).filter(StaffUser.email.ilike(payload.email.strip())).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    staff = StaffUser(
        full_name=payload.full_name.strip(),
        email=payload.email.strip().lower(),
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role.strip().lower(),
        faculty_category=(payload.faculty_category or "Assistant Professor").strip(),
        department=payload.department.strip(),
        must_change_password=True,
    )
    db.add(staff)
    db.commit()
    db.refresh(staff)
    return {"id": staff.id, "email": staff.email, "faculty_category": staff.faculty_category}


@app.patch("/api/admin/staff/{staff_id}")
def admin_update_staff(staff_id: int, payload: StaffUpdate, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    staff = db.query(StaffUser).filter(StaffUser.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff user not found")

    if payload.full_name and payload.full_name.strip():
        staff.full_name = payload.full_name.strip()
    if payload.phone and payload.phone.strip():
        staff.phone = payload.phone.strip()
    if payload.role and payload.role.strip().lower() in {"admin", "faculty"}:
        staff.role = payload.role.strip().lower()
    if payload.faculty_category and payload.faculty_category.strip():
        staff.faculty_category = payload.faculty_category.strip()
    if payload.department and payload.department.strip():
        staff.department = payload.department.strip()

    db.commit()
    db.refresh(staff)
    return {
        "id": staff.id,
        "full_name": staff.full_name,
        "role": staff.role,
        "faculty_category": staff.faculty_category,
        "department": staff.department,
    }


@app.patch("/api/admin/staff/{staff_id}/password")
def admin_set_staff_password(staff_id: int, payload: StaffPasswordUpdate, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    staff = db.query(StaffUser).filter(StaffUser.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff user not found")
    staff.password_hash = hash_password(payload.new_password.strip())
    staff.must_change_password = True
    db.commit()
    return {"updated": True}


@app.patch("/api/admin/students/password")
def admin_set_student_password(payload: StudentPasswordUpdate, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    clean_roll = payload.roll_number.strip()
    clean_secret = payload.new_password.strip()
    if len(clean_secret) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    student = (
        db.query(AdmissionInquiry)
        .filter(AdmissionInquiry.roll_number.ilike(clean_roll))
        .order_by(AdmissionInquiry.id.desc())
        .first()
    )
    if not student:
        raise HTTPException(status_code=404, detail="Student with this Roll Number not found")

    student.password_hash = hash_password(clean_secret)
    student.must_change_password = True
    db.commit()
    return {"updated": True, "roll_number": student.roll_number}


@app.delete("/api/admin/staff/{staff_id}")
def admin_delete_staff(staff_id: int, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    if staff_id == user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own active admin account")
    staff = db.query(StaffUser).filter(StaffUser.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff user not found")
    db.delete(staff)
    db.commit()
    return {"deleted": True}


@app.get("/api/admin/inquiries")
def admin_list_inquiries(user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(AdmissionInquiry).order_by(AdmissionInquiry.id.desc()).all()
    rows.sort(key=lambda r: (1 if (r.status or "").strip().lower() == "admitted" else 0, -(r.id or 0)))
    return [
        {
            "id": r.id,
            "ref": r.ref_code or f"BGC-2026-{r.id:04d}",
            "full_name": r.full_name,
            "phone": r.phone,
            "department": r.department,
            "class_year": r.class_year,
            "program": r.program,
            "previous_percentage": getattr(r, "previous_percentage", "") or "",
            "message": getattr(r, "message", "") or "",
            "status": r.status,
            "roll_number": r.roll_number,
            "admin_remark": getattr(r, "admin_remark", "") or "",
            "must_change_password": bool(getattr(r, "must_change_password", True)),
        }
        for r in rows
    ]


@app.get("/api/admin/inquiries/export.csv")
def admin_export_inquiries_csv(user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(AdmissionInquiry).order_by(AdmissionInquiry.id.asc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Ref Code", "Full Name", "Phone", "Department", "Class Year", "Program", "Percentage", "Message", "Status", "Roll Number", "Remark"])
    for r in rows:
        writer.writerow([
            r.ref_code,
            r.full_name,
            r.phone,
            r.department,
            r.class_year,
            r.program,
            getattr(r, "previous_percentage", "") or "",
            getattr(r, "message", "") or "",
            r.status,
            r.roll_number or "",
            getattr(r, "admin_remark", "") or "",
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=bgc_admissions_students.csv"},
    )


@app.patch("/api/admin/inquiries/{inquiry_id}")
def admin_update_inquiry(inquiry_id: int, payload: InquiryStatusUpdate, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    row = db.query(AdmissionInquiry).filter(AdmissionInquiry.id == inquiry_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Inquiry not found")

    if getattr(payload, "full_name", None) and payload.full_name.strip():
        row.full_name = payload.full_name.strip()
    if getattr(payload, "phone", None) and payload.phone.strip():
        row.phone = payload.phone.strip()
    if payload.class_year and payload.class_year.strip():
        row.class_year = payload.class_year.strip()
    if payload.admin_remark is not None:
        row.admin_remark = payload.admin_remark.strip()

    row.status = payload.status.strip()
    if row.status == "Admitted":
        if not row.roll_number:
            code_part = "".join(ch for ch in (row.class_year or "").upper() if ch.isalnum())[:6] or "CLS"
            row.roll_number = f"BGC-{row.dept_code}-{code_part}-2026-{row.id:02d}"
        if not getattr(row, "password_hash", None):
            default_stu_pass = settings.DEFAULT_STUDENT_PASSWORD or os.getenv("DEFAULT_STUDENT_PASSWORD", "").strip()
            row.password_hash = hash_password(default_stu_pass or row.phone.strip())
            row.must_change_password = True

    db.commit()
    db.refresh(row)
    return {"id": row.id, "status": row.status, "roll_number": row.roll_number}


@app.delete("/api/admin/notices/{notice_id}")
def admin_delete_notice(notice_id: int, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    row = db.query(CampusNotice).filter(CampusNotice.id == notice_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Notice not found")
    db.delete(row)
    db.commit()
    return {"deleted": True}


@app.post("/api/admin/calendar")
def admin_create_calendar(payload: CalendarCreate, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    row = AcademicCalendarEvent(
        event_date=payload.event_date.strip(),
        title=payload.title.strip(),
        event_type=payload.event_type.strip(),
        details=(payload.details or "").strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id}


@app.delete("/api/admin/calendar/{cal_id}")
def admin_delete_calendar(cal_id: int, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    row = db.query(AcademicCalendarEvent).filter(AcademicCalendarEvent.id == cal_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Calendar event not found")
    db.delete(row)
    db.commit()
    return {"deleted": True}


@app.post("/api/admin/events/upload")
async def admin_upload_event(
    title: str = Form(...),
    tag: str = Form("Campus Event"),
    description: str = Form(""),
    featured_in_hero: bool = Form(False),
    file: UploadFile = File(...),
    user: StaffUser = Depends(require_admin),
    db: Session = Depends(get_db),
):
    content, ext = await _validate_and_read_upload(file)
    safe_name = f"event_{uuid.uuid4().hex[:10]}{ext}"
    out_path = os.path.join("frontend/uploads", safe_name)
    with open(out_path, "wb") as f:
        f.write(content)

    ev = CampusEventPhoto(
        title=title.strip(),
        tag=tag.strip(),
        description=description.strip(),
        image_url=f"/uploads/{safe_name}",
        featured_in_hero=featured_in_hero,
        uploaded_by=user.full_name,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return {"id": ev.id, "image_url": ev.image_url}


@app.delete("/api/admin/events/{event_id}")
def admin_delete_event(event_id: int, user: StaffUser = Depends(require_admin), db: Session = Depends(get_db)):
    ev = db.query(CampusEventPhoto).filter(CampusEventPhoto.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event photo not found")
    db.delete(ev)
    db.commit()
    return {"deleted": True}


# ==================== STATIC FRONTEND & PWA ====================

@app.get("/icon-192.png")
def serve_icon_192():
    return Response(content=ICON_192_BYTES, media_type="image/png")


@app.get("/icon-512.png")
def serve_icon_512():
    return Response(content=ICON_512_BYTES, media_type="image/png")


@app.get("/manifest.webmanifest")
def serve_manifest():
    return FileResponse("frontend/manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def serve_sw():
    return FileResponse("frontend/sw.js", media_type="application/javascript")


app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
