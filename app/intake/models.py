"""Pydantic models for the estate bundle and the intake response."""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class WorkloadIn(BaseModel):
    """One inventory entry. Required: id, name, type. Optional: vendor, raw_ref."""
    model_config = ConfigDict(extra="allow")  # keep unknown fields as raw context
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    type: str = Field(..., min_length=1)        # raw inventory type, not a telco class
    vendor: Optional[str] = None                # optional -> A2 (gap note, not rejection)


class EstateBundle(BaseModel):
    """The full upload: synthetic flag (NDA guard) + inventory + optional notes."""
    synthetic: bool = Field(..., description="NDA guard: must be true (UC-01).")
    inventory: list[WorkloadIn] = Field(..., min_length=1)
    notes: Optional[str] = None                 # absent/partial -> A1 (gap flag)
    source_ref: Optional[str] = None            # object ref of the raw bundle


class IngestResponse(BaseModel):
    engagement_id: str
    workload_count: int
    gaps: list[str] = Field(default_factory=list)
    status: str = "ingested"