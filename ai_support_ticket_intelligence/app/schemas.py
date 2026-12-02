from pydantic import BaseModel, Field
from typing import Optional

class LoginRequest(BaseModel):
    email: str
    password: str

class TicketCreate(BaseModel):
    subject: str = Field(min_length=4, max_length=180)
    message: str = Field(min_length=10)
    priority: Optional[str] = "Medium"

class TicketUpdate(BaseModel):
    status: Optional[str] = None
    assigned_to: Optional[int] = None

class ReplyCreate(BaseModel):
    body: str = Field(min_length=1, max_length=5000)
