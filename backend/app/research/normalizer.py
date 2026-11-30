"""Data normalization and validation for collected market research payloads."""

from __future__ import annotations

import math
from typing import Any, Optional

from app.research.schemas import IntegrationResult, ModuleResult, ModuleStatus


def _sanitize_value(value: Any, warnings: list[str], path: str = "root") -> Any:
    """Recursively sanitize JSON-like structures without assuming vendor schemas."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, float):
        if not math.isfinite(value):
            warnings.append(f"Removed non-finite float at '{path}'.")
            return None
        return value
    if isinstance(value, list):
        cleaned_list = []
        for idx, item in enumerate(value):
            sanitized = _sanitize_value(item, warnings, f"{path}[{idx}]")
            if sanitized is not None and sanitized != "" and sanitized != {}:
                cleaned_list.append(sanitized)
        return cleaned_list
    if isinstance(value, dict):
        cleaned_dict: dict[str, Any] = {}
        for key, val in value.items():
            key_str = str(key).strip()
            if not key_str:
                continue
            sanitized = _sanitize_value(val, warnings, f"{path}.{key_str}")
            if sanitized is not None:
                cleaned_dict[key_str] = sanitized
        return cleaned_dict
    return value


def _count_records(payload: Any) -> int:
    """Estimate record count from sanitized dict/list payloads without schema assumptions."""
    if payload is None:
        return 0
    if isinstance(payload, list):
        return len(payload)
    if isinstance(payload, dict):
        if isinstance(payload.get("items"), list):
            return len(payload["items"])
        if isinstance(payload.get("results"), list):
            return len(payload["results"])
        return len(payload)
    return 0


def normalize_integration_result(result: IntegrationResult) -> ModuleResult:
    """Validate and normalize an IntegrationResult into a ModuleResult."""
    warnings: list[str] = []

    if result.status == "not_configured":
        return ModuleResult(
            module=result.module,
            source=result.source,
            priority=result.priority,
            status=ModuleStatus.NOT_CONFIGURED,
            data_available=False,
            record_count=0,
            raw_data=None,
            normalized_data=None,
            validation_warnings=[],
            message=result.message,
            error=result.error,
            fetched_at=result.fetched_at,
        )

    if result.status == "failed":
        return ModuleResult(
            module=result.module,
            source=result.source,
            priority=result.priority,
            status=ModuleStatus.FAILED,
            data_available=False,
            record_count=0,
            raw_data=result.raw_data,
            normalized_data=None,
            validation_warnings=[],
            message=result.message,
            error=result.error or "Integration returned failed status.",
            fetched_at=result.fetched_at,
        )

    if result.status == "skipped":
        return ModuleResult(
            module=result.module,
            source=result.source,
            priority=result.priority,
            status=ModuleStatus.SKIPPED,
            data_available=False,
            record_count=0,
            raw_data=None,
            normalized_data=None,
            validation_warnings=[],
            message=result.message,
            error=result.error,
            fetched_at=result.fetched_at,
        )

    if result.raw_data is None:
        warnings.append("Integration succeeded but returned no raw_data payload.")
        return ModuleResult(
            module=result.module,
            source=result.source,
            priority=result.priority,
            status=ModuleStatus.COMPLETED,
            data_available=False,
            record_count=0,
            raw_data=None,
            normalized_data=None,
            validation_warnings=warnings,
            message="Completed with empty payload.",
            error=None,
            fetched_at=result.fetched_at,
        )

    if not isinstance(result.raw_data, (dict, list)):
        warnings.append(
            f"Unexpected raw_data type '{type(result.raw_data).__name__}'; expected dict or list."
        )
        return ModuleResult(
            module=result.module,
            source=result.source,
            priority=result.priority,
            status=ModuleStatus.FAILED,
            data_available=False,
            record_count=0,
            raw_data=None,
            normalized_data=None,
            validation_warnings=warnings,
            message="Payload failed structural validation.",
            error="Invalid payload type.",
            fetched_at=result.fetched_at,
        )

    sanitized = _sanitize_value(result.raw_data, warnings)
    record_count = _count_records(sanitized)
    data_available = record_count > 0

    if not data_available:
        warnings.append("Normalized payload contains zero records.")

    normalized_envelope: dict[str, Any] = {
        "module": result.module,
        "source": result.source,
        "data_present": data_available,
        "record_count": record_count,
        "payload": sanitized if isinstance(sanitized, dict) else {"items": sanitized},
    }

    return ModuleResult(
        module=result.module,
        source=result.source,
        priority=result.priority,
        status=ModuleStatus.COMPLETED,
        data_available=data_available,
        record_count=record_count,
        raw_data=result.raw_data,
        normalized_data=normalized_envelope,
        validation_warnings=warnings,
        message=result.message,
        error=None,
        fetched_at=result.fetched_at,
    )


def normalize_all_modules(
    results: dict[str, ModuleResult],
) -> dict[str, Any]:
    """Build a consolidated normalized summary across all executed research modules."""
    modules_payload: dict[str, Any] = {}
    available_modules: list[str] = []
    unconfigured_modules: list[str] = []
    failed_modules: list[str] = []
    warnings: list[str] = []

    for module_name, mod_result in results.items():
        if mod_result.data_available:
            available_modules.append(module_name)
        if mod_result.status == ModuleStatus.NOT_CONFIGURED:
            unconfigured_modules.append(module_name)
        elif mod_result.status == ModuleStatus.FAILED:
            failed_modules.append(module_name)

        for warning in mod_result.validation_warnings:
            warnings.append(f"{module_name}: {warning}")

        modules_payload[module_name] = {
            "source": mod_result.source,
            "priority": mod_result.priority,
            "status": mod_result.status.value,
            "data_available": mod_result.data_available,
            "record_count": mod_result.record_count,
            "normalized_data": mod_result.normalized_data,
            "validation_warnings": mod_result.validation_warnings,
            "error": mod_result.error,
        }

    return {
        "total_modules": len(results),
        "available_modules": available_modules,
        "unconfigured_modules": unconfigured_modules,
        "failed_modules": failed_modules,
        "validation_warnings": warnings,
        "modules": modules_payload,
    }
