"""Automated verification suite for RADAR AI Phase 3 LLM report integration."""

from __future__ import annotations

import json
from typing import Any

from fastapi.testclient import TestClient

from app.api.dependencies import get_orchestrator, get_repository
from app.db.repository import utc_now_iso
from app.main import app
from app.research.llm_report import LLMConfig, REPORT_SECTIONS
from app.research.modules.base import run_research_module
from app.research.orchestrator import ResearchOrchestrator
from app.research.schemas import IntegrationResult, ResearchScope
from app.research.scoring import ScoringConfig
from tests.test_phase2_engine import InMemoryResearchRepository


def _build_sample_pipeline_steps():
    def demand_runner(scope: ResearchScope):
        return run_research_module(
            module="demand_analysis",
            source="scrapingdog_google_trends",
            priority="P0",
            fetcher=lambda _: IntegrationResult(
                module="demand_analysis",
                source="scrapingdog_google_trends",
                priority="P0",
                status="success",
                is_placeholder=False,
                endpoint_configured=True,
                api_key_configured=True,
                raw_data={
                    "interest_index": 76,
                    "items": [
                        {"term": scope.product_category, "value": 76},
                        {"term": f"{scope.product_category} {scope.target_city}", "value": 64},
                    ],
                },
                message="ok",
                fetched_at=utc_now_iso(),
            ),
            scope=scope,
        )

    def competitor_runner(scope: ResearchScope):
        return run_research_module(
            module="competitor_discovery",
            source="scrapingdog_google_search",
            priority="P0",
            fetcher=lambda _: IntegrationResult(
                module="competitor_discovery",
                source="scrapingdog_google_search",
                priority="P0",
                status="success",
                is_placeholder=False,
                endpoint_configured=True,
                api_key_configured=True,
                raw_data={
                    "items": [
                        {"title": "Local Roaster Co", "position": 1},
                        {"title": "City Brew Supply", "position": 2},
                    ]
                },
                message="ok",
                fetched_at=utc_now_iso(),
            ),
            scope=scope,
        )

    def product_runner(scope: ResearchScope):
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
                raw_data={
                    "items": [
                        {"name": "Cold Brew Pack", "price": 249},
                    ]
                },
                message="ok",
                fetched_at=utc_now_iso(),
            ),
            scope=scope,
        )

    return (
        ("demand_analysis", demand_runner),
        ("competitor_discovery", competitor_runner),
        ("product_intelligence", product_runner),
    )


def test_phase3_llm_report_generation_and_persistence() -> None:
    """Verify orchestrator sends grounded evidence to LLM and persists 8-section report."""
    repo = InMemoryResearchRepository()
    captured_prompts: list[dict[str, str]] = []

    def fake_llm_caller(system_prompt: str, user_prompt: str, config: LLMConfig) -> str:
        captured_prompts.append({"system": system_prompt, "user": user_prompt})
        return json.dumps(
            {
                "executive_summary": "Grounded analysis for Specialty Coffee in Bengaluru.",
                "sections": {
                    key: {
                        "summary": f"Evidence-backed summary for {title}.",
                        "key_points": [f"Verified point for {key}."],
                    }
                    for key, title in REPORT_SECTIONS
                },
            }
        )

    orchestrator = ResearchOrchestrator(
        repository=repo,
        pipeline_steps=_build_sample_pipeline_steps(),
        scoring_config=ScoringConfig(min_required_dimensions=2),
        llm_config=LLMConfig(provider="openai", api_key="test-key", model="gpt-4o-mini"),
        llm_caller=fake_llm_caller,
    )

    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_orchestrator] = lambda: orchestrator

    try:
        with TestClient(app) as client:
            start_resp = client.post(
                "/api/v1/research",
                json={
                    "product_category": "Specialty Coffee",
                    "target_city": "Bengaluru",
                    "target_audience": "Remote workers",
                },
            )
            assert start_resp.status_code == 202
            research_id = start_resp.json()["research_id"]

            results_resp = client.get(f"/api/v1/research/{research_id}/results")
            assert results_resp.status_code == 200
            results_data = results_resp.json()
            assert results_data["status"] == "completed"
            assert results_data["opportunity_scoring"]["status"] == "scored"
            report_id = results_data["report_id"]
            assert report_id is not None

            # Verify report retrieval by both report_id and research_id
            for identifier in (report_id, research_id):
                rep_resp = client.get(f"/api/v1/reports/{identifier}")
                assert rep_resp.status_code == 200
                rep = rep_resp.json()
                assert rep["status"] == "completed"
                assert rep["llm_generated"] is True
                assert rep["executive_summary"] == "Grounded analysis for Specialty Coffee in Bengaluru."
                assert set(rep["sections"].keys()) == {key for key, _ in REPORT_SECTIONS}
                assert rep["sections"]["demand_analysis"]["data_available"] is True
                assert rep["sections"]["customer_pain_points"]["data_available"] is False
                assert rep["sections"]["customer_pain_points"]["unavailable_reason"]

        assert len(captured_prompts) == 1
        assert "Local Roaster Co" in captured_prompts[0]["user"]
        assert "Cold Brew Pack" in captured_prompts[0]["user"]
    finally:
        app.dependency_overrides.clear()


