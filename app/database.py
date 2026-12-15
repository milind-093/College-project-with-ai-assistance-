import os
from datetime import datetime, timezone, timedelta
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings
from app.security import hash_password

IST = timezone(timedelta(hours=5, minutes=30))

db_url = settings.DATABASE_URL
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

if db_url.startswith("sqlite:///./"):
    os.makedirs("data", exist_ok=True)

connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
engine = create_engine(db_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class StaffUser(Base):
    __tablename__ = "staff_users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=False, default="9823010000")
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False)
    department = Column(String(100), nullable=False, default="Administration")
    created_at = Column(DateTime, default=datetime.utcnow)


class PasswordResetOTP(Base):
    __tablename__ = "password_reset_otps"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(150), index=True, nullable=False)
    phone = Column(String(20), nullable=False)
    otp_hash = Column(String(128), nullable=False)
    expires_at = Column(Integer, nullable=False)
    attempts = Column(Integer, default=0)
    used = Column(Boolean, default=False)


class Notice(Base):
    __tablename__ = "notices"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    category = Column(String(64), nullable=False, default="General")
    description = Column(Text, nullable=False)
    badge = Column(String(32), nullable=True, default="NEW")
    posted_by = Column(String(120), nullable=False, default="Administrative Office")
    created_at = Column(DateTime, default=datetime.utcnow)


