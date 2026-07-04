"""Engagement + workload persistence via the RDS Data API (UC-01)."""
from __future__ import annotations
import json

from data.client import DataApiClient
from intake.validator import ValidatedEstate


def create_engagement(db: DataApiClient, architect: str, estate: ValidatedEstate) -> dict:
    """Insert the engagement and its workloads. Returns {engagement_id, workload_count, gaps}."""
    bundle = estate.bundle

    row = db.execute(
        "INSERT INTO engagement (architect, status, synthetic, source_ref) "
        "VALUES (:architect, 'ingested', true, :source_ref) "
        "RETURNING id::text AS id",
        [
            db.param("architect", architect),
            db.param("source_ref", bundle.source_ref),
        ],
    )
    engagement_id = row["records"][0][0]["stringValue"]

    for wl in bundle.inventory:
        gaps = estate.per_workload_gaps.get(wl.id, [])
        db.execute(
            "INSERT INTO workload (engagement_id, name, type, raw_ref, notes_ref, gaps) "
            "VALUES (:eid, :name, :type, :raw_ref, :notes_ref, :gaps::jsonb)",
            [
                db.param("eid", engagement_id, "UUID"),
                db.param("name", wl.name),
                db.param("type", wl.type),
                db.param("raw_ref", getattr(wl, "raw_ref", None)),
                db.param("notes_ref", "notes" if bundle.notes else None),
                db.param("gaps", json.dumps(gaps)),
            ],
        )

    return {
        "engagement_id": engagement_id,
        "workload_count": len(bundle.inventory),
        "gaps": estate.gaps,
    }


def get_engagement(db: DataApiClient, engagement_id: str) -> dict | None:
    """Fetch an engagement and its workloads (AC-2)."""
    eng = db.execute(
        "SELECT id::text, architect, status, synthetic FROM engagement WHERE id = :id::uuid",
        [db.param("id", engagement_id)],
    )
    if not eng["records"]:
        return None
    r = eng["records"][0]
    wls = db.execute(
        "SELECT id::text, name, type FROM workload WHERE engagement_id = :id::uuid",
        [db.param("id", engagement_id)],
    )
    return {
        "engagement_id": r[0]["stringValue"],
        "architect": r[1]["stringValue"],
        "status": r[2]["stringValue"],
        "synthetic": r[3]["booleanValue"],
        "workloads": [
            {"id": w[0]["stringValue"], "name": w[1]["stringValue"], "type": w[2]["stringValue"]}
            for w in wls["records"]
        ],
    }