"""Scrapingdog Blinkit Search integration (Product Intelligence · P0)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from app.research.integrations.base import (
    build_failed_integration_result,
    build_placeholder_integration_result,
    fetch_scrapingdog_json,
    lookup_city_coordinates,
    resolve_api_key,
)
from app.research.schemas import IntegrationResult, ResearchScope

ENDPOINT_URL: str = "https://api.scrapingdog.com/blinkit/search"


def fetch_blinkit_search_data(
    scope: ResearchScope,
    api_key: Optional[str] = None,
) -> IntegrationResult:
    """Fetch Blinkit product listings and prices for the target city."""
    resolved_key = resolve_api_key(api_key)
    if not resolved_key:
        return build_placeholder_integration_result(
            module="product_intelligence",
            source="scrapingdog_blinkit_search",
            priority="P0",
            endpoint_url=ENDPOINT_URL,
            scope=scope,
            api_key="",
        )

    try:
        coords = lookup_city_coordinates(scope.target_city, resolved_key)
        if coords is None:
            raise RuntimeError(
                f"Could not resolve coordinates for city '{scope.target_city}'."
            )
        lat, lon = coords

        payload = fetch_scrapingdog_json(
            ENDPOINT_URL,
            {"query": scope.product_category, "lat": lat, "lon": lon, "page": 1},
            api_key=resolved_key,
        )
        if not isinstance(payload, dict):
            raise RuntimeError("Unexpected Blinkit Search payload shape.")

        products = payload.get("products") or []
        items: list[dict[str, Any]] = []
        prices: list[float] = []
        brands: set[str] = set()
        out_of_stock = 0

        for prod in products:
            if not isinstance(prod, dict):
                continue
            price = prod.get("price")
            if isinstance(price, (int, float)) and not isinstance(price, bool) and price > 0:
                prices.append(float(price))
            brand = str(prod.get("brand") or "").strip()
            if brand:
                brands.add(brand.lower())
            if prod.get("in_stock") is False:
                out_of_stock += 1

            items.append(
                {
                    "product_id": prod.get("product_id"),
                    "name": prod.get("name"),
                    "brand": prod.get("brand"),
                    "unit": prod.get("unit"),
                    "price": price,
                    "mrp": prod.get("mrp"),
                    "discount": prod.get("discount"),
                    "in_stock": prod.get("in_stock"),
                    "product_url": prod.get("product_url"),
                }
            )

        out_of_stock_ratio = round(out_of_stock / len(items), 4) if items else None
        avg_price = round(sum(prices) / len(prices), 2) if prices else None

        return IntegrationResult(
            module="product_intelligence",
            source="scrapingdog_blinkit_search",
            priority="P0",
            status="success",
            is_placeholder=False,
            endpoint_configured=True,
            api_key_configured=True,
            raw_data={
                "query": scope.product_category,
                "location": {"city": scope.target_city, "lat": lat, "lon": lon},
                "total_available": payload.get("total_available"),
                "out_of_stock_ratio": out_of_stock_ratio,
                "unique_brand_count": len(brands),
                "average_price": avg_price,
                "items": items,
            },
            message=f"Fetched {len(items)} Blinkit product listings.",
            error=None,
            fetched_at=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:  # noqa: BLE001
        return build_failed_integration_result(
            module="product_intelligence",
            source="scrapingdog_blinkit_search",
            priority="P0",
            endpoint_url=ENDPOINT_URL,
            error=str(exc),
        )
