from protocol.feedback import EventsLog


def test_record_and_recent_and_cap():
    log = EventsLog(cap=3)
    for i in range(5):
        log.record(t=i, type="x", n=i)
    assert log.to_list()[-1]["n"] == 4
    recent = log.recent(2)
    assert [e["n"] for e in recent] == [3, 4]
    assert len(log.to_list()) == 3  # cap truncation


def test_event_shape():
    log = EventsLog()
    log.record(t=1, type="harvest", x=0, y=0, gain={"wheat": 1})
    ev = log.to_list()[0]
    assert ev["t"] == 1 and ev["type"] == "harvest" and ev["gain"] == {"wheat": 1}