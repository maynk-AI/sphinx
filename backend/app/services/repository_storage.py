import httpx
import os
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.code_chunk import CodeChunk
from app.models.repository_file import RepositoryFile
from app.services.code_chunker import chunk_parsed_file
from app.services.code_parser import parse_source_file
from app.services.file_filter import contains_credentials, filter_repository_files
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
    access_token: str | None = None,
) -> int:

    if access_token is None:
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
            select(RepositoryFile.id, RepositoryFile.file_path, RepositoryFile.sha).where(
                RepositoryFile.repository_id == repository_id
            )
        ).all()
        stored_snapshot = [(row.id, row.file_path) for row in stored_files]
        stored_shas = {row.file_path: row.sha for row in stored_files}
        stored_ids = {row.file_path: row.id for row in stored_files}
        chunk_counts = dict(db.execute(
            select(CodeChunk.repository_file_id, func.count())
            .join(RepositoryFile, CodeChunk.repository_file_id == RepositoryFile.id)
            .where(RepositoryFile.repository_id == repository_id)
            .group_by(CodeChunk.repository_file_id)
        ).all())

        total_chunks = 0

        for file in filtered_files:

            existing_file_id = stored_ids.get(file["path"])

            if existing_file_id is not None and stored_shas[file["path"]] == file["sha"]:
                total_chunks += chunk_counts.get(existing_file_id, 0)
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
                    expected_sha=file["sha"],
                )
                if "\x00" in content or contains_credentials(content):
                    raise ValueError("Unsupported binary or sensitive file")
            except (UnicodeDecodeError, ValueError):
                if existing_file_id is not None:
                    db.execute(
                        delete(CodeChunk).where(
                            CodeChunk.repository_file_id == existing_file_id
                        )
                    )
                    db.execute(
                        delete(RepositoryFile).where(RepositoryFile.id == existing_file_id)
                    )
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

        obsolete_ids = [
            stored_file_id
            for stored_file_id, stored_file_path in stored_snapshot
            if stored_file_path not in current_paths
        ]
        if obsolete_ids:
            for offset in range(0, len(obsolete_ids), 1000):
                file_ids = obsolete_ids[offset:offset + 1000]
                db.execute(
                    delete(CodeChunk).where(
                        CodeChunk.repository_file_id.in_(file_ids)
                    )
                )
                db.execute(
                    delete(RepositoryFile).where(RepositoryFile.id.in_(file_ids))
                )

        return total_chunks
