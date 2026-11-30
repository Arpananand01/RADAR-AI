"""Version 1 opportunity endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_repository
from app.db.repository import ResearchRepository

router = APIRouter(prefix="/v1", tags=["opportunities"])


@router.get("/opportunities")
def list_opportunities(
    research_id: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    repository: ResearchRepository = Depends(get_repository),
) -> dict:
    """List persisted opportunities, optionally filtered by research_id."""
    items = repository.list_opportunities(
        research_id=research_id, limit=limit, skip=skip
    )
    return {
        "items": items,
        "count": len(items),
        "limit": limit,
        "skip": skip,
    }


@router.get("/opportunities/{opportunity_id}")
def get_opportunity_details(
    opportunity_id: str,
    repository: ResearchRepository = Depends(get_repository),
) -> dict:
    """Retrieve score breakdown and supporting evidence for a single opportunity."""
    opportunity = repository.get_opportunity(opportunity_id)
    if opportunity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Opportunity '{opportunity_id}' not found.",
        )
    return opportunity
