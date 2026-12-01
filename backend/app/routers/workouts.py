from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import User, Workout, RoleEnum
from ..schemas import WorkoutCreate, WorkoutOut
from ..deps import require_role, get_current_user
from ..cache import get_cache, set_cache, invalidate_cache

router = APIRouter()


@router.post("/", response_model=WorkoutOut, status_code=201)
def create_workout(
        data: WorkoutCreate,
        db: Session = Depends(get_db),
        trainer: User = Depends(require_role(RoleEnum.trainer))
):
    member = db.query(User).filter(User.id == data.member_id, User.role == RoleEnum.member).first()
    if not member:
        raise HTTPException(status_code=404, detail="Aluno não encontrado.")

    workout = Workout(
        title=data.title,
        exercises=data.exercises,
        member_id=data.member_id,
        trainer_id=trainer.id
    )
    db.add(workout)
    db.commit()
    db.refresh(workout)

    # Invalidação explícita do cache deste aluno ao cadastrar novo treino
    invalidate_cache(f"workouts:member:{data.member_id}")
    return workout


@router.get("/my", response_model=List[WorkoutOut])
def get_my_workouts(
        db: Session = Depends(get_db),
        member: User = Depends(require_role(RoleEnum.member))
):
    cache_key = f"workouts:member:{member.id}"
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    workouts = db.query(Workout).filter(Workout.member_id == member.id).all()
    serialized = [WorkoutOut.model_validate(w).model_dump() for w in workouts]
    set_cache(cache_key, serialized, ttl=300)  # TTL de 5 minutos
    return serialized


@router.get("/", response_model=List[WorkoutOut])
def list_all_workouts(
        db: Session = Depends(get_db),
        _: User = Depends(require_role(RoleEnum.trainer, RoleEnum.admin))
):
    return db.query(Workout).all()