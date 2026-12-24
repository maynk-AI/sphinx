import unittest
from unittest.mock import patch
from uuid import uuid4

from app.api.routes import interviews


class GenerationPanic(BaseException):
    pass


class FakeResult:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value


class FakeSession:
    def __init__(self):
        self.status = "generating"


class FakeDatabase:
    def __init__(self, session):
        self.session = session
        self.rolled_back = False
        self.committed = False
        self.closed = False

    def execute(self, statement):
        return FakeResult(self.session)

    def rollback(self):
        self.rolled_back = True

    def commit(self):
        self.committed = True

    def close(self):
        self.closed = True


class InterviewGenerationTests(unittest.TestCase):
    def test_base_exception_marks_session_failed(self):
        session = FakeSession()
        database = FakeDatabase(session)

        async def fail_generation(*args, **kwargs):
            raise GenerationPanic("synthetic generation failure")

        with (
            patch.object(interviews, "SessionLocal", return_value=database),
            patch.object(interviews, "generate_session_questions", fail_generation),
            self.assertLogs(interviews.logger, level="ERROR"),
        ):
            interviews.run_session_question_generation(uuid4())

        self.assertTrue(database.rolled_back)
        self.assertTrue(database.committed)
        self.assertTrue(database.closed)
        self.assertEqual(session.status, "generation_failed")


if __name__ == "__main__":
    unittest.main()
