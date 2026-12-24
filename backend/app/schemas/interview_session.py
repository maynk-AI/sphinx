from typing import Literal
from uuid import UUID

from pydantic import Field , BaseModel
from datetime import datetime

class InterviewSessionCreate(BaseModel):
    repository_id:UUID
    difficulty:Literal["easy","hard"]
    question_count:int = Field(default = 5, ge = 1, le = 20)

class InterviewSessionResponse(BaseModel):
    id:UUID
    repository_id:UUID
    status:str
    difficulty:str
    question_count:int
    overall_score: float | None
    started_at:datetime
    completed_at:datetime | None

    model_config = {"from_attributes":True}
