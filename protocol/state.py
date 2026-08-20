"""Constant-size per-turn observation snapshot (schema v1)."""
from protocol.schema import SCHEMA_VERSION, IMPLEMENTED_ACTIONS


def build_observation(gs):
    tiles = []
    for t in gs.map.revealed_tiles():
        entry = {"x": t.x, "y": t.y, "terrain": t.terrain, "revealed": True}
        if t.crop is not None:
            entry["crop"] = {
                "kind": t.crop.kind,
                "grown_at": t.crop.grown_at,
                "matures_at": t.crop.matures_at,
            }
        tiles.append(entry)
    return {
        "schema_v": SCHEMA_VERSION,
        "turn": gs.turn,
        "money": gs.money,
        "action_points_used": gs.action_points_used,
        "action_points_total": gs.content.ap_per_turn,
        "inventory": dict(gs.inventory),
        "map": {
            "size": gs.map.size,
            "size_x": gs.map.size,
            "size_y": gs.map.size,
            "revealed": [[t.x, t.y] for t in gs.map.revealed_tiles()],
            "tiles": tiles,
        },
        "merchants_today": list(gs.merchants_today),
        "events": gs.events.recent(8),
        "legal_actions": list(IMPLEMENTED_ACTIONS),
        "story_hints": [],
    }