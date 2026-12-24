
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


Difficulty = Literal["easy", "hard"]

QuestionCategory = Literal[
    "project_specific",
    "technical_fundamentals",
    "code_reasoning",
    "debugging",
    "internship_readiness",
]


class RubricCriterion(BaseModel):
    criterion:str
    weight: float = Field(gt=0,le=10)

class InterviewQuestions(BaseModel):
    question: str
    difficulty: Difficulty
    category: QuestionCategory
    related_files: list[str] = Field(default_factory=list)
    rubric: list[RubricCriterion] = Field(min_length = 3 , max_length = 5)
    code_evidence: dict[str,str]


class GenerateQuestionsRequest(BaseModel):
    repository_id: UUID
    difficulty: Difficulty
    category: QuestionCategory

class FollowUpQuestionRequest(BaseModel):
    original_question: str
    candidate_answer: str
    evaluation_feedback: dict[str, object]
    difficulty: Difficulty
    category: QuestionCategory
    repository_context: str