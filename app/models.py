from datetime import datetime, timezone, timedelta
from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.database import Base

IST = timezone(timedelta(hours=5, minutes=30))


def now_ist_str() -> str:
    return datetime.now(IST).strftime("%d %b %Y, %I:%M %p IST")


def default_otp_expiry_str(minutes: int = 10) -> str:
    return (datetime.now(IST) + timedelta(minutes=minutes)).isoformat()


if "StaffUser" not in Base.registry._class_registry:
    class StaffUser(Base):
        __tablename__ = "staff_users"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        full_name = Column(String(120), nullable=False)
        email = Column(String(150), unique=True, index=True, nullable=False)
        phone = Column(String(20), nullable=False)
        password_hash = Column(String(255), nullable=False)
        role = Column(String(20), default="faculty")
        faculty_category = Column(String(100), default="Assistant Professor")
        department = Column(String(100), default="Computer Science")
        is_active = Column(Boolean, default=True)
        must_change_password = Column(Boolean, default=False)
        created_at = Column(String(60), default=now_ist_str)
else:
    StaffUser = Base.registry._class_registry["StaffUser"]


if "FacultyCategory" not in Base.registry._class_registry:
    class FacultyCategory(Base):
        __tablename__ = "faculty_categories"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        name = Column(String(100), unique=True, index=True, nullable=False)
        description = Column(String(220), default="Teaching & Academic Faculty")
        created_by = Column(String(120), default="Admin")
else:
    FacultyCategory = Base.registry._class_registry["FacultyCategory"]


if "AcademicClass" not in Base.registry._class_registry:
    class AcademicClass(Base):
        __tablename__ = "academic_classes"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        name = Column(String(80), unique=True, index=True, nullable=False)
        subject = Column(String(140), default="General Science & Mathematics")
        teacher_screen = Column(String(120), default="Live Classroom, Attendance & Doubts")
        sort_order = Column(Integer, default=100)
        department = Column(String(100), default="General")
        created_by = Column(String(120), default="Admin")
else:
    AcademicClass = Base.registry._class_registry["AcademicClass"]


if "AdmissionInquiry" not in Base.registry._class_registry:
    class AdmissionInquiry(Base):
        __tablename__ = "admission_inquiries"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        ref_code = Column(String(40), unique=True, index=True, nullable=True)
        roll_number = Column(String(50), unique=True, index=True, nullable=True)
        full_name = Column(String(120), nullable=False)
        email = Column(String(150), nullable=True)
        phone = Column(String(20), nullable=False)
        password_hash = Column(String(255), nullable=True)
        must_change_password = Column(Boolean, default=True)
        department = Column(String(100), nullable=False)
        dept_code = Column(String(20), default="GEN")
        class_year = Column(String(80), default="1st Std")
        program = Column(String(150), nullable=False)
        previous_percentage = Column(String(40), default="")
        message = Column(Text, default="")
        status = Column(String(40), default="Pending Review")
        admin_remark = Column(String(255), default="")
        created_at = Column(String(60), default=now_ist_str)
else:
    AdmissionInquiry = Base.registry._class_registry["AdmissionInquiry"]


if "LiveLecture" not in Base.registry._class_registry:
    class LiveLecture(Base):
        __tablename__ = "live_lectures"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        subject = Column(String(150), nullable=False)
        department = Column(String(100), nullable=False)
        course_class = Column(String(100), nullable=False)
        teacher_name = Column(String(120), nullable=False)
        teacher_email = Column(String(150), nullable=False)
        time_slot = Column(String(80), nullable=False)
        room_no = Column(String(60), default="Google Meet Live")
        meeting_link = Column(String(400), nullable=False)
        is_active = Column(Boolean, default=True)
        created_at = Column(String(60), default=now_ist_str)

        doubts = relationship(
            "LectureDoubt",
            primaryjoin="LiveLecture.id == foreign(LectureDoubt.lecture_id)",
            cascade="all, delete-orphan",
        )
else:
    LiveLecture = Base.registry._class_registry["LiveLecture"]


if "LectureDoubt" not in Base.registry._class_registry:
    class LectureDoubt(Base):
        __tablename__ = "lecture_doubts"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        lecture_id = Column(Integer, ForeignKey("live_lectures.id", ondelete="CASCADE"), nullable=False, index=True)
        student_roll = Column(String(50), nullable=False, index=True)
        student_name = Column(String(120), nullable=False)
        student_class = Column(String(100), default="")
        topic_name = Column(String(150), default="General Topic")
        question = Column(Text, nullable=False)
        teacher_reply = Column(Text, default="")
        replied_by = Column(String(120), default="")
        status = Column(String(30), default="Open")
        created_at = Column(String(60), default=now_ist_str)
else:
    LectureDoubt = Base.registry._class_registry["LectureDoubt"]


if "CampusEventPhoto" not in Base.registry._class_registry:
    class CampusEventPhoto(Base):
        __tablename__ = "campus_event_photos"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        title = Column(String(160), nullable=False)
        tag = Column(String(80), default="Campus Event")
        description = Column(Text, default="")
        image_url = Column(String(400), nullable=False)
        featured_in_hero = Column(Boolean, default=False)
        uploaded_by = Column(String(120), default="Admin")
        created_at = Column(String(60), default=now_ist_str)
