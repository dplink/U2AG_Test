"""Bounded structured event log carried in the save and surfaced in observations."""
from collections import deque


class EventsLog:
    def __init__(self, cap=200, events=None):
        self.cap = cap
        self._events = deque(events or [], maxlen=cap)

    def record(self, t, type, **data):
        ev = {"t": t, "type": type}
        ev.update(data)
        self._events.append(ev)

    def recent(self, n):
        return list(self._events)[-n:]

    def to_list(self):
        return list(self._events)

    def __len__(self):
        return len(self._events)

    def to_dict(self):
        return {"cap": self.cap, "events": self.to_list()}

    @classmethod
    def from_dict(cls, d):
        return cls(cap=d.get("cap", 200), events=d.get("events", []))