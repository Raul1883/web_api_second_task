from typing import Optional

from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

from sqlalchemy import Column, Integer, String, Boolean, func
from sqlalchemy.orm import mapped_column, Mapped

from app.models.db import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(String, default="")
    is_completed = Column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class TaskCreateDTO(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str | None = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    is_completed: Optional[bool] = None

    model_config = ConfigDict(extra="ignore")


class TaskDTO(BaseModel):
    id: int
    title: str
    description: str | None = None
    is_completed: bool

    model_config = ConfigDict(from_attributes=True)
