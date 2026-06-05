from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    pgn: str = Field(min_length=1)
    pov: str = Field(pattern="^(white|black)$")
    level: str = Field(default="intermediate", pattern="^(beginner|intermediate|advanced)$")


class ReviewCreated(BaseModel):
    review_id: str
    status: str


class ReviewStatus(BaseModel):
    id: str
    status: str
    progress: int
    error: str | None = None


class BranchEvalRequest(BaseModel):
    fen: str
