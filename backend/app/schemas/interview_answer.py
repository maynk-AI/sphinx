from uuid import UUID

from datetime import datetime

from pydantic import Field , BaseModel

class InterviewAnswerCreate(BaseModel):
    content : str = Field(min_length = 1, max_length = 15000)

class InterviewAnswerResponse(BaseModel):
    id:UUID
    question_id:UUID
    content:str
    submitted_at:datetime

    model_config = {"from_attributes":True}