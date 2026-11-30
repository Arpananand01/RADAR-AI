"""Shared helper and registry for Scrapingdog API placeholder integrations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional

from app.core.config import settings
from app.research.schemas import IntegrationResult, ResearchScope


def build_placeholder_integration_result(
    *,
    module: str,
    source: str,
    priority: Literal["P0", "P1", "P2"],
    endpoint_url: Optional[str],
    scope: ResearchScope,
    api_key: Optional[str] = None,
) -> IntegrationResult:
    """Return an honest placeholder response until endpoint specs are configured.

    Never fabricates API URLs, request parameters, or mock market data.
    """
    resolved_key = (
        api_key if api_key is not None else settings.scrapingdog_api_key
    ).strip()
    key_configured = bool(resolved_key)
    endpoint_configured = bool(endpoint_url)

    missing_parts: list[str] = []
    if not endpoint_configured:
        missing_parts.append("endpoint specification")
    if not key_configured:
        missing_parts.append("SCRAPINGDOG_API_KEY")

    missing_summary = " and ".join(missing_parts) if missing_parts else "client handler"
    return IntegrationResult(
        module=module,
        source=source,
        priority=priority,
        status="not_configured",
        is_placeholder=True,
        endpoint_configured=endpoint_configured,
        api_key_configured=key_configured,
        raw_data=None,
        message=(
            f"Placeholder for {source} ({module}) for '{scope.product_category}' "
            f"in '{scope.target_city}': awaiting {missing_summary}."
        ),
        error=None,
        fetched_at=datetime.now(timezone.utc).isoformat(),
    )
