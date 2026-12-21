from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models
from app.auth import get_current_user
from app.database import get_db

router = APIRouter(tags=["CRUD"])


# ---------- Schemas ----------
class UserCreate(BaseModel):
    full_name: str
    user_name: str
    email: str
    phone: Optional[str] = None
    organization: Optional[str] = None
    role: str = "operator"
    password: str
    is_active: bool = True

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    user_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    organization: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None

@router.patch("/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    obj = db.query(models.User).filter(models.User.id == user_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id, "is_active": obj.is_active, "role": obj.role}

class VehicleCreate(BaseModel):
    plate_number: str
    vehicle_type: Optional[str] = None
    owner_name: Optional[str] = None
    owner_id: Optional[str] = None
    model: Optional[str] = None
    color: Optional[str] = None
    year: Optional[int] = None
    license_status: str = "سارية"


class ViolationCreate(BaseModel):
    violation_number: str
    vehicle_id: Optional[int] = None
    vehicle_plate: str
    violation_type: str
    location: str
    amount: float
    description: Optional[str] = None
    status: str = "غير مدفوعة"


class ViolationStatusUpdate(BaseModel):
    status: str


class CameraCreate(BaseModel):
    name: str
    location: str
    status: str = "نشطة"
    camera_type: Optional[str] = None
    ip_address: Optional[str] = None


class PatrolCreate(BaseModel):
    name: str
    officers: Optional[str] = None
    location: str
    status: str = "نشطة"
    vehicle_number: Optional[str] = None


class InspectionCreate(BaseModel):
    name: str
    location: str
    status: str = "نشط"
    officer_in_charge: Optional[str] = None
    traffic_level: str = "متوسط"


class SettingUpsert(BaseModel):
    key: str
    value: str
    category: Optional[str] = "general"
    description: Optional[str] = None

class VehicleUpdate(BaseModel):
    plate_number: Optional[str] = None
    vehicle_type: Optional[str] = None
    owner_name: Optional[str] = None
    color: Optional[str] = None
    license_status: Optional[str] = None

@router.patch("/vehicles/{vehicle_id}")
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    obj = db.query(models.Vehicle).filter(models.Vehicle.id == vehicle_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="المركبة غير موجودة")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id, "plate_number": obj.plate_number}

# ---------- Dashboard Stats ----------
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
        db.query(func.count(models.Alert.id))
        .filter(models.Alert.priority == "مرتفع")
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
    labels, violations_series, vehicles_series = [], [], []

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


