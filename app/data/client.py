"""RDS Data API wrapper with bounded retry for Aurora scale-to-0 resume.

The Data API is connection-light: each call is an independent HTTPS request,
so it never holds the pinned connection that would defeat auto-pause.
A paused cluster takes ~15s to resume; we retry transient errors.
"""
from __future__ import annotations
import time
from typing import Any

import boto3
from botocore.exceptions import ClientError

from config import Config

# Errors raised while Aurora is resuming from 0 ACU.
_TRANSIENT = {
    "DatabaseResumingException",
    "DatabaseNotFoundException",   # brief window during resume
    "ServiceUnavailableError",
    "ThrottlingException",
}


class DataStoreUnavailable(Exception):
    """Raised after the retry budget is exhausted (-> 503)."""


class DataApiClient:
    def __init__(self, cfg: Config, client: Any | None = None):
        self._cfg = cfg
        self._client = client or boto3.client("rds-data", region_name=cfg.aws_region)

    def execute(self, sql: str, params: list[dict] | None = None) -> dict:
        cfg = self._cfg
        last_exc: Exception | None = None
        for attempt in range(cfg.data_api_max_retries):
            try:
                return self._client.execute_statement(
                    resourceArn=cfg.db_cluster_arn,
                    secretArn=cfg.db_secret_arn,
                    database=cfg.db_name,
                    sql=sql,
                    parameters=params or [],
                )
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "")
                if code not in _TRANSIENT:
                    raise
                last_exc = exc
                time.sleep(cfg.data_api_base_delay_s * (2 ** attempt))
        raise DataStoreUnavailable(
            "data store unavailable, retry"
        ) from last_exc

    @staticmethod
    def param(name: str, value, type_hint: str | None = None) -> dict:
        """Build a typed Data API parameter."""
        if value is None:
            return {"name": name, "value": {"isNull": True}}
        if isinstance(value, bool):
            field = {"booleanValue": value}
        elif isinstance(value, int):
            field = {"longValue": value}
        else:
            field = {"stringValue": str(value)}
        p = {"name": name, "value": field}
        if type_hint:
            p["typeHint"] = type_hint  # e.g. "UUID", "JSON", "TIMESTAMP"
        return p