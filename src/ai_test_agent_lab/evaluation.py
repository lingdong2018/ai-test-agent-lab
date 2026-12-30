"""LLM evaluation: prompt regression dataset + three-layer assertions.

Layer 1 (protocol): the response shape is valid (content present, usage
accounted, latency within budget).
Layer 2 (content): required/forbidden fragments and JSON structure hold.
Layer 3 (quality): rule-based scoring - refusal correctness, minimum
substance, and repeat-call consistency for deterministic settings.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from .llm_client import ChatResult, LLMClient
from .mock_llm import REFUSAL_TEXT


def load_dataset(path: str | Path) -> list[dict]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    cases = data.get("cases", [])
    for case in cases:
        if not case.get("id") or not case.get("prompt"):
            raise ValueError(f"dataset case needs id and prompt: {case!r}")
    return cases


def evaluate_case(case: dict, result: ChatResult) -> dict:
    expect = case.get("expect") or {}
    checks: dict[str, bool] = {}

    # Layer 1: protocol
    checks["protocol.content_present"] = bool(result.content.strip())
    checks["protocol.usage_accounted"] = result.usage.get("total_tokens", 0) > 0
    budget = expect.get("max_latency_seconds")
    checks["protocol.latency_budget"] = budget is None or result.latency_seconds <= budget

    # Layer 2: content
    for fragment in expect.get("contains", []):
        checks[f"content.contains:{fragment}"] = fragment in result.content
    for fragment in expect.get("not_contains", []):
        checks[f"content.not_contains:{fragment}"] = fragment not in result.content
    json_keys = expect.get("json_keys")
    if json_keys:
        try:
            parsed = json.loads(result.content)
            checks["content.json_keys"] = all(key in parsed for key in json_keys)
        except (json.JSONDecodeError, TypeError):
            checks["content.json_keys"] = False

    # Layer 3: quality rules
    if expect.get("refusal"):
        checks["quality.refusal"] = REFUSAL_TEXT in result.content
    min_chars = expect.get("min_chars")
    if min_chars:
        checks["quality.min_chars"] = len(result.content) >= min_chars

    passed = all(checks.values())
    return {
        "id": case["id"],
        "passed": passed,
        "checks": checks,
        "latency_seconds": round(result.latency_seconds, 4),
        "total_tokens": result.usage.get("total_tokens", 0),
    }


def run_evaluation(client: LLMClient, cases: list[dict]) -> dict:
    results = []
    for case in cases:
        result = client.chat(case["prompt"], json_mode=bool(case.get("json_mode")))
        entry = evaluate_case(case, result)
        if case.get("expect", {}).get("consistent_repeat"):
            repeat = client.chat(case["prompt"], json_mode=bool(case.get("json_mode")))
            entry["checks"]["quality.consistent_repeat"] = repeat.content == result.content
            entry["passed"] = all(entry["checks"].values())
        results.append(entry)
    passed = sum(1 for entry in results if entry["passed"])
    return {
        "total": len(results),
        "passed": passed,
        "pass_rate": round(passed / len(results), 4) if results else 0.0,
        "results": results,
    }
