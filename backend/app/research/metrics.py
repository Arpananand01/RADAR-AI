"""Market metrics calculation from normalized research module data."""

from __future__ import annotations

from typing import Any, Optional

from app.research.schemas import ModuleResult, ModuleStatus


def _extract_numeric(payload: Optional[dict[str, Any]], key: str) -> Optional[float]:
    """Safely extract a numeric metric only if explicitly present in normalized payload."""
    if not payload or not isinstance(payload, dict):
        return None
    inner = payload.get("payload")
    if not isinstance(inner, dict):
        return None
    val = inner.get(key)
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return float(val)
    return None


def calculate_market_metrics(results: dict[str, ModuleResult]) -> dict[str, Any]:
    """Compute coverage, data quality, and available market metrics without fabrication."""
    total_modules = len(results)
    completed_with_data = [
        r for r in results.values() if r.data_available and r.status == ModuleStatus.COMPLETED
    ]
    not_configured = [
        r.module for r in results.values() if r.status == ModuleStatus.NOT_CONFIGURED
    ]
    failed = [r.module for r in results.values() if r.status == ModuleStatus.FAILED]

    coverage_ratio = (
        round(len(completed_with_data) / total_modules, 4) if total_modules > 0 else 0.0
    )

    priority_coverage: dict[str, dict[str, int]] = {
        "P0": {"total": 0, "with_data": 0},
        "P1": {"total": 0, "with_data": 0},
        "P2": {"total": 0, "with_data": 0},
    }
    for res in results.values():
        bucket = priority_coverage[res.priority]
        bucket["total"] += 1
        if res.data_available:
            bucket["with_data"] += 1

    demand_mod = results.get("demand_analysis")
    competitor_mod = results.get("competitor_discovery")
    product_mod = results.get("product_intelligence")
    local_mod = results.get("local_competition")
    pain_mod = results.get("customer_pain_analysis")
    cross_mod = results.get("cross_platform_intelligence")

    return {
        "data_sufficiency": {
            "total_modules": total_modules,
            "modules_with_data": len(completed_with_data),
            "coverage_ratio": coverage_ratio,
            "not_configured_modules": not_configured,
            "failed_modules": failed,
            "priority_coverage": priority_coverage,
            "sufficient_for_full_analysis": len(completed_with_data) > 0,
        },
        "demand_metrics": {
            "available": bool(demand_mod and demand_mod.data_available),
            "interest_index": _extract_numeric(
                demand_mod.normalized_data if demand_mod else None, "interest_index"
            ),
            "record_count": demand_mod.record_count if demand_mod else 0,
        },
        "competition_metrics": {
            "available": bool(
                (competitor_mod and competitor_mod.data_available)
                or (local_mod and local_mod.data_available)
            ),
            "online_competitor_count": (
                competitor_mod.record_count
                if competitor_mod and competitor_mod.data_available
                else None
            ),
            "local_competitor_count": (
                local_mod.record_count if local_mod and local_mod.data_available else None
            ),
            "average_local_rating": _extract_numeric(
                local_mod.normalized_data if local_mod else None, "average_rating"
            ),
        },
        "product_metrics": {
            "available": bool(
                (product_mod and product_mod.data_available)
                or (cross_mod and cross_mod.data_available)
            ),
            "primary_platform_product_count": (
                product_mod.record_count
                if product_mod and product_mod.data_available
                else None
            ),
            "cross_platform_product_count": (
                cross_mod.record_count if cross_mod and cross_mod.data_available else None
            ),
        },
        "customer_pain_metrics": {
            "available": bool(pain_mod and pain_mod.data_available),
            "review_count": (
                pain_mod.record_count if pain_mod and pain_mod.data_available else None
            ),
            "negative_sentiment_ratio": _extract_numeric(
                pain_mod.normalized_data if pain_mod else None,
                "negative_sentiment_ratio",
            ),
        },
    }
