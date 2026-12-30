"""Human review records for AI-drafted test cases.

AI drafts are never trusted blindly: every generated case is reviewed with
equivalence-class / boundary-value thinking, then accepted, revised or
rejected. The adoption rate and rejection reasons are the quality signal.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import yaml

VALID_DECISIONS = {"accepted", "revised", "rejected"}


def load_review_records(path: str | Path) -> list[dict]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    for record in data:
        if record.get("decision") not in VALID_DECISIONS:
            raise ValueError(f"invalid review decision: {record!r}")
    return data


def summarize_reviews(records: list[dict]) -> dict:
    total = len(records)
    counts = Counter(record["decision"] for record in records)
    adopted = counts["accepted"] + counts["revised"]
    reasons = Counter(
        record.get("reason", "未注明") for record in records if record["decision"] == "rejected"
    )
    return {
        "total": total,
        "accepted": counts["accepted"],
        "revised": counts["revised"],
        "rejected": counts["rejected"],
        "adoption_rate": round(adopted / total, 4) if total else 0.0,
        "rejection_reasons": dict(reasons),
    }
