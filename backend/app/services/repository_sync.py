
import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.repository import Repository
from app.services.repository_storage import process_and_store_repository


logger = logging.getLogger(__name__)


async def run_repository_sync(
    repository_id: UUID,
    installation_id: int,
    owner: str,
    repo: str,
    branch: str,
) -> None:
    db = SessionLocal()

    try:
        repository = db.execute(
            select(Repository).where(
                Repository.id == repository_id
            )
        ).scalar_one_or_none()

        if repository is None:
            logger.error(
                "Repository not found for sync: %s",
                repository_id,
            )
            return

        repository.sync_status = "processing"
        repository.sync_error = None
        db.commit()

        total_chunks = await process_and_store_repository(
            db=db,
            repository_id=repository_id,
            installation_id=installation_id,
            owner=owner,
            repo=repo,
            branch=branch,
        )

        # Persist indexed files and chunks before marking sync completed.
        db.commit()

        repository = db.execute(
            select(Repository).where(
                Repository.id == repository_id
            )
        ).scalar_one()

        repository.sync_status = "completed"
        repository.sync_error = None
        repository.last_synced_at = datetime.now(timezone.utc)

        db.commit()

        logger.info(
            "Repository sync completed: %s (%s chunks)",
            repository.full_name,
            total_chunks,
        )

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Repository sync failed: %s",
            repository_id,
        )

        try:
            repository = db.execute(
                select(Repository).where(
                    Repository.id == repository_id
                )
            ).scalar_one_or_none()

            if repository is not None:
                repository.sync_status = "failed"
                repository.sync_error = str(exc)[:4000]
                db.commit()

        except Exception:
            db.rollback()
            logger.exception(
                "Could not update failed sync status: %s",
                repository_id,
            )

    finally:
        db.close()
