from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class UnifiedLoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=150)
    secret: str = Field(..., min_length=4, max_length=150)


class ForgotPasswordOtpRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=150)
    phone: str = Field(..., min_length=7, max_length=20)


class ForgotPasswordVerifyResetRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=150)
    phone: str = Field(..., min_length=7, max_length=20)
    otp: str = Field(..., min_length=4, max_length=10)
    new_password: str = Field(..., min_length=6, max_length=128)


class StaffCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    phone: str = Field(..., min_length=7, max_length=20)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="faculty")
    faculty_category: Optional[str] = "Assistant Professor"
    department: str = Field(..., min_length=2, max_length=100)


class StaffPasswordUpdate(BaseModel):
    new_password: str = Field(..., min_length=6, max_length=128)


class FacultyCategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = "Teaching & Academic Faculty"


class ClassCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    subject: Optional[str] = "General Science & Mathematics"
    teacher_screen: Optional[str] = "Live Classroom, Attendance & Doubts"
    sort_order: Optional[int] = 100
    department: Optional[str] = "General"


class LectureCreate(BaseModel):
    subject: str = Field(..., min_length=2, max_length=150)
    department: Optional[str] = None
    course_class: str = Field(..., min_length=2, max_length=100)
    start_time: Optional[str] = "10:00"
    end_time: Optional[str] = "11:00"
    time_slot: Optional[str] = None
    room_no: Optional[str] = "Google Meet Live"
    meeting_link: str = Field(..., min_length=5, max_length=400)


class DoubtCreate(BaseModel):
    student_roll: str = Field(..., min_length=2, max_length=50)
    student_name: str = Field(..., min_length=2, max_length=120)
    student_class: Optional[str] = ""
    topic_name: str = Field(..., min_length=2, max_length=150)
    question: str = Field(..., min_length=3, max_length=2000)


class DoubtReply(BaseModel):
    teacher_reply: str = Field(..., min_length=2, max_length=2000)


class InquiryCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120)
    phone: str = Field(..., min_length=7, max_length=20)
    department: str = Field(..., min_length=1, max_length=100)
    dept_code: Optional[str] = "GEN"
    class_year: Optional[str] = "1st Std"
    program: str = Field(..., min_length=1, max_length=150)
    previous_percentage: Optional[str] = ""
    message: Optional[str] = ""


class InquiryStatusUpdate(BaseModel):
    status: str = Field(..., min_length=2, max_length=40)
    full_name: Optional[str] = None
    phone: Optional[str] = None
    class_year: Optional[str] = None
    admin_remark: Optional[str] = ""


class CalendarCreate(BaseModel):
    event_date: str = Field(..., min_length=3, max_length=60)
    title: str = Field(..., min_length=2, max_length=180)
    event_type: str = Field(default="Academic", max_length=60)
    details: Optional[str] = ""


class NoticeCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    category: str = Field(default="General", max_length=60)
    description: str = Field(..., min_length=3, max_length=2000)
    file_url: Optional[str] = ""
    badge: Optional[str] = "NEW"


class MaterialCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=180)
    department: Optional[str] = None
    course_year: str = Field(..., min_length=2, max_length=80)
    subject: str = Field(..., min_length=2, max_length=140)
    resource_link: str = Field(..., min_length=4, max_length=400)
    notes_summary: Optional[str] = ""


class AttendanceCreate(BaseModel):
    student_roll: str = Field(..., min_length=2, max_length=50)
    student_name: str = Field(..., min_length=2, max_length=120)
    course_class: str = Field(..., min_length=2, max_length=100)
    subject: str = Field(..., min_length=2, max_length=150)
    attendance_date: str = Field(..., min_length=3, max_length=50)
    status: str = Field(default="Present")


class MarkCreate(BaseModel):
    student_roll: str = Field(..., min_length=2, max_length=50)
    student_name: str = Field(..., min_length=2, max_length=120)
    course_class: str = Field(..., min_length=2, max_length=100)
    subject: str = Field(..., min_length=2, max_length=150)
    exam_type: str = Field(default="Internal Assessment", max_length=80)
    marks_obtained: float = Field(..., ge=0)
    max_marks: float = Field(default=50.0, gt=0)


class AssignmentCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=180)
    course_class: str = Field(..., min_length=2, max_length=100)
    subject: str = Field(..., min_length=2, max_length=150)
    due_date: str = Field(..., min_length=3, max_length=50)
    description: Optional[str] = ""


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: List[Dict[str, Any]] = Field(default_factory=list)
