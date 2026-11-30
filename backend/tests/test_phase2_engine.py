"""Automated verification suite for RADAR AI Phase 2 backend and research engine."""

from __future__ import annotations

import copy
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi.testclient import TestClient

from app.api.dependencies import get_orchestrator, get_repository
from app.db.repository import DatabaseUnavailableError, utc_now_iso
from app.main import app
from app.research.integrations import (
    fetch_blinkit_search_data,
    fetch_google_maps_data,
    fetch_google_maps_reviews_data,
    fetch_google_search_data,
    fetch_google_trends_data,
    fetch_instamart_data,
)
from app.research.llm_report import LLMConfig
from app.research.modules.base import run_research_module
from app.research.normalizer import normalize_integration_result
from app.research.orchestrator import ResearchOrchestrator, build_initial_research_record
from app.research.schemas import IntegrationResult, ResearchScope
from app.research.scoring import ScoringConfig


class InMemoryResearchRepository:
    """In-memory test double mimicking ResearchRepository MongoDB operations."""

    def __init__(self) -> None:
        self.research_jobs: dict[str, dict[str, Any]] = {}
        self.opportunities: dict[str, dict[str, Any]] = {}
        self.reports: dict[str, dict[str, Any]] = {}

    def create_research_job(self, record: dict[str, Any]) -> dict[str, Any]:
        self.research_jobs[record["research_id"]] = copy.deepcopy(record)
        return copy.deepcopy(record)

    def update_research_job(
        self, research_id: str, updates: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        if research_id not in self.research_jobs:
            return None
        job = self.research_jobs[research_id]
        job.update(copy.deepcopy(updates))
        job["updated_at"] = utc_now_iso()
        return copy.deepcopy(job)

    def get_research_job(self, research_id: str) -> Optional[dict[str, Any]]:
        job = self.research_jobs.get(research_id)
        return copy.deepcopy(job) if job else None

    def list_research_history(
        self, limit: int = 20, skip: int = 0
    ) -> list[dict[str, Any]]:
        ordered = sorted(
            self.research_jobs.values(),
            key=lambda item: item["created_at"],
            reverse=True,
        )
        return [copy.deepcopy(item) for item in ordered[skip : skip + limit]]

    def save_opportunities(self, opportunities: list[dict[str, Any]]) -> None:
        for item in opportunities:
            self.opportunities[item["opportunity_id"]] = copy.deepcopy(item)

    def list_opportunities(
        self,
        research_id: Optional[str] = None,
        limit: int = 20,
        skip: int = 0,
    ) -> list[dict[str, Any]]:
        items = list(self.opportunities.values())
        if research_id:
            items = [i for i in items if i["research_id"] == research_id]
        items.sort(key=lambda i: i["created_at"], reverse=True)
        return [copy.deepcopy(i) for i in items[skip : skip + limit]]

    def get_opportunity(self, opportunity_id: str) -> Optional[dict[str, Any]]:
        item = self.opportunities.get(opportunity_id)
        return copy.deepcopy(item) if item else None

    def save_report(self, report: dict[str, Any]) -> dict[str, Any]:
        self.reports[report["research_id"]] = copy.deepcopy(report)
        return copy.deepcopy(report)

    def get_report(self, identifier: str) -> Optional[dict[str, Any]]:
        for report in self.reports.values():
            if report["report_id"] == identifier or report["research_id"] == identifier:
                return copy.deepcopy(report)
        return None


def test_registered_endpoints_match_phase2_spec() -> None:
    """Verify exact 8 Phase 2 endpoints exist with no duplicates or extras."""
    openapi_paths = app.openapi()["paths"]
    registered = {
        (path, method.upper())
        for path, operations in openapi_paths.items()
        for method in operations.keys()
    }

    expected = {
        ("/health", "GET"),
        ("/api/v1/research", "POST"),
        ("/api/v1/research/{research_id}", "GET"),
        ("/api/v1/research/{research_id}/results", "GET"),
        ("/api/v1/opportunities", "GET"),
        ("/api/v1/opportunities/{opportunity_id}", "GET"),
        ("/api/v1/reports/{report_id}", "GET"),
        ("/api/v1/history", "GET"),
    }
    assert registered == expected


def test_scrapingdog_placeholders_do_not_invent_data() -> None:
    """Ensure all 6 Scrapingdog placeholders stay unconfigured and return no mock data."""
    scope = ResearchScope(
        product_category="Specialty Coffee",
        target_city="Bengaluru",
        target_audience="Remote workers",
    )
    fetchers = [
        fetch_google_trends_data,
        fetch_google_search_data,
        fetch_blinkit_search_data,
        fetch_google_maps_data,
        fetch_google_maps_reviews_data,
        fetch_instamart_data,
    ]
    for fetcher in fetchers:
        result = fetcher(scope, api_key="")
        assert result.status == "not_configured"
        assert result.is_placeholder is True
        assert result.api_key_configured is False
        assert result.raw_data is None


def test_end_to_end_research_flow_with_placeholders() -> None:
    """Verify POST -> background execution -> status/results/opportunities/report/history."""
    repo = InMemoryResearchRepository()
    placeholder_steps = tuple(
        (
            name,
            lambda s, fn=fetcher: run_research_module(
                module=name,
                source=name,
                priority="P0",
                fetcher=lambda sc, f=fn: f(sc, api_key=""),
                scope=s,
            ),
        )
        for name, fetcher in (
            ("demand_analysis", fetch_google_trends_data),
            ("competitor_discovery", fetch_google_search_data),
            ("product_intelligence", fetch_blinkit_search_data),
            ("local_competition", fetch_google_maps_data),
            ("customer_pain_analysis", fetch_google_maps_reviews_data),
            ("cross_platform_intelligence", fetch_instamart_data),
        )
    )
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_orchestrator] = lambda: ResearchOrchestrator(
        repository=repo,
        pipeline_steps=placeholder_steps,
        llm_config=LLMConfig(api_key=""),
    )

    try:
        with TestClient(app) as client:
            start_resp = client.post(
                "/api/v1/research",
                json={
                    "product_category": "  Ergonomic Chairs  ",
                    "target_city": "Austin",
                    "target_audience": "Remote workers",
                },
            )
            assert start_resp.status_code == 202
            start_data = start_resp.json()
            research_id = start_data["research_id"]
            assert start_data["status"] == "pending"
            assert start_data["input"]["product_category"] == "Ergonomic Chairs"

            # Starlette TestClient runs BackgroundTasks before returning.
            status_resp = client.get(f"/api/v1/research/{research_id}")
            assert status_resp.status_code == 200
            status_data = status_resp.json()
            assert status_data["status"] == "completed"
            assert status_data["current_step"] == "completed"
            assert all(
                val == "not_configured"
                for val in status_data["modules_status"].values()
            )

            results_resp = client.get(f"/api/v1/research/{research_id}/results")
            assert results_resp.status_code == 200
            results_data = results_resp.json()
            assert results_data["opportunity_scoring"]["status"] == "insufficient_data"
            assert results_data["opportunity_scoring"]["overall_score"] is None
            assert (
                results_data["metrics"]["data_sufficiency"]["modules_with_data"] == 0
            )

            opp_resp = client.get("/api/v1/opportunities")
            assert opp_resp.status_code == 200
            assert opp_resp.json()["items"] == []

            report_resp = client.get(f"/api/v1/reports/{research_id}")
            assert report_resp.status_code == 200
            report_data = report_resp.json()
            assert report_data["llm_generated"] is False
            assert report_data["status"] in {
                "llm_not_configured",
                "llm_failed",
                "completed",
            }

            history_resp = client.get("/api/v1/history")
            assert history_resp.status_code == 200
            history_items = history_resp.json()["items"]
            assert len(history_items) == 1
            assert history_items[0]["research_id"] == research_id
    finally:
        app.dependency_overrides.clear()


