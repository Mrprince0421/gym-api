from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime
import bleach
from .models import RoleEnum

def sanitize_text(value: str) -> str:
    return bleach.clean(value.strip(), tags=[], attributes={}, strip=True)

class AdminRegister(BaseModel):
    name: str = Field(..., min_length=3, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return sanitize_text(v)

class UserCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    role: RoleEnum

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return sanitize_text(v)

    @field_validator("role")
    @classmethod
    def disallow_admin_creation(cls, v: RoleEnum) -> RoleEnum:
        if v == RoleEnum.admin:
            raise ValueError("Use a rota específica para cadastrar administradores.")
        return v

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: RoleEnum
    model_config = {"from_attributes": True}

class LoginInput(BaseModel):
    email: EmailStr
    password: str

class WorkoutCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    exercises: str = Field(..., min_length=5, max_length=2000)
    member_id: int

    @field_validator("title", "exercises")
    @classmethod
    def clean_fields(cls, v: str) -> str:
        return sanitize_text(v)

class WorkoutOut(BaseModel):
    id: int
    title: str
    exercises: str
    member_id: int
    trainer_id: int
    created_at: datetime
    model_config = {"from_attributes": True}

class CheckInOut(BaseModel):
    id: int
    member_id: int
    timestamp: datetime
    model_config = {"from_attributes": True}