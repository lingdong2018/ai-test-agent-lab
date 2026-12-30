"""OpenAPI/Swagger parsing -> assertion plan for intelligent API testing."""

from __future__ import annotations

import json
from pathlib import Path

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def load_spec(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def build_test_plan(spec: dict) -> list[dict]:
    """Turn every operation into a test-plan entry with default assertions."""
    plan: list[dict] = []
    for path, operations in sorted((spec.get("paths") or {}).items()):
        for method, operation in sorted(operations.items()):
            if method.lower() not in HTTP_METHODS or not isinstance(operation, dict):
                continue
            responses = operation.get("responses") or {}
            success = sorted(code for code in responses if str(code).startswith("2"))
            assertions = [f"status in {success or ['200']}"]
            if operation.get("security"):
                assertions.append("missing credentials returns 401/403")
            if any(str(code).startswith("4") for code in responses):
                assertions.append("invalid input returns a documented 4xx")
            plan.append(
                {
                    "operation_id": operation.get("operationId", f"{method}_{path}"),
                    "method": method.upper(),
                    "path": path,
                    "summary": operation.get("summary", ""),
                    "parameters": [
                        p.get("name") for p in operation.get("parameters", []) if isinstance(p, dict)
                    ],
                    "assertions": assertions,
                }
            )
    return plan


def plan_to_pytest_data(plan: list[dict]) -> list[dict]:
    """Shape the plan as parametrize-friendly rows for generated tests."""
    return [
        {"id": entry["operation_id"], "method": entry["method"], "path": entry["path"]}
        for entry in plan
    ]
