"""Research Orchestrator coordinating RADAR AI data collection, scoring, and storage."""

from __future__ import annotations

from typing import Callable, Optional
from uuid import uuid4

from app.db.repository import ResearchRepository, utc_now_iso
from app.research.metrics import calculate_market_metrics
from app.research.modules import (
    run_competitor_discovery,
    run_cross_platform_intelligence,
    run_customer_pain_analysis,
    run_demand_analysis,
    run_local_competition,
    run_product_intelligence,
)
from app.research.normalizer import normalize_all_modules
from app.research.schemas import ModuleResult, ModuleStatus, ResearchScope, ResearchStatus
from app.research.scoring import ScoringConfig, calculate_opportunity_scores

ModuleRunner = Callable[[ResearchScope], ModuleResult]

DEFAULT_PIPELINE_STEPS: tuple[tuple[str, ModuleRunner], ...] = (
    ("demand_analysis", run_demand_analysis),
    ("competitor_discovery", run_competitor_discovery),
    ("product_intelligence", run_product_intelligence),
    ("local_competition", run_local_competition),
    ("customer_pain_analysis", run_customer_pain_analysis),
    ("cross_platform_intelligence", run_cross_platform_intelligence),
)


def build_initial_research_record(
    research_id: str,
    scope: ResearchScope,
) -> dict:
    """Construct the initial pending MongoDB document for a new research job."""
    now = utc_now_iso()
    return {
        "research_id": research_id,
        "input": scope.model_dump(),
        "status": ResearchStatus.PENDING.value,
        "current_step": "queued",
        "modules_status": {
            name: ModuleStatus.PENDING.value for name, _ in DEFAULT_PIPELINE_STEPS
        },
        "raw_data": {},
        "normalized_data": {},
        "metrics": {},
        "opportunity_scoring": None,
        "opportunity_ids": [],
        "report_id": None,
        "errors": [],
        "created_at": now,
        "updated_at": now,
        "started_at": None,
        "completed_at": None,
    }


class ResearchOrchestrator:
    """Coordinates modular Scrapingdog collectors, normalization, scoring, and storage."""

    def __init__(
        self,
        repository: Optional[ResearchRepository] = None,
        pipeline_steps: Optional[tuple[tuple[str, ModuleRunner], ...]] = None,
        scoring_config: Optional[ScoringConfig] = None,
    ) -> None:
        self._repository = repository or ResearchRepository()
        self._pipeline_steps = pipeline_steps or DEFAULT_PIPELINE_STEPS
        self._scoring_config = scoring_config

    def run_research(self, research_id: str) -> Optional[dict]:
        """Execute the full Phase 2 research workflow for an existing research_id."""
        job = self._repository.get_research_job(research_id)
        if job is None:
            return None

        scope = ResearchScope(**job["input"])
        started_at = utc_now_iso()
        modules_status = dict(job.get("modules_status", {}))
        errors: list[dict[str, str]] = list(job.get("errors", []))

        self._repository.update_research_job(
            research_id,
            {
                "status": ResearchStatus.PROCESSING.value,
                "current_step": "initializing",
                "started_at": started_at,
            },
        )

        try:
            module_results: dict[str, ModuleResult] = {}
            raw_data: dict[str, dict] = {}

            # Steps 1-6: Execute each research module sequentially with failure isolation.
            for module_name, runner in self._pipeline_steps:
                modules_status[module_name] = ModuleStatus.PROCESSING.value
                self._repository.update_research_job(
                    research_id,
                    {
                        "current_step": module_name,
                        "modules_status": modules_status,
                    },
                )

                try:
                    result = runner(scope)
                except Exception as exc:  # noqa: BLE001 - isolate module crash
                    result = ModuleResult(
                        module=module_name,
                        source=module_name,
                        priority="P1",
                        status=ModuleStatus.FAILED,
                        data_available=False,
                        record_count=0,
                        raw_data=None,
                        normalized_data=None,
                        validation_warnings=[],
                        message=f"{module_name} crashed unexpectedly.",
                        error=str(exc),
                        fetched_at=utc_now_iso(),
                    )

                module_results[module_name] = result
                modules_status[module_name] = result.status.value
                raw_data[module_name] = {
                    "source": result.source,
                    "priority": result.priority,
                    "status": result.status.value,
                    "message": result.message,
                    "error": result.error,
                    "fetched_at": result.fetched_at,
                    "payload": result.raw_data,
                }
                if result.error:
                    errors.append({"module": module_name, "error": result.error})

            # Step 7: Normalize & validate collected responses.
            self._repository.update_research_job(
                research_id,
                {"current_step": "normalizing_data", "modules_status": modules_status},
            )
            normalized_summary = normalize_all_modules(module_results)

            # Step 8: Calculate market metrics.
            self._repository.update_research_job(
                research_id,
                {"current_step": "calculating_metrics"},
            )
            metrics = calculate_market_metrics(module_results)

            # Step 9: Calculate explainable opportunity scores.
            self._repository.update_research_job(
                research_id,
                {"current_step": "scoring_opportunities"},
            )
            completed_at = utc_now_iso()
            scoring_summary, opportunity_records = calculate_opportunity_scores(
                research_id=research_id,
                scope=scope,
                metrics=metrics,
                config=self._scoring_config,
                created_at=completed_at,
            )

            # Step 10: Persist opportunities, Phase 2 report metadata, and final job results.
            self._repository.save_opportunities(opportunity_records)
            opportunity_ids = [item["opportunity_id"] for item in opportunity_records]

            report_id = uuid4().hex
            report_doc = {
                "report_id": report_id,
                "research_id": research_id,
                "status": "pending_llm_phase_3",
                "llm_generated": False,
                "input": scope.model_dump(),
                "summary": None,
                "message": (
                    "Structured research data and metrics are stored. "
                    "LLM report synthesis will be implemented in Phase 3."
                ),
                "data_sufficiency": metrics.get("data_sufficiency", {}),
                "opportunity_scoring_status": scoring_summary.get("status"),
                "opportunity_ids": opportunity_ids,
                "created_at": completed_at,
                "updated_at": completed_at,
            }
            self._repository.save_report(report_doc)

            return self._repository.update_research_job(
                research_id,
                {
                    "status": ResearchStatus.COMPLETED.value,
                    "current_step": "completed",
                    "modules_status": modules_status,
                    "raw_data": raw_data,
                    "normalized_data": normalized_summary,
                    "metrics": metrics,
                    "opportunity_scoring": scoring_summary,
                    "opportunity_ids": opportunity_ids,
                    "report_id": report_id,
                    "errors": errors,
                    "completed_at": completed_at,
                },
            )
        except Exception as exc:  # noqa: BLE001 - ensure terminal failed state
            errors.append({"module": "orchestrator", "error": str(exc)})
            return self._repository.update_research_job(
                research_id,
                {
                    "status": ResearchStatus.FAILED.value,
                    "current_step": "failed",
                    "modules_status": modules_status,
                    "errors": errors,
                    "completed_at": utc_now_iso(),
                },
            )
