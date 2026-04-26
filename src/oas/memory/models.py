from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field


class Interaction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(index=True)
    role: str  # user or assistant
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)


class Fact(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    content: str
    source_interaction_id: Optional[int] = Field(
        default=None, foreign_key="interaction.id"
    )
    confidence: float = Field(default=1.0)
    timestamp: datetime = Field(default_factory=datetime.now)


class Lesson(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    content: str
    outcome: str  # success, failure, neutral
    timestamp: datetime = Field(default_factory=datetime.now)
