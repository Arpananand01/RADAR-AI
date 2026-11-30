"""Scrapingdog Google Trends placeholder integration (Demand Analysis · P0)."""

from __future__ import annotations

from typing import Optional

from app.research.integrations.base import build_placeholder_integration_result
from app.research.schemas import IntegrationResult, ResearchScope

# TODO: Set official Scrapingdog Google Trends endpoint URL when provided.
ENDPOINT_URL: Optional[str] = None


def fetch_google_trends_data(
    scope: ResearchScope,
    api_key: Optional[str] = None,
) -> IntegrationResult:
    """Placeholder for Scrapingdog Google Trends API (Demand Analysis, P0).

    TODO:
    - Configure ENDPOINT_URL.
    - Map ResearchScope (product_category, target_city, target_audience) to
      official Scrapingdog request parameters once provided.
    - Execute HTTP request using SCRAPINGDOG_API_KEY and return raw JSON payload.
    """
    return build_placeholder_integration_result(
        module="demand_analysis",
        source="scrapingdog_google_trends",
        priority="P0",
        endpoint_url=ENDPOINT_URL,
        scope=scope,
        api_key=api_key,
    )
