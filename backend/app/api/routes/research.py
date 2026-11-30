"""Version 1 research and history API endpoints."""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status

from app.api.dependencies import get_orchestrator, get_repository
from app.db.repository import ResearchRepository
from app.research.orchestrator import ResearchOrchestrator, build_initial_research_record
from app.research.schemas import ResearchScope

router = APIRouter(prefix="/v1", tags=["research"])


@router.post("/research", status_code=status.HTTP_202_ACCEPTED)
def start_research(
    payload: ResearchScope,
    background_tasks: BackgroundTasks,
    repository: ResearchRepository = Depends(get_repository),
    orchestrator: ResearchOrchestrator = Depends(get_orchestrator),
) -> dict:
    """Validate inputs, persist initial research job, and schedule background execution."""
    research_id = uuid4().hex
    initial_record = build_initial_research_record(research_id=research_id, scope=payload)
    repository.create_research_job(initial_record)

    background_tasks.add_task(orchestrator.run_research, research_id)

    return {
        "research_id": research_id,
        "status": initial_record["status"],
        "input": initial_record["input"],
        "created_at": initial_record["created_at"],
        "message": "Research investigation accepted and scheduled in background.",
    }


@router.get("/research/{research_id}")
def get_research_status(
    research_id: str,
    repository: ResearchRepository = Depends(get_repository),
) -> dict:
    """Return current status, step progress, and timestamps for a research job."""
    job = repository.get_research_job(research_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research '{research_id}' not found.",
        )

    return {
        "research_id": job["research_id"],
        "status": job["status"],
        "current_step": job.get("current_step"),
        "modules_status": job.get("modules_status", {}),
        "input": job["input"],
        "opportunity_ids": job.get("opportunity_ids", []),
        "report_id": job.get("report_id"),
        "errors": job.get("errors", []),
        "created_at": job.get("created_at"),
        "updated_at": job.get("updated_at"),
        "started_at": job.get("started_at"),
        "completed_at": job.get("completed_at"),
    }


@router.get("/research/{research_id}/results")
def get_research_results(
    research_id: str,
    repository: ResearchRepository = Depends(get_repository),
) -> dict:
    """Retrieve complete collected, normalized, metric, and scoring results."""
    job = repository.get_research_job(research_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research '{research_id}' not found.",
        )

    return job


@router.get("/history")
def get_research_history(
    limit: int = Query(default=20, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    repository: ResearchRepository = Depends(get_repository),
) -> dict:
    """List past and active research investigations ordered newest first."""
    items = repository.list_research_history(limit=limit, skip=skip)
    formatted = [
        {
            "research_id": item["research_id"],
            "product_category": item["input"]["product_category"],
            "target_city": item["input"]["target_city"],
            "target_audience": item["input"]["target_audience"],
            "status": item["status"],
            "current_step": item.get("current_step"),
            "opportunity_count": len(item.get("opportunity_ids", [])),
            "report_id": item.get("report_id"),
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
            "completed_at": item.get("completed_at"),
        }
        for item in items
    ]
    return {
        "items": formatted,
        "count": len(formatted),
        "limit": limit,
        "skip": skip,
    }
