from pydantic import BaseModel

from app.schemas.interview_answer import InterviewAnswerResponse
from app.schemas.interview_evaluation import InterviewEvaluationResponse
from app.schemas.interview_questions import InterviewQuestionResponse
from app.schemas.interview_session import InterviewSessionResponse


class InterviewQuestionResult(BaseModel):
    question: InterviewQuestionResponse
    answer: InterviewAnswerResponse | None
    evaluation: InterviewEvaluationResponse | None

class InterviewResultResponse(BaseModel):
    session: InterviewSessionResponse
    questions: list[InterviewQuestionResult]

class InterviewHistoryResponse(BaseModel):
    sessions: list[InterviewSessionResponse]