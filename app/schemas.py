from typing import Optional
from pydantic import BaseModel, Field


class UnifiedLoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3)
    secret: str = Field(..., min_length=4)


class ForgotPasswordOtpRequest(BaseModel):
    email: str = Field(..., min_length=5)
    phone: str = Field(..., min_length=8)


class ForgotPasswordVerifyResetRequest(BaseModel):
    email: str = Field(..., min_length=5)
    phone: str = Field(..., min_length=8)
    otp: str = Field(..., min_length=4, max_length=8)
    new_password: str = Field(..., min_length=6)


class InquiryCreate(BaseModel):
    full_name: str = Field(..., min_length=2)
    phone: str = Field(..., min_length=8)
    department: str = Field(..., min_length=2)
    dept_code: Optional[str] = "GEN"
    class_year: Optional[str] = "FY"
    program: str = Field(..., min_length=2)
    previous_percentage: Optional[str] = ""
    message: Optional[str] = ""


class InquiryStatusUpdate(BaseModel):
    status: str = Field(..., min_length=3)
    admin_remark: Optional[str] = ""
    class_year: Optional[str] = ""


class LectureCreate(BaseModel):
    subject: str = Field(..., min_length=2)
    department: Optional[str] = None
    course_class: str = Field(..., min_length=2)
    start_time: Optional[str] = "10:00"
    end_time: Optional[str] = "11:00"
    time_slot: Optional[str] = None
    room_no: Optional[str] = "Google Meet Live"
    meeting_link: str = Field(..., min_length=5)


class DoubtCreate(BaseModel):
    student_roll: str = Field(..., min_length=3)
    student_name: str = Field(..., min_length=2)
    student_class: str = Field(..., min_length=2)
    topic_name: str = Field(..., min_length=2)
    question: str = Field(..., min_length=3)


class DoubtReply(BaseModel):
    teacher_reply: str = Field(..., min_length=2)


class NoticeCreate(BaseModel):
    title: str = Field(..., min_length=3)
    category: str = "General"
    description: str = Field(..., min_length=3)
    file_url: Optional[str] = ""
    badge: str = "NEW"


class CalendarCreate(BaseModel):
    event_date: str = Field(..., min_length=3)
    title: str = Field(..., min_length=3)
    event_type: str = "Event"
    details: str = ""


class MaterialCreate(BaseModel):
    title: str = Field(..., min_length=2)
    department: Optional[str] = None
    course_year: str = Field(..., min_length=2)
    subject: str = Field(..., min_length=2)
    resource_link: str = Field(..., min_length=4)
    notes_summary: Optional[str] = ""


class StaffCreate(BaseModel):
    full_name: str = Field(..., min_length=2)
    email: str = Field(..., min_length=5)
    phone: str = Field(..., min_length=8)
    password: str = Field(..., min_length=6)
    role: str = "faculty"
    department: str = "Computer Science"


class StaffPasswordUpdate(BaseModel):
    new_password: str = Field(..., min_length=6)


class AttendanceCreate(BaseModel):
    student_roll: str = Field(..., min_length=3)
    student_name: str = Field(..., min_length=2)
    course_class: str = Field(..., min_length=2)
    subject: str = Field(..., min_length=2)
    attendance_date: str = Field(..., min_length=4)
    status: str = "Present"


class MarkCreate(BaseModel):
    student_roll: str = Field(..., min_length=3)
    student_name: str = Field(..., min_length=2)
    course_class: str = Field(..., min_length=2)
    subject: str = Field(..., min_length=2)
    exam_type: str = "Internal / Practical"
    marks_obtained: float
    max_marks: float = 50.0


class AssignmentCreate(BaseModel):
    title: str = Field(..., min_length=2)
    course_class: str = Field(..., min_length=2)
    subject: str = Field(..., min_length=2)
    due_date: str = Field(..., min_length=4)
    description: Optional[str] = ""


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    history: list[dict] = Field(default_factory=list)

class ClassCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    sort_order: Optional[int] = 100
    department: Optional[str] = "General"
    
