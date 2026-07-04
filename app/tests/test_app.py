import importlib
import pytest


@pytest.fixture
def app_mod(mocker):
    """Import app with both AWS clients mocked at the boto3 boundary."""
    import boto3
    rds = mocker.Mock()
    rds.execute_statement.side_effect = [
        {"records": [[{"stringValue": "eng-xyz"}]]},  # engagement insert
        {"records": []},                               # workload insert
    ]
    acm = mocker.Mock()

    def fake_client(name, **kw):
        return rds if name == "rds-data" else acm

    mocker.patch.object(boto3, "client", side_effect=fake_client)
    # Reload so module-level singletons (_db, _mem in app.py) rebuild their
    # clients via the patched boto3.client.
    mod = importlib.reload(importlib.import_module("app"))
    mod._fake_rds, mod._fake_acm = rds, acm  # expose the mocks for assertions
    return mod


def test_ingest_returns_201(app_mod):
    out = app_mod.invoke({"action": "ingest", "bundle": {
        "synthetic": True, "inventory": [{"id": "w1", "name": "upf", "type": "vm"}]}})
    assert out["statusCode"] == 201
    assert out["engagement_id"] == "eng-xyz"
    assert out["workload_count"] == 1


def test_non_synthetic_returns_422(app_mod):
    out = app_mod.invoke({"action": "ingest", "bundle": {
        "inventory": [{"id": "w1", "name": "x", "type": "vm"}]}})
    assert out["statusCode"] == 422
    assert out["code"] == "non_synthetic"


def test_malformed_returns_422(app_mod):
    out = app_mod.invoke({"action": "ingest", "bundle": {"synthetic": True, "inventory": []}})
    assert out["statusCode"] == 422
    assert out["code"] == "malformed_inventory"