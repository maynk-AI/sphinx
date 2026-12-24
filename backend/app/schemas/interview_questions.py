from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

QuestionStatus = Literal["pending", "answered", "evaluated"]

class InterviewQuestionResponse(BaseModel):
    id: UUID
    session_id: UUID
    parent_question_id: UUID | None
    position: int
    question: str
    difficulty: Literal["easy", "hard"]
    category: Literal[
        "project_specific",
        "technical_fundamentals",
        "code_reasoning",
        "debugging",
        "internship_readiness",
    ]
    related_files: list[str]
    status: QuestionStatus
    created_at: datetime


    model_config = {"from_attributes": True}