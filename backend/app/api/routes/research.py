"""Phase 1 placeholder research routes for frontend-backend communication."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/research", tags=["research"])


class ResearchRequest(BaseModel):
    """Input payload matching the Phase 1 research form."""

    product_category: str = Field(..., min_length=1, max_length=120)
    target_city: str = Field(..., min_length=1, max_length=120)
    target_audience: str = Field(..., min_length=1, max_length=180)


@router.post("/start")
def start_research_placeholder(payload: ResearchRequest) -> dict:
    """Acknowledge a research request without running market analysis yet."""
    return {
        "status": "phase_1_stub",
        "message": (
            "Backend connection verified. Market analysis pipeline "
            "(Research Orchestrator, Scrapingdog, and LLM) will be enabled in a future phase."
        ),
        "input": payload.model_dump(),
    }


@router.get("/history")
def get_research_history() -> dict:
    """Return an empty history list until research persistence is implemented."""
    return {
        "items": [],
        "message": "No research has been conducted yet.",
    }
