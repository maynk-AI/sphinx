
import asyncio
import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.repository import Repository
from app.services.github import get_installation_repository
from app.services.repository_storage import process_and_store_repository


logger = logging.getLogger(__name__)


def run_repository_sync(
    repository_id: UUID,
    installation_id: int,
    github_repo_id: int,
) -> None:
    asyncio.run(
        _run_repository_sync(
            repository_id=repository_id,
            installation_id=installation_id,
            github_repo_id=github_repo_id,
        )
    )


async def _run_repository_sync(
    repository_id: UUID,
    installation_id: int,
    github_repo_id: int,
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

        requested_owner = repository.owner
        requested_repo = repository.name
        repository.sync_status = "processing"
        repository.sync_error = None
        db.commit()

        selected_repository, access_token = await get_installation_repository(
            installation_id,
            requested_owner,
            requested_repo,
        )
        if selected_repository["id"] != github_repo_id:
            raise ValueError("Selected repository is no longer available to this GitHub installation")

        repository = db.execute(
            select(Repository).where(Repository.id == repository_id)
        ).scalar_one()
        repository.name = selected_repository["name"]
        repository.full_name = selected_repository["full_name"]
        repository.owner = selected_repository["owner"]["login"]
        repository.default_branch = selected_repository["default_branch"]
        repository.is_private = selected_repository["private"]
        repository.html_url = selected_repository["html_url"]
        repository.description = selected_repository["description"]
        canonical_owner = repository.owner
        canonical_repo = repository.name
        canonical_branch = repository.default_branch
        db.commit()

        total_chunks = await process_and_store_repository(
            db=db,
            repository_id=repository_id,
            installation_id=installation_id,
            owner=canonical_owner,
            repo=canonical_repo,
            branch=canonical_branch,
            access_token=access_token,
        )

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

    except (KeyboardInterrupt, SystemExit):
        raise

    except BaseException as exc:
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
