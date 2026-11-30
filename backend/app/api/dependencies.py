"""FastAPI dependency providers for repository and orchestrator instances."""

from fastapi import Depends

from app.db.repository import ResearchRepository
from app.research.orchestrator import ResearchOrchestrator


def get_repository() -> ResearchRepository:
    """Provide the MongoDB-backed research repository."""
    return ResearchRepository()


def get_orchestrator(
    repository: ResearchRepository = Depends(get_repository),
) -> ResearchOrchestrator:
    """Provide a ResearchOrchestrator wired to the active repository."""
    return ResearchOrchestrator(repository=repository)
