from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import User, CheckIn, RoleEnum
from ..schemas import CheckInOut
from ..deps import require_role

router = APIRouter()

@router.post("/", response_model=CheckInOut, status_code=201)
def register_checkin(
    db: Session = Depends(get_db),
    member: User = Depends(require_role(RoleEnum.member))
):
    checkin = CheckIn(member_id=member.id)
    db.add(checkin)
    db.commit()
    db.refresh(checkin)
    return checkin

@router.get("/my", response_model=List[CheckInOut])
def my_checkins(
    db: Session = Depends(get_db),
    member: User = Depends(require_role(RoleEnum.member))
):
    return db.query(CheckIn).filter(CheckIn.member_id == member.id).order_by(CheckIn.timestamp.desc()).all()