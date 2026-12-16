from datetime import datetime, timezone, timedelta
from sqlalchemy import Column, Integer, String, Text, Boolean, Float
from app.database import Base

IST = timezone(timedelta(hours=5, minutes=30))


def now_ist_str() -> str:
    return datetime.now(IST).strftime("%d %b %Y, %I:%M %p IST")


class StaffUser(Base):
    __tablename__ = "staff_users"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="faculty")  # faculty | admin
    department = Column(String(100), default="Computer Science")
    is_active = Column(Boolean, default=True)
    created_at = Column(String(60), default=now_ist_str)


class OtpRequest(Base):
    __tablename__ = "otp_requests"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(150), index=True, nullable=False)
    phone = Column(String(20), nullable=False)
    otp_code = Column(String(10), nullable=False)
    expires_at = Column(Float, nullable=False)
    used = Column(Boolean, default=False)
    created_at = Column(String(60), default=now_ist_str)


class AdmissionInquiry(Base):
    __tablename__ = "admission_inquiries"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    ref_code = Column(String(40), unique=True, index=True, nullable=False)
    roll_number = Column(String(50), unique=True, index=True, nullable=True)
    full_name = Column(String(120), nullable=False)
    phone = Column(String(20), index=False, nullable=False)
    department = Column(String(100), nullable=False)
    dept_code = Column(String(20), default="GEN")
    class_year = Column(String(20), default="FY")
    program = Column(String(140), nullable=False)
    previous_percentage = Column(String(50), default="")
    message = Column(Text, default="")
    admin_remark = Column(String(255), default="")
    status = Column(String(40), default="Pending Review")  # Pending Review | Docs Verified | Admitted | Rejected
    created_at = Column(String(60), default=now_ist_str)


class LiveLecture(Base):
    __tablename__ = "live_lectures"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String(140), nullable=False)
    department = Column(String(100), nullable=False)
    course_class = Column(String(120), nullable=False)
    teacher_name = Column(String(120), nullable=False)
    teacher_email = Column(String(150), default="")
    time_slot = Column(String(80), nullable=False)
    room_no = Column(String(60), default="Google Meet Live")
    meeting_link = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(String(60), default=now_ist_str)


class LectureDoubt(Base):
    __tablename__ = "lecture_doubts"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    lecture_id = Column(Integer, index=True, nullable=False)
    student_roll = Column(String(50), index=True, nullable=False)
    student_name = Column(String(120), nullable=False)
    student_class = Column(String(120), nullable=False)
    topic_name = Column(String(140), nullable=False)
    question = Column(Text, nullable=False)
    teacher_reply = Column(Text, default="")
    replied_by = Column(String(120), default="")
    status = Column(String(30), default="Open")
    created_at = Column(String(60), default=now_ist_str)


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


class AcademicCalendarEvent(Base):
    __tablename__ = "academic_calendar_events"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    event_date = Column(String(60), nullable=False)
    title = Column(String(180), nullable=False)
    event_type = Column(String(50), default="Event")
    details = Column(Text, default="")


class StudyMaterial(Base):
    __tablename__ = "study_materials"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(180), nullable=False)
    department = Column(String(100), nullable=False)
    course_year = Column(String(80), nullable=False)
    subject = Column(String(120), nullable=False)
    resource_link = Column(String(255), nullable=False)
    notes_summary = Column(Text, default="")
    uploaded_by = Column(String(120), default="Faculty")
    created_at = Column(String(60), default=now_ist_str)


class CampusEventPhoto(Base):
    __tablename__ = "campus_event_photos"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(180), nullable=False)
    tag = Column(String(80), default="Campus Life")
    description = Column(Text, default="")
    image_url = Column(String(255), nullable=False)
    featured_in_hero = Column(Boolean, default=False)
    uploaded_by = Column(String(120), default="Admin")
    created_at = Column(String(60), default=now_ist_str)


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    student_roll = Column(String(50), index=True, nullable=False)
    student_name = Column(String(120), nullable=False)
    department = Column(String(100), nullable=False)
    course_class = Column(String(120), nullable=False)
    subject = Column(String(140), nullable=False)
    attendance_date = Column(String(40), nullable=False)
    status = Column(String(20), default="Present")  # Present | Absent
    marked_by = Column(String(120), default="Faculty")


class StudentMark(Base):
    __tablename__ = "student_marks"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    student_roll = Column(String(50), index=True, nullable=False)
    student_name = Column(String(120), nullable=False)
    department = Column(String(100), nullable=False)
    course_class = Column(String(120), nullable=False)
    subject = Column(String(140), nullable=False)
    exam_type = Column(String(60), default="Internal / Practical")
    marks_obtained = Column(Float, nullable=False)
    max_marks = Column(Float, default=50.0)
    graded_by = Column(String(120), default="Faculty")


class AssignmentItem(Base):
    __tablename__ = "assignment_items"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(180), nullable=False)
    department = Column(String(100), nullable=False)
    course_class = Column(String(120), nullable=False)
    subject = Column(String(140), nullable=False)
    due_date = Column(String(50), nullable=False)
    description = Column(Text, default="")
    created_by = Column(String(120), default="Faculty")

class AcademicClass(Base):
    __tablename__ = "academic_classes"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, index=True, nullable=False)  # e.g., "1st Std", "10th Std", "FY"
    sort_order = Column(Integer, default=100)
    department = Column(String(100), default="General")
    created_by = Column(String(120), default="Admin")
    
