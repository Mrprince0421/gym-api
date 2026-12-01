from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import User, RoleEnum
from ..schemas import UserCreate, UserOut
from ..security import hash_password
from ..deps import require_role

router = APIRouter()

@router.post("/", response_model=UserOut, status_code=201)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(RoleEnum.admin))
):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="E-mail já cadastrado.")
    user = User(
        name=data.name,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=data.role
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.get("/", response_model=List[UserOut])
def list_users(
    role: RoleEnum | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_role(RoleEnum.admin, RoleEnum.trainer))
):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    return query.all()