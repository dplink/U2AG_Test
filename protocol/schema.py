"""Versioned schema constants. Bump SCHEMA_VERSION when observable shape breaks compat."""

SCHEMA_VERSION = 1
IMPLEMENTED_ACTIONS = ("plant", "harvest", "trade", "reveal", "end_turn")
KNOWN_BUT_NOT_IMPLEMENTED = ("mine", "fish", "build")
DECISION_FRAME_REQUIRED = ("schema_v", "action")
DECISION_FRAME_OPTIONAL = ("args", "intent", "plan", "step", "rationale", "cost")
QUADRANTS = ("top_left", "top_right", "bottom_left", "bottom_right")