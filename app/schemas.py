from typing import Literal, Optional

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    mode: Literal["organization", "grc", "combined"] = "organization"


class AssessmentUpdate(BaseModel):
    status: Optional[
        Literal[
            "not_assessed",
            "implemented",
            "partial",
            "not_implemented",
            "not_applicable",
        ]
    ] = None
    owner: Optional[str] = Field(default=None, max_length=120)
    evidence_count: Optional[int] = Field(default=None, ge=0, le=999)
    notes: Optional[str] = Field(default=None, max_length=3000)


class PoamCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    control_ref: str = Field(default="", max_length=100)
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    owner: str = Field(default="", max_length=120)
    due_date: str = Field(default="", max_length=20)
    status: Literal[
        "open", "in_progress", "blocked", "closed", "accepted"
    ] = "open"
    description: str = Field(default="", max_length=4000)


class PoamUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    control_ref: Optional[str] = Field(default=None, max_length=100)
    severity: Optional[
        Literal["low", "medium", "high", "critical"]
    ] = None
    owner: Optional[str] = Field(default=None, max_length=120)
    due_date: Optional[str] = Field(default=None, max_length=20)
    status: Optional[
        Literal["open", "in_progress", "blocked", "closed", "accepted"]
    ] = None
    description: Optional[str] = Field(default=None, max_length=4000)
