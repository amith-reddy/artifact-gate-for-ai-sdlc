from typing import Annotated, Optional

from fastapi import Depends, FastAPI, HTTPException, status

from baseline_app.app.repository import Repository, clone_seed_repository
from baseline_app.app.schemas import (
    ProjectResponse,
    TicketCreate,
    TicketResponse,
    TicketStatusUpdate,
    UserResponse,
)


def create_app(repository: Optional[Repository] = None) -> FastAPI:
    app = FastAPI(title="Baseline Issue Tracker")
    repo = repository or clone_seed_repository()

    def get_repo() -> Repository:
        return repo

    Store = Annotated[Repository, Depends(get_repo)]

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/users", response_model=list[UserResponse])
    def list_users(store: Store) -> list:
        return store.list_users()

    @app.get("/projects", response_model=list[ProjectResponse])
    def list_projects(store: Store) -> list:
        return store.list_projects()

    @app.get("/projects/{project_id}/tickets", response_model=list[TicketResponse])
    def list_project_tickets(project_id: str, store: Store) -> list:
        if not store.project_exists(project_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        return store.list_project_tickets(project_id)

    @app.get("/tickets/{ticket_id}", response_model=TicketResponse)
    def get_ticket(ticket_id: str, store: Store):
        ticket = store.get_ticket(ticket_id)
        if ticket is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
        return ticket

    @app.post("/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
    def create_ticket(payload: TicketCreate, store: Store):
        if not store.project_exists(payload.project_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if not store.user_exists(payload.created_by):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return store.create_ticket(
            project_id=payload.project_id,
            title=payload.title,
            description=payload.description,
            created_by=payload.created_by,
        )

    @app.patch("/tickets/{ticket_id}/status", response_model=TicketResponse)
    def update_ticket_status(
        ticket_id: str,
        payload: TicketStatusUpdate,
        store: Store,
    ):
        ticket = store.update_ticket_status(ticket_id, payload.status)
        if ticket is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
        return ticket

    return app


app = create_app()
