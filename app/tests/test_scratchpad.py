from memory.scratchpad import Scratchpad


def test_record_ingest_scopes_event_to_engagement(cfg, mocker):
    fake = mocker.Mock()
    pad = Scratchpad(cfg, client=fake)
    pad.record_ingest("eng-123", workload_count=2, gaps=["notes_absent"])

    fake.create_event.assert_called_once()
    kwargs = fake.create_event.call_args.kwargs
    assert kwargs["memoryId"] == cfg.memory_id
    assert kwargs["actorId"] == cfg.architect_id     # actorId scope
    assert kwargs["sessionId"] == "eng-123"           # sessionId == engagement
    # payload carries the ingest summary
    text = kwargs["payload"][0]["conversational"]["content"]["text"]
    assert "engagement_ingested" in text and "eng-123" in text