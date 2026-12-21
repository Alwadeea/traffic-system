from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models
from app.auth import get_current_user
from app.database import get_db
from fastapi import APIRouter
from app.api.routes_crud import router as crud_router
from app.endp_ai import router as ai_router
from app.endpoints_auth import router as auth_router


router = APIRouter()
router.include_router(auth_router)
router.include_router(ai_router)
router.include_router(crud_router)


@router.get("/dashboard/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    today_start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    vehicles_today = (
        db.query(func.count(models.Vehicle.id))
        .filter(models.Vehicle.created_at >= today_start)
        .scalar()
        or 0
    )
    violations_today = (
        db.query(func.count(models.Violation.id))
        .filter(models.Violation.created_at >= today_start)
        .scalar()
        or 0
    )
    critical_cases = (
        db.query(func.count(models.Violation.id))
        .filter(models.Violation.severity == "critical")
        .scalar()
        or 0
    )
    users_count = db.query(func.count(models.User.id)).scalar() or 0

    return {
        "vehicles_today": vehicles_today,
        "violations_today": violations_today,
        "critical_cases": critical_cases,
        "users_count": users_count,
    }


@router.get("/dashboard/daily-stats")
def dashboard_daily_stats(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    today_start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    labels = []
    violations_series = []
    vehicles_series = []

    for i in range(6, -1, -1):
        day_start = today_start - timedelta(days=i)
        day_end = day_start + timedelta(days=1)
        labels.append(day_start.strftime("%m-%d"))

        v_count = (
            db.query(func.count(models.Violation.id))
            .filter(
                models.Violation.created_at >= day_start,
                models.Violation.created_at < day_end,
            )
            .scalar()
            or 0
        )
        c_count = (
            db.query(func.count(models.Vehicle.id))
            .filter(
                models.Vehicle.created_at >= day_start,
                models.Vehicle.created_at < day_end,
            )
            .scalar()
            or 0
        )
        violations_series.append(v_count)
        vehicles_series.append(c_count)

    return {
        "labels": labels,
        "violations": violations_series,
        "vehicles": vehicles_series,
    }
