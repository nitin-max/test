"""Intake validation: NDA synthetic guard (E1) and manifest validation (E2),
plus gap collection for partial notes / optional fields (A1/A2).

Runs BEFORE any persistence, so a rejected upload leaves zero trace.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import json

from pydantic import ValidationError

from intake.models import EstateBundle, WorkloadIn


class IngestRejected(Exception):
    """Raised for E1 (non-synthetic) and E2 (malformed inventory)."""
    def __init__(self, reason: str, code: str):
        super().__init__(reason)
        self.reason = reason
        self.code = code  # "non_synthetic" (E1) or "malformed_inventory" (E2)


@dataclass
class ValidatedEstate:
    bundle: EstateBundle
    gaps: list[str] = field(default_factory=list)            # engagement-level gaps
    per_workload_gaps: dict[str, list[str]] = field(default_factory=dict)


def validate(raw: dict | str) -> ValidatedEstate:
    """Validate a raw estate bundle. Raises IngestRejected on E1/E2."""
    # Parse JSON if a string was handed in (E2: invalid JSON).
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise IngestRejected(
                f"malformed inventory: bundle is not valid JSON ({exc})",
                code="malformed_inventory",
            ) from exc

    # E1 — NDA guard runs first, before structural validation, so a
    # non-synthetic upload is refused even if its inventory is malformed.
    if raw.get("synthetic") is not True:
        raise IngestRejected(
            "non-synthetic upload refused: NDA rule requires synthetic:true",
            code="non_synthetic",
        )

    # E2 — structural validation of the manifest + required workload fields.
    try:
        bundle = EstateBundle.model_validate(raw)
    except ValidationError as exc:
        first = exc.errors()[0]
        loc = ".".join(str(p) for p in first.get("loc", ()))
        raise IngestRejected(
            f"malformed inventory at '{loc}': {first.get('msg')}",
            code="malformed_inventory",
        ) from exc

    estate = ValidatedEstate(bundle=bundle)

    # A1 — notes gap flag (does not block ingest).
    if bundle.notes is None:
        estate.gaps.append("notes_absent")
    elif len(bundle.notes.strip()) < 20:        # heuristic: very short notes = partial
        estate.gaps.append("notes_partial")

    # A2 — optional per-workload field gaps (does not block ingest).
    for wl in bundle.inventory:
        if not getattr(wl, "vendor", None):
            estate.per_workload_gaps.setdefault(wl.id, []).append("vendor_missing")

    return estate