"""Scrapingdog Google Maps Reviews placeholder integration (Customer Pain Analysis · P1)."""

from __future__ import annotations

from typing import Optional

from app.research.integrations.base import build_placeholder_integration_result
from app.research.schemas import IntegrationResult, ResearchScope

# TODO: Set official Scrapingdog Google Maps Reviews endpoint URL when provided.
ENDPOINT_URL: Optional[str] = None


def fetch_google_maps_reviews_data(
    scope: ResearchScope,
    api_key: Optional[str] = None,
) -> IntegrationResult:
    """Placeholder for Scrapingdog Google Maps Reviews API (Customer Pain Analysis, P1).

    TODO:
    - Configure ENDPOINT_URL.
    - Map ResearchScope / place identifiers to official Scrapingdog parameters once provided.
    - Execute HTTP request using SCRAPINGDOG_API_KEY and return raw JSON payload.
    """
    return build_placeholder_integration_result(
        module="customer_pain_analysis",
        source="scrapingdog_google_maps_reviews",
        priority="P1",
        endpoint_url=ENDPOINT_URL,
        scope=scope,
        api_key=api_key,
    )
