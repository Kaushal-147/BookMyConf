from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

# 1. The Engine: manages the pool of open connections to PostgreSQL
engine = create_engine(settings.database_url, echo=True)

# 2. SessionLocal: a factory that produces a fresh DB session per HTTP request
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 3. Base: the parent class all our DB models (User, Room, Booking) will inherit from
Base = declarative_base()

# 4. Dependency: gives a route a DB session, and ALWAYS closes it when done
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()