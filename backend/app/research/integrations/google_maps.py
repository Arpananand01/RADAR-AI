"""Scrapingdog Google Maps integration (Local Competition · P1)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from app.research.integrations.base import (
    build_failed_integration_result,
    build_placeholder_integration_result,
    fetch_scrapingdog_json,
    resolve_api_key,
)
from app.research.schemas import IntegrationResult, ResearchScope

ENDPOINT_URL: str = "https://api.scrapingdog.com/google_maps"


def fetch_google_maps_data(
    scope: ResearchScope,
    api_key: Optional[str] = None,
) -> IntegrationResult:
    """Fetch local competitor places and ratings from Scrapingdog Google Maps API."""
    resolved_key = resolve_api_key(api_key)
    if not resolved_key:
        return build_placeholder_integration_result(
            module="local_competition",
            source="scrapingdog_google_maps",
            priority="P1",
            endpoint_url=ENDPOINT_URL,
            scope=scope,
            api_key="",
        )

    query = f"{scope.product_category} in {scope.target_city}"
    try:
        payload = fetch_scrapingdog_json(
            ENDPOINT_URL,
            {"query": query, "language": "en"},
            api_key=resolved_key,
        )
        if not isinstance(payload, dict):
            raise RuntimeError("Unexpected Google Maps payload shape.")

        search_results = payload.get("search_results") or []
        items: list[dict[str, Any]] = []
        ratings: list[float] = []
        for place in search_results:
            if not isinstance(place, dict):
                continue
            rating = place.get("rating")
            if isinstance(rating, (int, float)) and not isinstance(rating, bool):
                ratings.append(float(rating))
            items.append(
                {
                    "title": place.get("title"),
                    "data_id": place.get("data_id"),
                    "place_id": place.get("place_id"),
                    "rating": rating,
                    "reviews": place.get("reviews"),
                    "type": place.get("type"),
                    "address": place.get("address"),
                    "open_state": place.get("open_state"),
                    "phone": place.get("phone"),
                    "website": place.get("website"),
                    "gps_coordinates": place.get("gps_coordinates"),
                }
            )

        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None

        return IntegrationResult(
            module="local_competition",
            source="scrapingdog_google_maps",
            priority="P1",
            status="success",
            is_placeholder=False,
            endpoint_configured=True,
            api_key_configured=True,
            raw_data={
                "query": query,
                "items": items,
                "average_rating": avg_rating,
            },
            message=f"Fetched {len(items)} Google Maps local competitor places.",
            error=None,
            fetched_at=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:  # noqa: BLE001
        return build_failed_integration_result(
            module="local_competition",
            source="scrapingdog_google_maps",
            priority="P1",
            endpoint_url=ENDPOINT_URL,
            error=str(exc),
        )
