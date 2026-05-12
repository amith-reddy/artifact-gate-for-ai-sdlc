from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal

TicketStatus = Literal["open", "in_progress", "done"]


@dataclass(frozen=True)
class User:
    id: str
    name: str
    role: str


@dataclass(frozen=True)
class Project:
    id: str
    name: str


@dataclass(frozen=True)
class Membership:
    project_id: str
    user_id: str
    role: str


@dataclass
class Comment:
    id: str
    ticket_id: str
    body: str
    created_by: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class AuditEvent:
    id: str
    ticket_id: str
    action: str
    actor: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Ticket:
    id: str
    project_id: str
    title: str
    description: str
    created_by: str
    status: TicketStatus = "open"
    comments: list[Comment] = field(default_factory=list)