def test_phase3_llm_failure_is_isolated_without_losing_research_data() -> None:
    """Verify LLM failure yields honest llm_failed report while preserving job results."""
    repo = InMemoryResearchRepository()

    def failing_llm_caller(_: str, __: str, ___: LLMConfig) -> str:
        raise RuntimeError("Simulated LLM timeout")

    orchestrator = ResearchOrchestrator(
        repository=repo,
        pipeline_steps=_build_sample_pipeline_steps(),
        scoring_config=ScoringConfig(min_required_dimensions=2),
        llm_config=LLMConfig(provider="openai", api_key="test-key", model="gpt-4o-mini"),
        llm_caller=failing_llm_caller,
    )

    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_orchestrator] = lambda: orchestrator

    try:
        with TestClient(app) as client:
            start_resp = client.post(
                "/api/v1/research",
                json={
                    "product_category": "Specialty Coffee",
                    "target_city": "Bengaluru",
                    "target_audience": "Remote workers",
                },
            )
            research_id = start_resp.json()["research_id"]

            job = client.get(f"/api/v1/research/{research_id}/results").json()
            assert job["status"] == "completed"
            assert job["opportunity_scoring"]["status"] == "scored"
            assert any(err["module"] == "llm_report" for err in job["errors"])

            rep = client.get(f"/api/v1/reports/{research_id}").json()
            assert rep["status"] == "llm_failed"
            assert rep["llm_generated"] is False
            assert "Simulated LLM timeout" in rep["error"]
            assert set(rep["sections"].keys()) == {key for key, _ in REPORT_SECTIONS}
    finally:
        app.dependency_overrides.clear()


def test_calibrated_scoring_rewards_high_demand_and_stockout_gaps() -> None:
    """Verify high-demand scale categories with real stockout/pain signals score moderate/high."""
    from app.research.scoring import calculate_opportunity_scores

    scoring, _ = calculate_opportunity_scores(
        research_id="res_scale_test",
        scope=ResearchScope(
            product_category="Protein Powder",
            target_city="Jaipur",
            target_audience="Gym goers",
        ),
        metrics={
            "demand_metrics": {"available": True, "interest_index": 82.0, "record_count": 10},
            "competition_metrics": {
                "available": True,
                "online_competitor_count": 12,
                "local_competitor_count": 18,
                "average_local_rating": 4.0,
            },
            "product_metrics": {
                "available": True,
                "primary_platform_product_count": 20,
                "cross_platform_product_count": 30,
                "out_of_stock_ratio": 0.25,
                "unique_brand_count": 5,
            },
            "customer_pain_metrics": {
                "available": True,
                "review_count": 18,
                "negative_sentiment_ratio": 0.30,
            },
        },
        created_at=utc_now_iso(),
    )
    assert scoring["status"] == "scored"
    assert scoring["overall_score"] >= 60.0
    assert scoring["tier"] in {"moderate", "high"}
