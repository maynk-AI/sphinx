import uuid
from sqlalchemy import String,DateTime,Uuid,func
from sqlalchemy.orm import Mapped , mapped_column
from datetime import datetime
from app.db.base import Base

class User(Base):
    __tablename__ = "users"

    id:Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key = True,
        default = uuid.uuid4
    )

    auth_subject: Mapped[str] = mapped_column(
        String(255),
        unique = True,
        index = True,
        nullable = False
    )

    name : Mapped[str|None] = mapped_column(String(255))
    email : Mapped[str|None] = mapped_column(String(255))
    avatar_url : Mapped[str | None] = mapped_column(String(500))

    created_at : Mapped[datetime] = mapped_column(
        DateTime(timezone = True),
        server_default = func.now()
    )

    updated_at : Mapped[datetime] = mapped_column(
        DateTime(timezone = True),
        server_default = func.now(),
        onupdate = func.now()
    )
