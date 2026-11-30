"""Scrapingdog Google Trends integration with Search demand fallback (Demand Analysis · P0)."""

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

ENDPOINT_URL: str = "https://api.scrapingdog.com/google_trends"
GOOGLE_SEARCH_ENDPOINT: str = "https://api.scrapingdog.com/google"


def _fetch_google_search_demand_proxy(
    scope: ResearchScope,
    api_key: str,
    trends_error: str,
) -> IntegrationResult:
    """Derive grounded demand signals from Google Search when Google Trends fails."""
    query = f"{scope.product_category} {scope.target_city}"
    payload = fetch_scrapingdog_json(
        GOOGLE_SEARCH_ENDPOINT,
        {"query": query, "page": "0", "language": "en"},
        api_key=api_key,
    )
    if not isinstance(payload, dict):
        raise RuntimeError("Unexpected Google Search demand proxy payload shape.")

    organic = payload.get("organic_results") or []
    local = payload.get("local_results") or []
    paa = payload.get("peopleAlsoAskedFor") or []

    # Grounded demand proxy index (0-100) derived strictly from observed SERP density:
    # organic results (up to 10 -> 40 pts), local pack presence (up to 3 -> 25 pts),
    # and People Also Ask buyer questions (up to 4 -> 25 pts).
    organic_pts = min(len(organic), 10) * 4.0
    local_pts = min(len(local), 3) * (25.0 / 3.0)
    paa_pts = min(len(paa), 4) * 6.25
    interest_index = round(min(100.0, organic_pts + local_pts + paa_pts), 2)

    items: list[dict[str, Any]] = []
    for entry in paa[:6]:
        if isinstance(entry, dict) and entry.get("question"):
            items.append(
                {
                    "term": entry["question"],
                    "source_type": "people_also_asked",
                }
            )
    for entry in organic[:5]:
        if isinstance(entry, dict) and entry.get("title"):
            items.append(
                {
                    "term": entry["title"],
                    "source_type": "organic_demand_signal",
                }
            )

    return IntegrationResult(
        module="demand_analysis",
        source="scrapingdog_google_search_demand_proxy",
        priority="P0",
        status="success",
        is_placeholder=False,
        endpoint_configured=True,
        api_key_configured=True,
        raw_data={
            "query": query,
            "demand_mode": "google_search_proxy",
            "trends_upstream_error": trends_error,
            "interest_index": interest_index,
            "organic_count": len(organic),
            "local_pack_count": len(local),
            "people_also_asked_count": len(paa),
            "items": items,
        },
        message=(
            f"Google Trends endpoint returned an error ({trends_error}); "
            f"derived demand proxy index {interest_index}/100 from Google Search "
            f"({len(organic)} organic, {len(local)} local pack, {len(paa)} buyer questions)."
        ),
        error=None,
        fetched_at=datetime.now(timezone.utc).isoformat(),
    )


def fetch_google_trends_data(
    scope: ResearchScope,
    api_key: Optional[str] = None,
) -> IntegrationResult:
    """Fetch search interest from Scrapingdog Google Trends, falling back to Search proxy."""
    resolved_key = resolve_api_key(api_key)
    if not resolved_key:
        return build_placeholder_integration_result(
            module="demand_analysis",
            source="scrapingdog_google_trends",
            priority="P0",
            endpoint_url=ENDPOINT_URL,
            scope=scope,
            api_key="",
        )

    trends_error: Optional[str] = None
    try:
        payload = fetch_scrapingdog_json(
            ENDPOINT_URL,
            {
                "query": scope.product_category,
                "data_type": "TIMESERIES",
                "cat": "0",
                "date": "today 12-m",
            },
            api_key=resolved_key,
        )
        if not isinstance(payload, dict):
            raise RuntimeError("Unexpected Google Trends payload shape.")

        timeline = (
            (payload.get("interest_over_time") or {}).get("timeline_data")
            or payload.get("timeline_data")
            or payload.get("timeseries")
            or []
        )
        items: list[dict[str, Any]] = []
        numeric_values: list[float] = []

        for point in timeline:
            if not isinstance(point, dict):
                continue
            label = str(point.get("date") or point.get("label") or "").strip()
            val: Optional[float] = None
            values_list = point.get("values")
            if isinstance(values_list, list) and values_list:
                first_val = values_list[0]
                if isinstance(first_val, dict):
                    raw_num = first_val.get("extracted_value") or first_val.get("value")
                    if isinstance(raw_num, (int, float)):
                        val = float(raw_num)
            elif isinstance(point.get("value"), (int, float)):
                val = float(point["value"])

            if label and val is not None:
                numeric_values.append(val)
                items.append({"date": label, "value": val})

        interest_index = (
            round(sum(numeric_values) / len(numeric_values), 2)
            if numeric_values
            else None
        )

        return IntegrationResult(
            module="demand_analysis",
            source="scrapingdog_google_trends",
            priority="P0",
            status="success",
            is_placeholder=False,
            endpoint_configured=True,
            api_key_configured=True,
            raw_data={
                "query": scope.product_category,
                "demand_mode": "google_trends",
                "interest_index": interest_index,
                "items": items,
            },
            message=f"Fetched {len(items)} Google Trends demand data points.",
            error=None,
            fetched_at=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:  # noqa: BLE001
        trends_error = str(exc)

    try:
        return _fetch_google_search_demand_proxy(
            scope=scope,
            api_key=resolved_key,
            trends_error=trends_error,
        )
    except Exception as proxy_exc:  # noqa: BLE001
        return build_failed_integration_result(
            module="demand_analysis",
            source="scrapingdog_google_trends",
            priority="P0",
            endpoint_url=ENDPOINT_URL,
            error=f"Trends failed ({trends_error}); Search proxy failed ({proxy_exc})",
        )
