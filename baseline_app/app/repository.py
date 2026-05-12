from copy import deepcopy
from typing import Optional

from baseline_app.app.models import Membership, Project, Ticket, TicketStatus, User


class Repository:
    def __init__(
        self,
        users: list[User],
        projects: list[Project],
        memberships: list[Membership],
        tickets: list[Ticket],
    ) -> None:
        self.users = {user.id: user for user in users}
        self.projects = {project.id: project for project in projects}
        self.memberships = memberships
        self.tickets = {ticket.id: ticket for ticket in tickets}

    def list_users(self) -> list[User]:
        return list(self.users.values())

    def list_projects(self) -> list[Project]:
        return list(self.projects.values())

    def project_exists(self, project_id: str) -> bool:
        return project_id in self.projects

    def user_exists(self, user_id: str) -> bool:
        return user_id in self.users

    def list_project_tickets(self, project_id: str) -> list[Ticket]:
        return [ticket for ticket in self.tickets.values() if ticket.project_id == project_id]

    def get_ticket(self, ticket_id: str) -> Optional[Ticket]:
        return self.tickets.get(ticket_id)

    def create_ticket(
        self,
        project_id: str,
        title: str,
        description: str,
        created_by: str,
    ) -> Ticket:
        ticket = Ticket(
            id=f"ticket-{len(self.tickets) + 1}",
            project_id=project_id,
            title=title,
            description=description,
            created_by=created_by,
        )
        self.tickets[ticket.id] = ticket
        return ticket

    def update_ticket_status(self, ticket_id: str, status: TicketStatus) -> Optional[Ticket]:
        ticket = self.tickets.get(ticket_id)
        if ticket is None:
            return None
        ticket.status = status
        return ticket


def create_seed_repository() -> Repository:
    return Repository(
        users=[
            User(id="user-1", name="Asha Rao", role="developer"),
            User(id="user-2", name="Mina Chen", role="manager"),
        ],
        projects=[
            Project(id="proj-alpha", name="Alpha Portal"),
            Project(id="proj-beta", name="Beta Workflow"),
        ],
        memberships=[
            Membership(project_id="proj-alpha", user_id="user-1", role="maintainer"),
            Membership(project_id="proj-beta", user_id="user-2", role="viewer"),
        ],
        tickets=[
            Ticket(
                id="ticket-1",
                project_id="proj-alpha",
                title="Fix login redirect",
                description="Redirect loop after session expiry.",
                created_by="user-1",
            ),
            Ticket(
                id="ticket-2",
                project_id="proj-alpha",
                title="Improve audit trail",
                description="Capture status transitions for regulated customers.",
                created_by="user-2",
            ),
            Ticket(
                id="ticket-3",
                project_id="proj-beta",
                title="Add onboarding checklist",
                description="Managers need a repeatable onboarding task list.",
                created_by="user-2",
            ),
        ],
    )


def clone_seed_repository() -> Repository:
    return deepcopy(create_seed_repository())
