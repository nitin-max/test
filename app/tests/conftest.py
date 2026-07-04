"""Shared fixtures: a Config that needs no real AWS, and helpers to build
fake RDS Data API responses.
"""
import os
import pytest

# Provide env BEFORE importing app modules that read it at import time.
os.environ.setdefault("DB_CLUSTER_ARN", "arn:aws:rds:us-west-2:000000000000:cluster:test")
os.environ.setdefault("DB_SECRET_ARN", "arn:aws:secretsmanager:us-west-2:000000000000:secret:test")
os.environ.setdefault("AGENTCORE_MEMORY_ID", "mem-test")
os.environ.setdefault("AWS_REGION", "us-west-2")
os.environ.setdefault("ARCHITECT_ID", "dev-architect")

from config import Config  # noqa: E402


@pytest.fixture
def cfg():
    return Config.from_env()


def data_api_record(*string_values):
    """Build a single Data API record row of stringValue fields."""
    return [{"stringValue": v} for v in string_values]


@pytest.fixture
def synthetic_bundle():
    return {
        "synthetic": True,
        "inventory": [
            {"id": "w1", "name": "upf-01", "type": "vm", "vendor": "acme"},
            {"id": "w2", "name": "smf-01", "type": "vm", "vendor": "acme"},
        ],
        "notes": "Synthetic regional telco core, two NFs for the first iteration run.",
    }