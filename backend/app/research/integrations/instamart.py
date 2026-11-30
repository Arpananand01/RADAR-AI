"""Scrapingdog Instamart placeholder integration (Cross-platform Intelligence · P2)."""

from __future__ import annotations

from typing import Optional

from app.research.integrations.base import build_placeholder_integration_result
from app.research.schemas import IntegrationResult, ResearchScope

# TODO: Set official Scrapingdog Instamart endpoint URL when provided.
ENDPOINT_URL: Optional[str] = None


def fetch_instamart_data(
    scope: ResearchScope,
    api_key: Optional[str] = None,
) -> IntegrationResult:
    """Placeholder for Scrapingdog Instamart API (Cross-platform Intelligence, P2).

    TODO:
    - Configure ENDPOINT_URL.
    - Map ResearchScope to official Scrapingdog Instamart parameters once provided.
    - Execute HTTP request using SCRAPINGDOG_API_KEY and return raw JSON payload.
    """
    return build_placeholder_integration_result(
        module="cross_platform_intelligence",
        source="scrapingdog_instamart",
        priority="P2",
        endpoint_url=ENDPOINT_URL,
        scope=scope,
        api_key=api_key,
    )