class StudyMaterial(Base):
    __tablename__ = "study_materials"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    department = Column(String(100), nullable=False)
    course_year = Column(String(64), nullable=False)
    subject = Column(String(120), nullable=False)
    resource_link = Column(String(500), nullable=False)
    notes_summary = Column(Text, nullable=True)
    faculty_name = Column(String(120), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class LectureSchedule(Base):
    __tablename__ = "lecture_schedules"

    id = Column(Integer, primary_key=True, index=True)
    teacher_email = Column(String(150), nullable=False, default="faculty.cs@bgc.edu.in")
    teacher_name = Column(String(120), nullable=False)
    department = Column(String(100), nullable=False)
    subject = Column(String(150), nullable=False)
    course_class = Column(String(80), nullable=False)
    day_of_week = Column(String(32), nullable=False)
    start_time = Column(String(16), nullable=False)
    end_time = Column(String(16), nullable=False)
    room_no = Column(String(64), nullable=False, default="ICT Lab 2")
    meeting_link = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class LectureDoubt(Base):
    __tablename__ = "lecture_doubts"

    id = Column(Integer, primary_key=True, index=True)
    lecture_id = Column(Integer, index=True, nullable=False)
    student_roll = Column(String(64), nullable=False, default="BGC-BCS-SY-2026-01")
    student_name = Column(String(120), nullable=False)
    student_class = Column(String(80), nullable=False)
    topic_name = Column(String(160), nullable=False)
    question = Column(Text, nullable=False)
    teacher_reply = Column(Text, nullable=True)
    replied_by = Column(String(120), nullable=True)
    status = Column(String(32), default="Open")
    created_at = Column(String(40), default=lambda: datetime.now(IST).strftime("%d %b %Y, %I:%M %p IST"))


class AcademicCalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(Integer, primary_key=True, index=True)
    event_date = Column(String(40), nullable=False)
    title = Column(String(200), nullable=False)
    event_type = Column(String(64), nullable=False)
    details = Column(Text, nullable=False)


class CampusEventPhoto(Base):
    __tablename__ = "campus_event_photos"

    id = Column(Integer, primary_key=True, index=True)
    tag = Column(String(80), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    image_url = Column(String(500), nullable=False)
    featured_in_hero = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class AdmissionInquiry(Base):
    __tablename__ = "admission_inquiries"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), nullable=False)
    phone = Column(String(20), nullable=False)
    department = Column(String(80), nullable=False, default="Computer Science")
    dept_code = Column(String(20), nullable=False, default="BCS")
    class_year = Column(String(16), nullable=False, default="FY")
    program = Column(String(120), nullable=False)
    previous_percentage = Column(String(20), nullable=True)
    message = Column(Text, nullable=True)
    status = Column(String(40), default="Pending Review")
    roll_number = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(StaffUser).count() == 0:
            db.add_all([
                StaffUser(
                    full_name="Dr. Principal / Office Admin",
                    email="admin@bgc.edu.in",
                    phone="9823010001",
                    password_hash=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
                    role="admin",
                    department="Central Administration",
                ),
                StaffUser(
                    full_name="Prof. S. Kulkarni",
                    email="faculty.cs@bgc.edu.in",
                    phone="9823010002",
                    password_hash=hash_password(settings.DEFAULT_FACULTY_PASSWORD),
                    role="faculty",
                    department="Computer Science",
                ),
                StaffUser(
                    full_name="Prof. M. Deshpande",
                    email="faculty.com@bgc.edu.in",
                    phone="9823010003",
                    password_hash=hash_password(settings.DEFAULT_FACULTY_PASSWORD),
                    role="faculty",
                    department="Commerce",
                ),
            ])

        if db.query(AdmissionInquiry).count() == 0:
            db.add_all([
                AdmissionInquiry(
                    full_name="Aarav Sanjay Patil",
                    email="aarav.patil@example.com",
                    phone="9850112233",
                    department="Computer Science",
                    dept_code="BCS",
                    class_year="SY",
                    program="B.Sc. Computer Science (BCS)",
                    previous_percentage="87.4% • OBC",
                    message="MahaDBT scholarship concession",
                    status="Admitted",
                    roll_number="BGC-BCS-SY-2026-01",
                ),
                AdmissionInquiry(
                    full_name="Sneha Vikas Kulkarni",
                    email="sneha.k@example.com",
                    phone="9764558899",
                    department="Commerce",
                    dept_code="BCOM",
                    class_year="TY",
                    program="B.Com (NEP 2020 Honours)",
                    previous_percentage="81.0% • Open (EBC)",
                    message="Morning batch",
                    status="Admitted",
                    roll_number="BGC-BCOM-TY-2026-02",
                ),
            ])

        if db.query(Notice).count() == 0:
            db.add_all([
                Notice(
                    title="FY B.Sc. (Computer Science) & B.Com NEP 2020 Merit List Round-II",
                    category="Admission",
                    description="Second merit list for First Year UG programs under SPPU NEP 2020 credit structure published.",
                    badge="LIVE",
                    posted_by="Office Admin",
                ),
                Notice(
                    title="SPPU Semester Examination Form & Mandatory ABC ID Notice",
                    category="SPPU Exam",
                    description="Link DigiLocker ABC ID on SPPU Student Profile before submitting exam forms.",
                    badge="SPPU",
                    posted_by="Examination Section",
                ),
            ])

        if db.query(StudyMaterial).count() == 0:
            db.add_all([
                StudyMaterial(
                    title="SPPU NEP 2020 Python Programming & RAG Lab Manual",
                    department="Computer Science",
                    course_year="SY B.Sc. Computer Science",
                    subject="Problem Solving using Python",
                    resource_link="https://www.pdeabgcollege.edu.in/",
                    notes_summary="Complete unit-wise Python algorithms, vector similarity exercises & viva questions.",
                    faculty_name="Prof. S. Kulkarni",
                ),
                StudyMaterial(
                    title="Corporate Accounting & GST ITC Problem Bank",
                    department="Commerce",
                    course_year="TY B.Com (NEP Honours)",
                    subject="Corporate & Tax Accounting",
                    resource_link="https://www.pdeabgcollege.edu.in/",
                    notes_summary="Solved IGST/CGST/SGST adjustment cases and balance sheet formats.",
                    faculty_name="Prof. M. Deshpande",
                ),
            ])

        if db.query(LectureSchedule).count() == 0:
            db.add_all([
                LectureSchedule(
                    teacher_email="faculty.cs@bgc.edu.in",
                    teacher_name="Prof. S. Kulkarni",
                    department="Computer Science",
                    subject="AI & Python Programming (NEP Major)",
                    course_class="SY B.Sc. Computer Science",
                    day_of_week="Mon - Sat",
                    start_time="10:00",
                    end_time="11:30",
                    room_no="ICT Lab 1",
                    meeting_link="https://meet.google.com/new",
                ),
                LectureSchedule(
                    teacher_email="faculty.com@bgc.edu.in",
                    teacher_name="Prof. M. Deshpande",
                    department="Commerce",
                    subject="Corporate Accounting & FinTech",
                    course_class="TY B.Com (NEP Honours)",
                    day_of_week="Mon - Sat",
                    start_time="11:30",
                    end_time="13:00",
                    room_no="Hall 204",
                    meeting_link="https://meet.google.com/new",
                ),
            ])

        if db.query(LectureDoubt).count() == 0:
            db.add_all([
                LectureDoubt(
                    lecture_id=1,
                    student_roll="BGC-BCS-SY-2026-01",
                    student_name="Aarav Sanjay Patil",
                    student_class="SY B.Sc. Computer Science",
                    topic_name="Unit 2: Python Dictionaries & Vector Search",
                    question="Sir, in today's Python lab, how do we normalize two vectors before computing cosine similarity?",
                    teacher_reply="Divide each vector by its Euclidean (L2) norm using math.sqrt(sum(x*x for x in v)) before taking the dot product.",
                    replied_by="Prof. S. Kulkarni",
                    status="Resolved",
                ),
            ])

        if db.query(AcademicCalendarEvent).count() == 0:
            db.add_all([
                AcademicCalendarEvent(
                    event_date="18 Dec 2026",
                    title="SPPU Winter End-Semester Practical & Viva Exam",
                    event_type="Exam",
                    details="All FY/SY/TY Science & CS labs • Carry certified journals & SPPU Hall Ticket.",
                ),
                AcademicCalendarEvent(
                    event_date="24 Dec 2026",
                    title="MahaDBT & EBC Scholarship Biometric Verification",
                    event_type="Scholarship",
                    details="Admin Block Counter 3 • Mandatory Aadhaar bank seeding confirmation.",
                ),
            ])

        if db.query(CampusEventPhoto).count() == 0:
            db.add_all([
                CampusEventPhoto(
                    tag="DBT Star Science Fest • Dec 2026",
                    title="National Science & Innovation Exhibition",
                    description="Students presenting working AI, IoT, and Analytical Chemistry prototypes at Sangvi Campus.",
                    image_url="https://images.unsplash.com/photo-1532094349884-543bc11b234d?auto=format&fit=crop&w=1200&q=80",
                    featured_in_hero=True,
                ),
                CampusEventPhoto(
                    tag="Annual Convocation • Nov 2026",
                    title="SPPU Degree Distribution & Merit Felicitation",
                    description="Honouring university rankers from B.Sc. Computer Science, B.Com, B.A., and B.Voc faculties.",
                    image_url="https://images.unsplash.com/photo-1523580494863-6f3031224c94?auto=format&fit=crop&w=1200&q=80",
                    featured_in_hero=True,
                ),
            ])

        db.commit()
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
