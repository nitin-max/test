"""Runtime configuration, sourced entirely from environment variables.

No secrets in code: the Aurora cluster ARN, the Secrets Manager secret ARN,
and the AgentCore Memory id are injected at deploy time (see 05_deployment_guide.md).
"""
import os
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    aws_region: str
    db_cluster_arn: str       # Aurora cluster ARN (RDS Data API target)
    db_secret_arn: str        # Secrets Manager ARN holding the DB master credential
    db_name: str              # logical database name, e.g. "migratemano"
    memory_id: str            # AgentCore Memory resource id
    architect_id: str         # dev identity until Cognito (UC-15, Phase 2)
    data_api_max_retries: int
    data_api_base_delay_s: float

    @staticmethod
    def from_env() -> "Config":
        return Config(
            aws_region=os.environ.get("AWS_REGION", "us-west-2"),
            db_cluster_arn=os.environ["DB_CLUSTER_ARN"],
            db_secret_arn=os.environ["DB_SECRET_ARN"],
            db_name=os.environ.get("DB_NAME", "migratemano"),
            memory_id=os.environ["AGENTCORE_MEMORY_ID"],
            architect_id=os.environ.get("ARCHITECT_ID", "dev-architect"),
            data_api_max_retries=int(os.environ.get("DATA_API_MAX_RETRIES", "3")),
            data_api_base_delay_s=float(os.environ.get("DATA_API_BASE_DELAY_S", "1.0")),
        )