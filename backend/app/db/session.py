from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from sqlalchemy.orm import Session
from collections.abc import Generator


engine = create_engine(
    settings.database_url,
    pool_pre_ping = True,
    pool_recycle=300,
)

SessionLocal = sessionmaker(
    bind = engine,
    autoflush = False,
    autocommit = False
)

def get_db()->Generator[Session,None,None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
