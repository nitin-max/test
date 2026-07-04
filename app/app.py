"""AgentCore Runtime entrypoint for the MigrateMANO synthetic-estate intake (UC-01).

Deployed with the bedrock-agentcore starter toolkit (see 05_deployment_guide.md).
No foundation-model call this iteration: UC-01 is pre-agentic intake.
"""
from __future__ import annotations

from bedrock_agentcore import BedrockAgentCoreApp

from config import Config
from data.client import DataApiClient, DataStoreUnavailable
from data.engagements import create_engagement, get_engagement
from intake.validator import validate, IngestRejected
from memory.scratchpad import Scratchpad

app = BedrockAgentCoreApp()

_cfg = Config.from_env()
_db = DataApiClient(_cfg)
_mem = Scratchpad(_cfg)


def _ingest(bundle: dict) -> dict:
    # 1. Validate (E1 synthetic guard, E2 manifest, A1/A2 gaps) BEFORE any write.
    estate = validate(bundle)
    # 2. Persist engagement + workloads (E3 retry handled inside the data layer).
    result = create_engagement(_db, _cfg.architect_id, estate)
    # 3. Open the scratchpad session + first event (AC-3).
    _mem.record_ingest(result["engagement_id"], result["workload_count"], result["gaps"])
    return {"status": "ingested", **result}


@app.entrypoint
def invoke(payload: dict) -> dict:
    """Routes:  {"action":"ingest","bundle":{...}}  and  {"action":"get","engagement_id":"..."}."""
    action = payload.get("action", "ingest")
    try:
        if action == "get":
            eng = get_engagement(_db, payload["engagement_id"])
            if eng is None:
                return {"statusCode": 404, "error": "engagement not found"}
            return {"statusCode": 200, "engagement": eng}

        # default: ingest
        return {"statusCode": 201, **_ingest(payload.get("bundle", payload))}

    except IngestRejected as exc:
        # E1 / E2 -> 422 with a clear reason, no rows written.
        return {"statusCode": 422, "error": exc.reason, "code": exc.code}
    except DataStoreUnavailable as exc:
        # E3 -> 503 after retries exhausted.
        return {"statusCode": 503, "error": str(exc)}


if __name__ == "__main__":
    # Local run: starts an HTTP server with /invocations (POST) and /ping (GET).
    # /ping does NOT touch Aurora, so it cannot defeat scale-to-0 (AC-8).
    app.run()