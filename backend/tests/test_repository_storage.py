import unittest
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.code_chunk import CodeChunk
from app.models.repository import Repository
from app.models.repository_file import RepositoryFile
from app.services import repository_storage


class RepositoryStorageTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.repository_id = uuid4()
        self.db.add(
            Repository(
                id=self.repository_id,
                user_id=uuid4(),
                installation_record_id=uuid4(),
                github_repo_id=1,
                name="sample",
                full_name="owner/sample",
                owner="owner",
                default_branch="main",
                is_private=False,
                html_url="https://github.com/owner/sample",
                sync_status="processing",
            )
        )
        self.files = {}
        for path in ("first.py", "second.py"):
            file = RepositoryFile(
                repository_id=self.repository_id,
                file_path=path,
                file_name=path,
                extension=".py",
                language="python",
                sha=f"old-{path}",
                size=8,
            )
            self.db.add(file)
            self.db.flush()
            self.db.add(
                CodeChunk(
                    repository_file_id=file.id,
                    chunk_index=0,
                    content=f"old contents for {path}",
                    node_types=["expression_statement"],
                    has_errors=False,
                )
            )
            self.files[path] = file
        self.db.commit()

    async def asyncTearDown(self):
        self.db.close()
        self.engine.dispose()

    async def test_failed_resync_rolls_back_all_file_updates(self):
        async def tree(*args, **kwargs):
            return {
                "truncated": False,
                "tree": [
                    {"type": "blob", "path": path, "sha": f"new-{path}", "size": 8}
                    for path in ("first.py", "second.py")
                ],
            }

        async def content(*args, **kwargs):
            path = args[3]
            if path == "second.py":
                raise RuntimeError("simulated file fetch failure")
            return "value = 2\n"

        with (
            patch.object(repository_storage, "get_repository_tree", tree),
            patch.object(repository_storage, "get_repository_file_content", content),
        ):
            with self.assertRaisesRegex(RuntimeError, "simulated file fetch failure"):
                await repository_storage.process_and_store_repository(
                    db=self.db,
                    repository_id=self.repository_id,
                    installation_id=1,
                    owner="owner",
                    repo="sample",
                    branch="main",
                    access_token="synthetic-token",
                )

        self.db.rollback()
        files = self.db.execute(
            select(RepositoryFile).where(RepositoryFile.repository_id == self.repository_id)
        ).scalars().all()
        self.assertEqual({file.file_path: file.sha for file in files}, {
            "first.py": "old-first.py",
            "second.py": "old-second.py",
        })
        chunks = self.db.execute(select(CodeChunk)).scalars().all()
        self.assertEqual(
            {chunk.content for chunk in chunks},
            {"old contents for first.py", "old contents for second.py"},
        )

    async def test_utf8_binary_content_is_not_stored(self):
        async def tree(*args, **kwargs):
            return {
                "truncated": False,
                "tree": [{"type": "blob", "path": "opaque.py", "sha": "binary", "size": 8}],
            }

        async def content(*args, **kwargs):
            return "\x00synthetic binary"

        with (
            patch.object(repository_storage, "get_repository_tree", tree),
            patch.object(repository_storage, "get_repository_file_content", content),
        ):
            total_chunks = await repository_storage.process_and_store_repository(
                db=self.db,
                repository_id=self.repository_id,
                installation_id=1,
                owner="owner",
                repo="sample",
                branch="main",
                access_token="synthetic-token",
            )

        self.db.commit()
        self.assertEqual(total_chunks, 0)
        self.assertIsNone(
            self.db.execute(
                select(RepositoryFile).where(RepositoryFile.file_path == "opaque.py")
            ).scalar_one_or_none()
        )

    async def test_embedded_credentials_are_not_stored(self):
        async def tree(*args, **kwargs):
            return {
                "truncated": False,
                "tree": [{"type": "blob", "path": "settings.py", "sha": "credential", "size": 40}],
            }

        async def content(*args, **kwargs):
            return "api_key = 'synthetic-secret-value-123'\n"

        with (
            patch.object(repository_storage, "get_repository_tree", tree),
            patch.object(repository_storage, "get_repository_file_content", content),
        ):
            total_chunks = await repository_storage.process_and_store_repository(
                db=self.db,
                repository_id=self.repository_id,
                installation_id=1,
                owner="owner",
                repo="sample",
                branch="main",
                access_token="synthetic-token",
            )

        self.db.commit()
        self.assertEqual(total_chunks, 0)
        self.assertIsNone(
            self.db.execute(
                select(RepositoryFile).where(RepositoryFile.file_path == "settings.py")
            ).scalar_one_or_none()
        )


if __name__ == "__main__":
    unittest.main()
