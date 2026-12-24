
import uuid
from datetime import datetime
from sqlalchemy import (
    BigInteger,
    ForeignKey,
    String,
    DateTime,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GitHubInstallation(Base):
    __tablename__ = "github_installations"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        unique=True,
    )

    installation_id: Mapped[int] = mapped_column(
        BigInteger,
        unique=True,
        nullable=False
    )

    account_login: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    account_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now()
    )
