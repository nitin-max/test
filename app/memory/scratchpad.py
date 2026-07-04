"""AgentCore Memory scratchpad: open the per-engagement session and record
the ingest event. Scoped by actorId (architect) + sessionId (engagement_id).
"""
from __future__ import annotations
import json
from datetime import datetime, timezone
from typing import Any

import boto3

from config import Config


class Scratchpad:
    def __init__(self, cfg: Config, client: Any | None = None):
        self._cfg = cfg
        # Data-plane client for AgentCore Memory events.
        self._client = client or boto3.client(
            "bedrock-agentcore", region_name=cfg.aws_region
        )

    def record_ingest(self, engagement_id: str, workload_count: int, gaps: list[str]) -> None:
        """Write the first scratchpad event for this engagement (AC-3)."""
        summary = {
            "event": "engagement_ingested",
            "engagement_id": engagement_id,
            "workload_count": workload_count,
            "gaps": gaps,
        }
        self._client.create_event(
            memoryId=self._cfg.memory_id,
            actorId=self._cfg.architect_id,        # actorId scope
            sessionId=engagement_id,                # sessionId scope == engagement
            eventTimestamp=datetime.now(timezone.utc),
            payload=[
                {
                    "conversational": {
                        "role": "ASSISTANT",
                        "content": {"text": json.dumps(summary)},
                    }
                }
            ],
        )