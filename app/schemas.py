from pydantic import BaseModel, Field


class UnifiedLoginRequest(BaseModel):
    identifier: str = Field(..., min_length=2)
    secret: str = Field(..., min_length=4)


class ForgotPasswordOtpRequest(BaseModel):
    email: str = Field(..., min_length=4)
    phone: str = Field(..., min_length=7)


class ForgotPasswordVerifyResetRequest(BaseModel):
    email: str = Field(..., min_length=4)
    phone: str = Field(..., min_length=7)
    otp: str = Field(..., min_length=4, max_length=10)
    new_password: str = Field(..., min_length=6)


class InquiryCreate(BaseModel):
    full_name: str = Field(..., min_length=2)
    phone: str = Field(..., min_length=7)
    department: str = Field(..., min_length=2)
    dept_code: str = Field(default="GEN", max_length=20)
    class_year: str = Field(default="1st Std", max_length=80)
    program: str = Field(..., min_length=2)
    previous_percentage: str | None = ""
    message: str | None = ""


class InquiryStatusUpdate(BaseModel):
    status: str = Field(..., min_length=2)
    full_name: str | None = None
    phone: str | None = None
    class_year: str | None = None
    admin_remark: str | None = ""


class LectureCreate(BaseModel):
    subject: str = Field(..., min_length=2)
    department: str | None = None
    course_class: str = Field(..., min_length=2)
    time_slot: str | None = None
    start_time: str | None = "10:00"
    end_time: str | None = "11:00"
    room_no: str | None = "Google Meet Live"
    meeting_link: str = Field(..., min_length=5)


class DoubtCreate(BaseModel):
    student_roll: str = Field(..., min_length=2)
    student_name: str = Field(..., min_length=2)
    student_class: str | None = ""
    topic_name: str = Field(..., min_length=2)
    question: str = Field(..., min_length=2)


class DoubtReply(BaseModel):
    teacher_reply: str = Field(..., min_length=1)


class NoticeCreate(BaseModel):
    title: str = Field(..., min_length=2)
    category: str = Field(..., min_length=2)
    description: str = Field(..., min_length=2)
    file_url: str | None = ""
    badge: str | None = "NEW"


class CalendarCreate(BaseModel):
    event_date: str = Field(..., min_length=2)
    title: str = Field(..., min_length=2)
    event_type: str = Field(default="Exam", min_length=2)
    details: str | None = ""


class MaterialCreate(BaseModel):
    title: str = Field(..., min_length=2)
    department: str | None = None
    course_year: str = Field(..., min_length=1)
    subject: str = Field(..., min_length=2)
    resource_link: str = Field(..., min_length=3)
    notes_summary: str | None = ""


class AttendanceCreate(BaseModel):
    student_roll: str = Field(..., min_length=2)
    student_name: str = Field(..., min_length=2)
    course_class: str = Field(..., min_length=1)
    subject: str = Field(..., min_length=2)
    attendance_date: str = Field(..., min_length=2)
    status: str = Field(..., min_length=2)


class MarkCreate(BaseModel):
    student_roll: str = Field(..., min_length=2)
    student_name: str = Field(..., min_length=2)
    course_class: str = Field(..., min_length=1)
    subject: str = Field(..., min_length=2)
    exam_type: str = Field(default="Internal Assessment", min_length=2)
    marks_obtained: float = Field(..., ge=0)
    max_marks: float = Field(default=50.0, gt=0)


class AssignmentCreate(BaseModel):
    title: str = Field(..., min_length=2)
    course_class: str = Field(..., min_length=1)
    subject: str = Field(..., min_length=2)
    due_date: str = Field(..., min_length=2)
    description: str | None = ""


class AssignmentSubmissionCreate(BaseModel):
    student_roll: str = Field(..., min_length=2)
    submission_link: str | None = ""
    notes: str | None = ""


class AssignmentSubmissionGrade(BaseModel):
    status: str = Field(default="Checked", min_length=2)
    teacher_remark: str = Field(default="")


class StaffCreate(BaseModel):
    full_name: str = Field(..., min_length=2)
    email: str = Field(..., min_length=4)
    phone: str = Field(..., min_length=7)
    password: str = Field(..., min_length=6)
    role: str = Field(default="faculty")
    faculty_category: str | None = "Assistant Professor"
    department: str = Field(..., min_length=2)


class StaffUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    role: str | None = None
    faculty_category: str | None = None
    department: str | None = None


class StaffPasswordUpdate(BaseModel):
    new_password: str = Field(..., min_length=6)


class ClassCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    subject: str = Field(..., min_length=2, max_length=140)
    teacher_screen: str = Field(default="Live Classroom, Attendance & Doubts", max_length=120)
    sort_order: int | None = 100
    department: str | None = "General"


class FacultyCategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: str | None = "Teaching & Academic Faculty"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    history: list[dict] = []
