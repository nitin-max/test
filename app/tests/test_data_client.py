import pytest
from botocore.exceptions import ClientError
from data.client import DataApiClient, DataStoreUnavailable


def _client_error(code):
    return ClientError({"Error": {"Code": code, "Message": code}}, "ExecuteStatement")


def test_retries_then_succeeds_on_resume(cfg, mocker):
    fake = mocker.Mock()
    # First two calls hit "resuming", third succeeds.
    fake.execute_statement.side_effect = [
        _client_error("DatabaseResumingException"),
        _client_error("DatabaseResumingException"),
        {"records": []},
    ]
    mocker.patch("time.sleep")  # no real backoff wait in tests
    db = DataApiClient(cfg, client=fake)
    assert db.execute("SELECT 1") == {"records": []}
    assert fake.execute_statement.call_count == 3


def test_exhausts_budget_then_raises(cfg, mocker):
    fake = mocker.Mock()
    fake.execute_statement.side_effect = _client_error("DatabaseResumingException")
    mocker.patch("time.sleep")
    db = DataApiClient(cfg, client=fake)
    with pytest.raises(DataStoreUnavailable):
        db.execute("SELECT 1")
    assert fake.execute_statement.call_count == cfg.data_api_max_retries


def test_non_transient_error_not_retried(cfg, mocker):
    fake = mocker.Mock()
    fake.execute_statement.side_effect = _client_error("BadRequestException")
    db = DataApiClient(cfg, client=fake)
    with pytest.raises(ClientError):
        db.execute("SELECT 1")
    assert fake.execute_statement.call_count == 1   # no retry on a real error


def test_param_typing(cfg):
    assert DataApiClient.param("x", None)["value"] == {"isNull": True}
    assert DataApiClient.param("x", True)["value"] == {"booleanValue": True}
    assert DataApiClient.param("x", 5)["value"] == {"longValue": 5}
    assert DataApiClient.param("x", "v", "UUID")["typeHint"] == "UUID"