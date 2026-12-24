from datetime import datetime
from uuid import UUID
from typing import Literal

from pydantic import BaseModel, Field


class CriterionResult(BaseModel):
    criterion: str
    weight: float
    level: Literal["met", "partial", "missed"]
    evidence: str
    feedback: str


class InterviewEvaluationResponse(BaseModel):
    id: UUID
    answer_id: UUID
    score: int | None
    criteria_results: list[CriterionResult] | None
    feedback: dict | None
    status: Literal["pending", "completed", "failed"]
    error_message: str | None
    created_at: datetime
    evaluated_at: datetime | None

    model_config = {"from_attributes": True}

class InterviewEvaluationGenerated(BaseModel):
    criteria_results: list[CriterionResult] = Field(min_length=3, max_length=5)
    feedback: dict