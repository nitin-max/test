from data.client import DataApiClient
from data.engagements import create_engagement, get_engagement
from intake.validator import validate


def test_create_engagement_writes_engagement_and_workloads(cfg, mocker, synthetic_bundle):
    fake = mocker.Mock()
    # 1st execute = INSERT engagement RETURNING id; rest = INSERT workload.
    fake.execute_statement.side_effect = [
        {"records": [[{"stringValue": "eng-123"}]]},  # engagement id
        {"records": []},                               # workload 1
        {"records": []},                               # workload 2
    ]
    db = DataApiClient(cfg, client=fake)
    estate = validate(synthetic_bundle)
    result = create_engagement(db, cfg.architect_id, estate)

    assert result["engagement_id"] == "eng-123"
    assert result["workload_count"] == 2
    # 1 engagement insert + 2 workload inserts:
    assert fake.execute_statement.call_count == 3
    # synthetic literal TRUE is in the engagement insert SQL:
    eng_sql = fake.execute_statement.call_args_list[0].kwargs["sql"]
    assert "synthetic" in eng_sql and "true" in eng_sql.lower()


def test_get_engagement_returns_workloads(cfg, mocker):
    fake = mocker.Mock()
    fake.execute_statement.side_effect = [
        {"records": [[
            {"stringValue": "eng-123"}, {"stringValue": "dev-architect"},
            {"stringValue": "ingested"}, {"booleanValue": True},
        ]]},
        {"records": [
            [{"stringValue": "w1"}, {"stringValue": "upf-01"}, {"stringValue": "vm"}],
            [{"stringValue": "w2"}, {"stringValue": "smf-01"}, {"stringValue": "vm"}],
        ]},
    ]
    db = DataApiClient(cfg, client=fake)
    eng = get_engagement(db, "eng-123")
    assert eng["engagement_id"] == "eng-123"
    assert eng["synthetic"] is True
    assert len(eng["workloads"]) == 2


def test_get_engagement_missing_returns_none(cfg, mocker):
    fake = mocker.Mock()
    fake.execute_statement.return_value = {"records": []}
    db = DataApiClient(cfg, client=fake)
    assert get_engagement(db, "nope") is None