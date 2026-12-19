from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from typing import List
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import Base, engine, get_db

IST = ZoneInfo("Asia/Kolkata")


@asynccontextmanager
async def lifespan(app: FastAPI):
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="BookMyConf API", lifespan=lifespan)

# Allow our Next.js frontend (localhost:3000) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@app.get("/rooms", response_model=List[schemas.RoomOut])
def list_rooms(db: Session = Depends(get_db)):
    return db.query(models.Room).filter(models.Room.is_active == True).order_by(models.Room.id).all()


@app.get("/rooms/{room_id}/bookings", response_model=List[schemas.BookingOut])
def get_room_bookings(
    room_id: int,
    target_date: date = Query(..., alias="date", description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    room = db.query(models.Room).filter(models.Room.id == room_id).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    day_start = datetime(target_date.year, target_date.month, target_date.day, 0, 0, tzinfo=IST)
    day_end = day_start + timedelta(days=1)

    return (
        db.query(models.Booking)
        .filter(
            models.Booking.room_id == room_id,
            models.Booking.status.in_([models.BookingStatus.PENDING_APPROVAL, models.BookingStatus.CONFIRMED]),
            models.Booking.start_time < day_end,
            models.Booking.end_time > day_start,
        )
        .order_by(models.Booking.start_time)
        .all()
    )


@app.post("/bookings", response_model=schemas.BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(payload: schemas.BookingCreate, db: Session = Depends(get_db)):
    # 1. Mock auth: grab our seeded employee for now (replaced with OAuth later)
    user = db.query(models.User).filter(models.User.email == "kaushal@company.com").first()
    if not user:
        raise HTTPException(status_code=500, detail="Seeded user not found. Run python -m app.seed")

    # 2. Check room exists & is active
    room = db.query(models.Room).filter(models.Room.id == payload.room_id, models.Room.is_active == True).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found or inactive")

    now_utc = datetime.now(timezone.utc)
    start_ist = payload.start_time.astimezone(IST)
    end_ist = payload.end_time.astimezone(IST)

    # BR-05: Cannot book in the past
    if payload.start_time < now_utc:
        raise HTTPException(status_code=400, detail="Cannot book a slot in the past")

    # BR-04: Up to 1 month (31 days) in advance
    if payload.start_time > now_utc + timedelta(days=31):
        raise HTTPException(status_code=400, detail="Bookings can only be made up to 1 month in advance")

    # BR-02: Same-day & within room working hours
    if start_ist.date() != end_ist.date():
        raise HTTPException(status_code=400, detail="Booking must start and end on the same day")
    if start_ist.time() < room.opening_time or end_ist.time() > room.closing_time:
        raise HTTPException(
            status_code=400,
            detail=f"Booking must be within room hours ({room.opening_time.strftime('%H:%M')}–{room.closing_time.strftime('%H:%M')})",
        )

    # BR-06: Capacity check
    if payload.attendee_count > room.capacity:
        raise HTTPException(
            status_code=400,
            detail=f"Attendee count ({payload.attendee_count}) exceeds room capacity ({room.capacity})",
        )

    # Approval workflow: if room requires approval, hold slot as PENDING_APPROVAL
    initial_status = (
        models.BookingStatus.PENDING_APPROVAL
        if room.requires_approval
        else models.BookingStatus.CONFIRMED
    )

    booking = models.Booking(
        room_id=room.id,
        user_id=user.id,
        start_time=payload.start_time,
        end_time=payload.end_time,
        attendee_count=payload.attendee_count,
        purpose=payload.purpose,
        notes=payload.notes,
        status=initial_status,
    )

    db.add(booking)
    try:
        db.commit()
        db.refresh(booking)
    except IntegrityError as e:
        db.rollback()
        # Catch our PostgreSQL exclusion constraint violation cleanly
        if "excl_no_overlapping_bookings" in str(e.orig):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This time slot overlaps with an existing booking for this room.",
            )
        raise

    return booking