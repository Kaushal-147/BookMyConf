from datetime import time
from app.database import SessionLocal
from app.models import Room, User, UserRole


def seed():
    db = SessionLocal()
    try:
        # 1. Seed a test employee if not present
        if not db.query(User).filter(User.email == "kaushal@company.com").first():
            db.add(User(
                name="Kaushal Darji",
                email="kaushal@company.com",
                role=UserRole.EMPLOYEE,
            ))

        # 2. Seed sample conference rooms if table is empty
        if db.query(Room).count() == 0:
            rooms = [
                Room(
                    name="Boardroom A",
                    description="Main executive conference room with 4K display",
                    capacity=12,
                    location="Floor 3",
                    opening_time=time(9, 0),
                    closing_time=time(19, 0),
                    requires_approval=False,
                ),
                Room(
                    name="Focus Pod 1",
                    description="Compact room for quick syncs and 1-on-1s",
                    capacity=4,
                    location="Floor 2",
                    opening_time=time(9, 0),
                    closing_time=time(19, 0),
                    requires_approval=False,
                ),
                Room(
                    name="Townhall Room",
                    description="Large room requiring Delegate approval",
                    capacity=24,
                    location="Floor 1",
                    opening_time=time(9, 0),
                    closing_time=time(19, 0),
                    requires_approval=True,
                ),
            ]
            db.add_all(rooms)

        db.commit()
        print("Seed completed successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    seed()