else:
    CampusEventPhoto = Base.registry._class_registry["CampusEventPhoto"]


if "AcademicCalendarEvent" not in Base.registry._class_registry:
    class AcademicCalendarEvent(Base):
        __tablename__ = "academic_calendar_events"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        event_date = Column(String(60), nullable=False)
        title = Column(String(180), nullable=False)
        event_type = Column(String(60), default="Academic")
        details = Column(Text, default="")
        created_at = Column(String(60), default=now_ist_str)
else:
    AcademicCalendarEvent = Base.registry._class_registry["AcademicCalendarEvent"]


if "CampusNotice" not in Base.registry._class_registry:
    class CampusNotice(Base):
        __tablename__ = "campus_notices"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        title = Column(String(200), nullable=False)
        category = Column(String(60), default="General")
        description = Column(Text, nullable=False)
        file_url = Column(String(255), default="")
        badge = Column(String(30), default="NEW")
        posted_by = Column(String(120), default="Admin Office")
        created_at = Column(String(60), default=now_ist_str)
else:
    CampusNotice = Base.registry._class_registry["CampusNotice"]


if "StudyMaterial" not in Base.registry._class_registry:
    class StudyMaterial(Base):
        __tablename__ = "study_materials"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        title = Column(String(180), nullable=False)
        department = Column(String(100), nullable=False)
        course_year = Column(String(80), nullable=False)
        subject = Column(String(140), nullable=False)
        resource_link = Column(String(400), nullable=False)
        notes_summary = Column(Text, default="")
        faculty_name = Column(String(120), nullable=True)
        uploaded_by = Column(String(120), default="Faculty")
        created_at = Column(String(60), default=now_ist_str)
else:
    StudyMaterial = Base.registry._class_registry["StudyMaterial"]


if "AttendanceRecord" not in Base.registry._class_registry:
    class AttendanceRecord(Base):
        __tablename__ = "attendance_records"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        student_roll = Column(String(50), nullable=False, index=True)
        student_name = Column(String(120), nullable=False)
        department = Column(String(100), nullable=False)
        course_class = Column(String(100), nullable=False)
        subject = Column(String(150), nullable=False)
        attendance_date = Column(String(50), nullable=False)
        status = Column(String(20), default="Present")
        marked_by = Column(String(120), nullable=False)
        created_at = Column(String(60), default=now_ist_str)
else:
    AttendanceRecord = Base.registry._class_registry["AttendanceRecord"]


if "StudentMark" not in Base.registry._class_registry:
    class StudentMark(Base):
        __tablename__ = "student_marks"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        student_roll = Column(String(50), nullable=False, index=True)
        student_name = Column(String(120), nullable=False)
        department = Column(String(100), nullable=False)
        course_class = Column(String(100), nullable=False)
        subject = Column(String(150), nullable=False)
        exam_type = Column(String(80), default="Internal Assessment")
        marks_obtained = Column(Float, nullable=False)
        max_marks = Column(Float, default=50.0)
        graded_by = Column(String(120), nullable=False)
        created_at = Column(String(60), default=now_ist_str)
else:
    StudentMark = Base.registry._class_registry["StudentMark"]


if "AssignmentItem" not in Base.registry._class_registry:
    class AssignmentItem(Base):
        __tablename__ = "assignment_items"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        title = Column(String(180), nullable=False)
        department = Column(String(100), nullable=False)
        course_class = Column(String(100), nullable=False)
        subject = Column(String(150), nullable=False)
        due_date = Column(String(50), nullable=False)
        description = Column(Text, default="")
        created_by = Column(String(120), nullable=False)
        created_at = Column(String(60), default=now_ist_str)
else:
    AssignmentItem = Base.registry._class_registry["AssignmentItem"]


if "PasswordResetOtp" not in Base.registry._class_registry:
    class PasswordResetOtp(Base):
        __tablename__ = "password_reset_otps"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        email = Column(String(150), index=True, nullable=False)
        phone = Column(String(20), nullable=False)
        otp_code = Column(String(10), nullable=False)
        expires_at = Column(String(60), nullable=False)
        attempts = Column(Integer, default=0)
        used = Column(Boolean, default=False)
        created_at = Column(String(60), default=now_ist_str)
else:
    PasswordResetOtp = Base.registry._class_registry["PasswordResetOtp"]


if "OtpRequest" not in Base.registry._class_registry:
    class OtpRequest(Base):
        __tablename__ = "otp_requests"
        __table_args__ = {"extend_existing": True}

        id = Column(Integer, primary_key=True, index=True)
        email = Column(String(150), index=True, nullable=False)
        phone = Column(String(20), nullable=False)
        otp_code = Column(String(10), nullable=False)
        expires_at = Column(String(60), nullable=False)
        attempts = Column(Integer, default=0)
        used = Column(Boolean, default=False)
        created_at = Column(String(60), default=now_ist_str)
else:
    OtpRequest = Base.registry._class_registry["OtpRequest"]
