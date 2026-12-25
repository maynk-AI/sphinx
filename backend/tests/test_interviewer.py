
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.schemas.interview import InterviewQuestions
from app.services import interviewer


class FakeResult:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value


class FakeDatabase:
    def __init__(self):
        self.committed = False

    def execute(self, statement):
        return FakeResult(SimpleNamespace(sync_status="completed"))

    def commit(self):
        self.committed = True


def make_question(
    related_files=None,
    code_evidence=None,
):
    return InterviewQuestions(
        question="Explain how authentication works in this project.",
        difficulty="easy",
        category="project_specific",
        related_files=related_files or ["app/auth.py"],
        rubric=[
            {"criterion": "Understanding", "weight": 4},
            {"criterion": "Technical accuracy", "weight": 3},
            {"criterion": "Clarity", "weight": 3},
        ],
        code_evidence=code_evidence or {
            "app/auth.py": "def authenticate(): pass"
        },
    )


class InterviewerFileReferenceTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.database = FakeDatabase()
        self.repository_id = "00000000-0000-0000-0000-000000000001"

    def patched_dependencies(self, ai_mock):
        return (
            patch.object(
                interviewer,
                "get_repository_chunks",
                return_value=[
                    {
                        "file_path": "app/auth.py",
                        "chunk_index": 0,
                        "content": "def authenticate(): pass",
                        "node_types": [],
                        "has_errors": False,
                    }
                ],
            ),
            patch.object(
                interviewer,
                "select_relevant_chunks",
                side_effect=lambda chunks, category: chunks,
            ),
            patch.object(
                interviewer,
                "generate_validated_completion",
                ai_mock,
            ),
        )

    async def test_valid_file_references_do_not_retry(self):
        ai_mock = AsyncMock(return_value=make_question())

        patches = self.patched_dependencies(ai_mock)

        with patches[0], patches[1], patches[2]:
            result = await interviewer.generate_interview_question(
                difficulty="easy",
                category="project_specific",
                db=self.database,
                repository_id=self.repository_id,
            )

        self.assertEqual(result.related_files, ["app/auth.py"])
        ai_mock.assert_awaited_once()
        self.assertTrue(self.database.committed)

    async def test_unknown_file_reference_retries_once(self):
        ai_mock = AsyncMock(
            side_effect=[
                make_question(
                    related_files=["unknown/file.py"],
                ),
                make_question(),
            ]
        )

        patches = self.patched_dependencies(ai_mock)

        with patches[0], patches[1], patches[2]:
            result = await interviewer.generate_interview_question(
                difficulty="easy",
                category="project_specific",
                db=self.database,
                repository_id=self.repository_id,
            )

        self.assertEqual(result.related_files, ["app/auth.py"])
        self.assertEqual(ai_mock.await_count, 2)

        retry_messages = ai_mock.await_args_list[1].args[0]

        self.assertIn(
            "Invalid related_files",
            retry_messages[-1]["content"],
        )

    async def test_unknown_file_reference_after_retry_raises_error(self):
        ai_mock = AsyncMock(
            side_effect=[
                make_question(
                    related_files=["unknown/first.py"],
                ),
                make_question(
                    related_files=["unknown/second.py"],
                ),
            ]
        )

        patches = self.patched_dependencies(ai_mock)

        with patches[0], patches[1], patches[2]:
            with self.assertRaisesRegex(
                ValueError,
                "AI returned unknown related files after retry",
            ):
                await interviewer.generate_interview_question(
                    difficulty="easy",
                    category="project_specific",
                    db=self.database,
                    repository_id=self.repository_id,
                )

        self.assertEqual(ai_mock.await_count, 2)


if __name__ == "__main__":
    unittest.main()
