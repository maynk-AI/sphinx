from typing import TypedDict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.code_chunk import CodeChunk
from app.models.repository_file import RepositoryFile

class RepositoryChunk(TypedDict):
    file_path: str
    chunk_index: int
    content: str
    node_types: list[str]
    has_errors: bool

def get_repository_chunks(
    db: Session,
    repository_id: UUID,
) -> list[RepositoryChunk]:

    statement = (
        select(CodeChunk, RepositoryFile.file_path)
        .join(
            RepositoryFile,
            CodeChunk.repository_file_id == RepositoryFile.id,
        )
        .where(
            RepositoryFile.repository_id == repository_id
        )
        .order_by(
            RepositoryFile.file_path,
            CodeChunk.chunk_index,
        )
    )

    results = db.execute(statement).all()

    return [
        {
            "file_path": file_path,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "node_types": chunk.node_types,
            "has_errors": chunk.has_errors,
        }
        for chunk, file_path in results
    ]