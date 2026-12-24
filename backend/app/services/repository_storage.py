import httpx
import os
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.code_chunk import CodeChunk
from app.models.repository_file import RepositoryFile
from app.services.code_chunker import chunk_parsed_file
from app.services.code_parser import parse_source_file
from app.services.file_filter import filter_repository_files
from app.services.github import (
    create_installation_token,
    get_repository_file_content,
    get_repository_tree,
)

def save_repository_file(
    db: Session,
    repository_id: UUID,
    file_data: dict,
    chunks: list[dict],
 ) -> RepositoryFile:

    statement = select(RepositoryFile).where(
        RepositoryFile.repository_id == repository_id,
        RepositoryFile.file_path == file_data["path"],
    )

    repository_file = db.execute(statement).scalar_one_or_none()

    if repository_file is not None:

        if repository_file.sha == file_data["sha"]:
            return repository_file

        db.execute(
            delete(CodeChunk).where(
                CodeChunk.repository_file_id == repository_file.id
            )
        )

        repository_file.sha = file_data["sha"]
        repository_file.language = file_data["language"]
        repository_file.size = file_data.get("size")
        repository_file.extension = (
            os.path.splitext(file_data["path"])[1] or None
        )

    else:
        repository_file = RepositoryFile(
            repository_id=repository_id,
            file_path=file_data["path"],
            file_name=os.path.basename(file_data["path"]),
            extension=os.path.splitext(file_data["path"])[1] or None,
            language=file_data["language"],
            sha=file_data["sha"],
            size=file_data.get("size"),
        )

        db.add(repository_file)
        db.flush()

    for chunk in chunks:
        db.add(
            CodeChunk(
                repository_file_id=repository_file.id,
                chunk_index=chunk["chunk_index"],
                content=chunk["content"],
                node_types=chunk["node_types"],
                has_errors=chunk["has_errors"],
            )
        )

    return repository_file


async def process_and_store_repository(
    db: Session,
    repository_id: UUID,
    installation_id: int,
    owner: str,
    repo: str,
    branch: str,
) -> int:

    installation_token = await create_installation_token(installation_id)
    access_token = installation_token["token"]

    async with httpx.AsyncClient(timeout=30.0) as client:

        tree_data = await get_repository_tree(
            installation_id,
            owner,
            repo,
            branch,
            access_token=access_token,
        )

        if tree_data.get("truncated"):
            raise ValueError("GitHub returned an incomplete repository tree")

        filtered_files = filter_repository_files(tree_data["tree"])

        current_paths = {
            file["path"] for file in filtered_files
        }

        stored_files = db.execute(
            select(RepositoryFile).where(
                RepositoryFile.repository_id == repository_id
            )
        ).scalars().all()

        for stored_file in stored_files:
            if stored_file.file_path not in current_paths:
                db.execute(
                    delete(CodeChunk).where(
                        CodeChunk.repository_file_id == stored_file.id
                    )
                )
                db.delete(stored_file)

        total_chunks = 0

        for file in filtered_files:

            statement = select(RepositoryFile).where(
                RepositoryFile.repository_id == repository_id,
                RepositoryFile.file_path == file["path"],
            )

            existing_file = db.execute(statement).scalar_one_or_none()

            if existing_file is not None and existing_file.sha == file["sha"]:
                chunk_count = db.execute(
                    select(func.count())
                    .select_from(CodeChunk)
                    .where(
                        CodeChunk.repository_file_id == existing_file.id
                    )
                ).scalar_one()

                total_chunks += chunk_count
                continue

            try:
                content = await get_repository_file_content(
                    installation_id,
                    owner,
                    repo,
                    file["path"],
                    branch,
                    access_token=access_token,
                    client=client,
                )
            except (UnicodeDecodeError, ValueError):
                continue

            parsed_file = parse_source_file(file["path"], content)
            chunks = chunk_parsed_file(parsed_file)

            file_data = {
                "path": file["path"],
                "language": parsed_file["language"],
                "sha": file["sha"],
                "size": file.get("size"),
            }

            save_repository_file(
                db,
                repository_id,
                file_data,
                chunks,
            )

            total_chunks += len(chunks)

        return total_chunks
