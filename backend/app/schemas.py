from datetime import datetime, time
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.models import BookingStatus


# --- Room Schemas ---
class RoomOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    capacity: int
    location: Optional[str] = None
    opening_time: time
    closing_time: time
    requires_approval: bool
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# --- Booking Schemas ---
class BookingCreate(BaseModel):
    room_id: int
    start_time: datetime
    end_time: datetime
    attendee_count: int = Field(..., ge=1)
    purpose: str = Field(..., min_length=2, max_length=255)
    notes: Optional[str] = None

    @model_validator(mode="after")
    def validate_times(self):
        # Ensure timezone-aware timestamps so comparisons don't crash
        if self.start_time.tzinfo is None or self.end_time.tzinfo is None:
            raise ValueError("start_time and end_time must include timezone offset (e.g. +05:30 or Z)")

        # BR-03: end must be after start
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")

        # BR-03: 15-minute steps
        if self.start_time.minute % 15 != 0 or self.end_time.minute % 15 != 0:
            raise ValueError("start_time and end_time must be on 15-minute boundaries (e.g., :00, :15, :30, :45)")

        # BR-01: Minimum duration 30 minutes
        duration_minutes = (self.end_time - self.start_time).total_seconds() / 60
        if duration_minutes < 30:
            raise ValueError("Minimum booking duration is 30 minutes")

        return self


class BookingOut(BaseModel):
    id: int
    room_id: int
    user_id: int
    start_time: datetime
    end_time: datetime
    attendee_count: int
    purpose: str
    notes: Optional[str] = None
    status: BookingStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)