def test_normalization_and_module_failure_isolation() -> None:
    """Verify sanitizer cleans non-finite floats and one crashing module won't abort."""
    bad_payload_result = IntegrationResult(
        module="demand_analysis",
        source="scrapingdog_google_trends",
        priority="P0",
        status="success",
        is_placeholder=False,
        endpoint_configured=True,
        api_key_configured=True,
        raw_data={"interest_index": 74.5, "noise": float("nan"), "label": "  coffee  "},
        message="ok",
        fetched_at=datetime.now(timezone.utc).isoformat(),
    )
    normalized = normalize_integration_result(bad_payload_result)
    assert normalized.data_available is True
    assert normalized.normalized_data is not None
    assert normalized.normalized_data["payload"]["label"] == "coffee"
    assert "noise" not in normalized.normalized_data["payload"]
    assert len(normalized.validation_warnings) == 1

    repo = InMemoryResearchRepository()
    scope = ResearchScope(
        product_category="Cold Brew",
        target_city="Jaipur",
        target_audience="Students",
    )
    research_id = "res_partial_failure"
    repo.create_research_job(build_initial_research_record(research_id, scope))

    def ok_demand(s: ResearchScope):
        return normalize_integration_result(
            IntegrationResult(
                module="demand_analysis",
                source="scrapingdog_google_trends",
                priority="P0",
                status="success",
                is_placeholder=False,
                endpoint_configured=True,
                api_key_configured=True,
                raw_data={"interest_index": 80, "items": [{"term": "cold brew"}]},
                message="ok",
                fetched_at=utc_now_iso(),
            )
        )

    def crashing_competitor(s: ResearchScope):
        raise RuntimeError("Upstream timeout")

    def ok_products(s: ResearchScope):
        return run_research_module(
            module="product_intelligence",
            source="scrapingdog_blinkit_search",
            priority="P0",
            fetcher=lambda _: IntegrationResult(
                module="product_intelligence",
                source="scrapingdog_blinkit_search",
                priority="P0",
                status="success",
                is_placeholder=False,
                endpoint_configured=True,
                api_key_configured=True,
                raw_data={"items": [{"sku": "1"}, {"sku": "2"}]},
                message="ok",
                fetched_at=utc_now_iso(),
            ),
            scope=s,
        )

    orchestrator = ResearchOrchestrator(
        repository=repo,
        pipeline_steps=(
            ("demand_analysis", ok_demand),
            ("competitor_discovery", crashing_competitor),
            ("product_intelligence", ok_products),
        ),
        scoring_config=ScoringConfig(min_required_dimensions=2),
    )
    final_job = orchestrator.run_research(research_id)
    assert final_job is not None
    assert final_job["status"] == "completed"
    assert final_job["modules_status"]["competitor_discovery"] == "failed"
    assert len(final_job["errors"]) == 1
    assert final_job["opportunity_scoring"]["status"] == "scored"
    assert final_job["opportunity_scoring"]["overall_score"] is not None
    assert len(final_job["opportunity_ids"]) == 1

    opp_id = final_job["opportunity_ids"][0]
    persisted_opp = repo.get_opportunity(opp_id)
    assert persisted_opp is not None
    assert persisted_opp["overall_score"] == final_job["opportunity_scoring"]["overall_score"]


def test_validation_404_and_db_unavailable_handling() -> None:
    """Verify input validation, 404 responses, and 503 when MongoDB is unavailable."""
    repo = InMemoryResearchRepository()
    app.dependency_overrides[get_repository] = lambda: repo

    try:
        with TestClient(app) as client:
            invalid_resp = client.post(
                "/api/v1/research",
                json={
                    "product_category": "   ",
                    "target_city": "Austin",
                    "target_audience": "Developers",
                },
            )
            assert invalid_resp.status_code == 422

            assert client.get("/api/v1/research/missing").status_code == 404
            assert client.get("/api/v1/research/missing/results").status_code == 404
            assert client.get("/api/v1/opportunities/missing").status_code == 404
            assert client.get("/api/v1/reports/missing").status_code == 404

        class FailingRepo(InMemoryResearchRepository):
            def list_research_history(self, limit: int = 20, skip: int = 0):
                raise DatabaseUnavailableError("Simulated MongoDB outage")

        app.dependency_overrides[get_repository] = lambda: FailingRepo()
        with TestClient(app) as client:
            resp = client.get("/api/v1/history")
            assert resp.status_code == 503
    finally:
        app.dependency_overrides.clear()
