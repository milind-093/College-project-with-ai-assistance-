from sqlalchemy import Boolean, Column, Float, Integer, String, Text
from app.database import Base


class StaffUser(Base):
    __tablename__ = "staff_users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    phone = Column(String(30), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False)  # "admin" | "faculty"
    faculty_category = Column(String(100), default="Assistant Professor")
    department = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    must_change_password = Column(Boolean, default=False)
    created_at = Column(String(60), default="")


class AcademicClass(Base):
    __tablename__ = "academic_classes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, index=True, nullable=False)
    subject = Column(String(140), default="General Science & Mathematics")
    teacher_screen = Column(String(120), default="Live Classroom, Attendance & Doubts")
    sort_order = Column(Integer, default=100)
    department = Column(String(100), default="General")
    created_by = Column(String(120), default="Admin")


class FacultyCategory(Base):
    __tablename__ = "faculty_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(String(220), default="Teaching & Academic Faculty")
    created_by = Column(String(120), default="Admin")


class AdmissionInquiry(Base):
    __tablename__ = "admission_inquiries"

    id = Column(Integer, primary_key=True, index=True)
    ref_code = Column(String(40), index=True)
    roll_number = Column(String(50), index=True, nullable=True)
    full_name = Column(String(120), nullable=False)
    phone = Column(String(30), nullable=False)
    email = Column(String(120), nullable=True)
    password_hash = Column(String(255), nullable=True)
    must_change_password = Column(Boolean, default=True)
    department = Column(String(100), nullable=False)
    dept_code = Column(String(20), default="GEN")
    class_year = Column(String(80), default="1st Std")
    program = Column(String(140), nullable=False)
    previous_percentage = Column(String(40), default="")
    message = Column(Text, default="")
    status = Column(String(40), default="Pending Review")
    admin_remark = Column(String(255), default="")
    created_at = Column(String(60), default="")


class LiveLecture(Base):
    __tablename__ = "live_lectures"

    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String(160), nullable=False)
    department = Column(String(100), nullable=False)
    course_class = Column(String(100), nullable=False)
    teacher_name = Column(String(120), nullable=False)
    teacher_email = Column(String(120), nullable=False)
    time_slot = Column(String(80), nullable=False)
    room_no = Column(String(80), default="Google Meet Live")
    meeting_link = Column(String(300), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(String(60), default="")


class LectureDoubt(Base):
    __tablename__ = "lecture_doubts"

    id = Column(Integer, primary_key=True, index=True)
    lecture_id = Column(Integer, index=True, nullable=False)
    student_roll = Column(String(50), nullable=False)
    student_name = Column(String(120), nullable=False)
    student_class = Column(String(80), default="")
    topic_name = Column(String(160), nullable=False)
    question = Column(Text, nullable=False)
    teacher_reply = Column(Text, default="")
    replied_by = Column(String(120), default="")
    status = Column(String(30), default="Open")
    created_at = Column(String(60), default="")


class CampusNotice(Base):
    __tablename__ = "campus_notices"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(60), nullable=False)
    description = Column(Text, nullable=False)
    file_url = Column(String(255), default="")
    badge = Column(String(30), default="NEW")
    posted_by = Column(String(120), default="Admin Office")
    created_at = Column(String(60), default="")


class CampusEventPhoto(Base):
    __tablename__ = "campus_event_photos"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    tag = Column(String(80), default="Campus Event")
    description = Column(Text, default="")
    image_url = Column(String(300), nullable=False)
    featured_in_hero = Column(Boolean, default=False)
    uploaded_by = Column(String(120), default="Admin")
    created_at = Column(String(60), default="")


class AcademicCalendarEvent(Base):
    __tablename__ = "academic_calendar_events"

    id = Column(Integer, primary_key=True, index=True)
    event_date = Column(String(60), nullable=False)
    title = Column(String(200), nullable=False)
    event_type = Column(String(60), default="Exam")
    details = Column(Text, default="")
    created_at = Column(String(60), default="")


class StudyMaterial(Base):
    __tablename__ = "study_materials"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    department = Column(String(100), nullable=False)
    course_year = Column(String(80), nullable=False)
    subject = Column(String(160), nullable=False)
    faculty_name = Column(String(120), nullable=True)
    resource_link = Column(String(300), nullable=False)
    notes_summary = Column(Text, default="")
    uploaded_by = Column(String(120), default="Faculty")
    created_at = Column(String(60), default="")


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    student_roll = Column(String(50), index=True, nullable=False)
    student_name = Column(String(120), nullable=False)
    department = Column(String(100), nullable=False)
    course_class = Column(String(100), nullable=False)
    subject = Column(String(160), nullable=False)
    attendance_date = Column(String(50), nullable=False)
    status = Column(String(20), default="Present")
    marked_by = Column(String(120), nullable=False)
    created_at = Column(String(60), default="")


class StudentMark(Base):
    __tablename__ = "student_marks"

    id = Column(Integer, primary_key=True, index=True)
    student_roll = Column(String(50), index=True, nullable=False)
    student_name = Column(String(120), nullable=False)
    department = Column(String(100), nullable=False)
    course_class = Column(String(100), nullable=False)
    subject = Column(String(160), nullable=False)
    exam_type = Column(String(80), default="Internal Assessment")
    marks_obtained = Column(Float, nullable=False)
    max_marks = Column(Float, default=50.0)
    graded_by = Column(String(120), nullable=False)
    created_at = Column(String(60), default="")


class AssignmentItem(Base):
    __tablename__ = "assignment_items"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    department = Column(String(100), nullable=False)
    course_class = Column(String(100), nullable=False)
    subject = Column(String(160), nullable=False)
    due_date = Column(String(60), nullable=False)
    description = Column(Text, default="")
    created_by = Column(String(120), nullable=False)
    created_at = Column(String(60), default="")


class AssignmentSubmission(Base):
    __tablename__ = "assignment_submissions"

    id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(Integer, index=True, nullable=False)
    student_roll = Column(String(50), index=True, nullable=False)
    student_name = Column(String(120), nullable=False)
    department = Column(String(100), nullable=False)
    course_class = Column(String(100), nullable=False)
    submission_link = Column(String(300), default="")
    notes = Column(Text, default="")
    status = Column(String(40), default="Submitted")
    teacher_remark = Column(String(255), default="")
    submitted_at = Column(String(60), default="")


class OtpRequest(Base):
    __tablename__ = "otp_requests"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(120), index=True, nullable=False)
    phone = Column(String(30), nullable=False)
    otp_code = Column(String(128), nullable=False)
    expires_at = Column(String(60), nullable=False)
    attempts = Column(Integer, default=0)
    used = Column(Boolean, default=False)


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(120), nullable=False)
    title = Column(String(180), nullable=False)
    content = Column(Text, nullable=False)
