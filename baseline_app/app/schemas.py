from typing import Literal

from pydantic import BaseModel, Field

TicketStatus = Literal["open", "in_progress", "done"]


class UserResponse(BaseModel):
    id: str
    name: str
    role: str


class ProjectResponse(BaseModel):
    id: str
    name: str


class TicketCreate(BaseModel):
    project_id: str
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    created_by: str = Field(min_length=1)


class TicketStatusUpdate(BaseModel):
    status: TicketStatus


class TicketResponse(BaseModel):
    id: str
    project_id: str
    title: str
    description: str
    created_by: str
    status: TicketStatus
