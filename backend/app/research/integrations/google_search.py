"""Scrapingdog Google Search placeholder integration (Competitor Discovery · P0)."""

from __future__ import annotations

from typing import Optional

from app.research.integrations.base import build_placeholder_integration_result
from app.research.schemas import IntegrationResult, ResearchScope

# TODO: Set official Scrapingdog Google Search endpoint URL when provided.
ENDPOINT_URL: Optional[str] = None


def fetch_google_search_data(
    scope: ResearchScope,
    api_key: Optional[str] = None,
) -> IntegrationResult:
    """Placeholder for Scrapingdog Google Search API (Competitor Discovery, P0).

    TODO:
    - Configure ENDPOINT_URL.
    - Map ResearchScope to official Scrapingdog search parameters once provided.
    - Execute HTTP request using SCRAPINGDOG_API_KEY and return raw JSON payload.
    """
    return build_placeholder_integration_result(
        module="competitor_discovery",
        source="scrapingdog_google_search",
        priority="P0",
        endpoint_url=ENDPOINT_URL,
        scope=scope,
        api_key=api_key,
    )
