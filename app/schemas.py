from pydantic import BaseModel, Field


class AddTextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


class AddTextResponse(BaseModel):
    id: int
    text: str


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=200)
    limit: int = Field(20, ge=1, le=100)


class SearchHit(BaseModel):
    id: int
    text: str


class SearchResponse(BaseModel):
    hits: list[SearchHit]