# ---------- Users ----------
@router.get("/users")
def list_users(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    rows = db.query(models.User).order_by(models.User.id.desc()).all()
    return [
        {
            "id": r.id,
            "full_name": r.full_name,
            "user_name": r.user_name,
            "email": r.email,
            "phone": r.phone,
            "organization": r.organization,
            "role": r.role,
            "is_active": r.is_active,
        }
        for r in rows
    ]


@router.post("/users", status_code=201)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    exists = (
        db.query(models.User)
        .filter(
            (models.User.user_name == payload.user_name)
            | (models.User.email == payload.email)
        )
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail="اسم المستخدم أو البريد مستخدم مسبقاً")

    obj = models.User(
        full_name=payload.full_name,
        user_name=payload.user_name,
        email=payload.email,
        phone=payload.phone,
        organization=payload.organization,
        role=payload.role,
        password_hash=payload.password,
        is_active=payload.is_active,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id, "user_name": obj.user_name}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    obj = db.query(models.User).filter(models.User.id == user_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="المستخدم غير موجود")
    db.delete(obj)
    db.commit()
    return {"deleted": True, "id": user_id}


# ---------- Vehicles ----------
@router.get("/vehicles")
def list_vehicles(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    rows = db.query(models.Vehicle).order_by(models.Vehicle.id.desc()).all()
    return [
        {
            "id": r.id,
            "plate_number": r.plate_number,
            "vehicle_type": r.vehicle_type,
            "owner_name": r.owner_name,
            "owner_id": r.owner_id,
            "model": r.model,
            "color": r.color,
            "year": r.year,
            "license_status": r.license_status,
        }
        for r in rows
    ]


@router.post("/vehicles", status_code=201)
def create_vehicle(
    payload: VehicleCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if db.query(models.Vehicle).filter(models.Vehicle.plate_number == payload.plate_number).first():
        raise HTTPException(status_code=400, detail="رقم اللوحة مسجل مسبقاً")
    obj = models.Vehicle(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id, "plate_number": obj.plate_number}


@router.delete("/vehicles/{vehicle_id}")
def delete_vehicle(
    vehicle_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    obj = db.query(models.Vehicle).filter(models.Vehicle.id == vehicle_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="المركبة غير موجودة")
    db.delete(obj)
    db.commit()
    return {"deleted": True, "id": vehicle_id}


# ---------- Violations ----------
@router.get("/violations")
def list_violations(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    rows = db.query(models.Violation).order_by(models.Violation.id.desc()).all()
    return [
        {
            "id": r.id,
            "violation_number": r.violation_number,
            "vehicle_id": r.vehicle_id,
            "vehicle_plate": r.vehicle_plate,
            "violation_type": r.violation_type,
            "location": r.location,
            "amount": r.amount,
            "description": r.description,
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/violations", status_code=201)
def create_violation(
    payload: ViolationCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = payload.model_dump()
    data["violation_date"] = datetime.utcnow()
    if not data.get("vehicle_id"):
        veh = (
            db.query(models.Vehicle)
            .filter(models.Vehicle.plate_number == payload.vehicle_plate)
            .first()
        )
        if veh:
            data["vehicle_id"] = veh.id
    obj = models.Violation(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id, "violation_number": obj.violation_number}


@router.patch("/violations/{violation_id}")
def update_violation_status(
    violation_id: int,
    payload: ViolationStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    obj = db.query(models.Violation).filter(models.Violation.id == violation_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="المخالفة غير موجودة")
    obj.status = payload.status
    if payload.status == "مدفوعة":
        obj.paid_at = datetime.utcnow()
    db.commit()
    return {"id": obj.id, "status": obj.status}


# ---------- Cameras ----------
@router.get("/cameras")
def list_cameras(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    rows = db.query(models.Camera).order_by(models.Camera.id.desc()).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "location": r.location,
            "status": r.status,
            "camera_type": r.camera_type,
            "ip_address": r.ip_address,
        }
        for r in rows
    ]


@router.post("/cameras", status_code=201)
def create_camera(
    payload: CameraCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    obj = models.Camera(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id, "name": obj.name}


# ---------- Patrols & Inspection Points & Settings ----------
@router.get("/patrols")
def list_patrols(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    rows = db.query(models.Patrol).order_by(models.Patrol.id.desc()).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "officers": r.officers,
            "location": r.location,
            "status": r.status,
            "vehicle_number": r.vehicle_number,
        }
        for r in rows
    ]


@router.post("/patrols", status_code=201)
def create_patrol(
    payload: PatrolCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    obj = models.Patrol(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id, "name": obj.name}


@router.get("/inspection-points")
def list_inspections(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    rows = db.query(models.InspectionPoint).order_by(models.InspectionPoint.id.desc()).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "location": r.location,
            "status": r.status,
            "officer_in_charge": r.officer_in_charge,
            "traffic_level": r.traffic_level,
        }
        for r in rows
    ]


@router.post("/inspection-points", status_code=201)
def create_inspection(
    payload: InspectionCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    obj = models.InspectionPoint(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id, "name": obj.name}


@router.get("/settings")
def list_settings(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    rows = db.query(models.Setting).order_by(models.Setting.id.asc()).all()
    return [
        {
            "id": r.id,
            "key": r.key,
            "value": r.value,
            "category": r.category,
            "description": r.description,
        }
        for r in rows
    ]


@router.post("/settings")
def upsert_setting(
    payload: SettingUpsert,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    obj = db.query(models.Setting).filter(models.Setting.key == payload.key).first()
    if obj:
        obj.value = payload.value
        obj.category = payload.category
        obj.description = payload.description
    else:
        obj = models.Setting(**payload.model_dump())
        db.add(obj)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id, "key": obj.key, "value": obj.value}
