from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map
from protocol.schema import SCHEMA_VERSION, IMPLEMENTED_ACTIONS, QUADRANTS
from protocol.state import build_observation


def make_gs():
    class Content:
        crops = {"wheat": {"grows_turns": 3}}
        crops_meta = {"action_points_per_turn": 4}
        ap_per_turn = 4

    class GS:
        pass

    gs = GS()
    gs.content = Content()
    gs.map = Map(10, generate_terrain(10, Rng(20260818)))
    gs.map.reveal_quadrant("top_left")
    gs.turn = 1
    gs.money = 80
    gs.inventory = {"wheat_seed": 4}
    gs.action_points_used = 0
    gs.merchants_today = ["farmer_vesh"]

    class FakeEvents:
        def recent(self, n):
            return [{"t": 1, "type": "end_turn"}]

    gs.events = FakeEvents()
    return gs


def test_observation_contract():
    o = build_observation(make_gs())
    assert o["schema_v"] == SCHEMA_VERSION
    required = {"turn", "money", "inventory", "map", "events", "legal_actions",
                "action_points_total", "action_points_used", "merchants_today"}
    assert required.issubset(set(o))


def test_map_revealed_only_top_left():
    for t in build_observation(make_gs())["map"]["tiles"]:
        assert t["revealed"] is True
        assert t["x"] < 5 and t["y"] < 5


def test_constant_size_events():
    o = build_observation(make_gs())
    assert len(o["events"]) == 1  # FakeEvents 只返回 1 条


def test_actions_legal():
    o = build_observation(make_gs())
    assert "plant" in o["legal_actions"]
    assert all(a in IMPLEMENTED_ACTIONS for a in o["legal_actions"])


def test_quadrants_constant():
    assert set(QUADRANTS) == {"top_left", "top_right", "bottom_left", "bottom_right"}