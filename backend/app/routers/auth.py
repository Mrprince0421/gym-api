import os
import hmac
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field, field_validator
from ..database import get_db
from ..models import User, RoleEnum
from ..schemas import LoginInput, UserOut, sanitize_text
from ..security import hash_password, verify_password, create_access_token

router = APIRouter()
ADMIN_REGISTER_KEY = os.getenv("ADMIN_REGISTER_KEY", "")

class AdminRegisterWithKey(BaseModel):
    name: str = Field(..., min_length=3, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    admin_key: str = Field(..., min_length=1)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return sanitize_text(v)

@router.post("/register-admin", response_model=UserOut, status_code=201)
def register_admin(data: AdminRegisterWithKey, db: Session = Depends(get_db)):
    if not ADMIN_REGISTER_KEY or not hmac.compare_digest(data.admin_key, ADMIN_REGISTER_KEY):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chave de autorização de administrador inválida."
        )

    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="E-mail já cadastrado.")

    admin = User(
        name=data.name,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=RoleEnum.admin
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin