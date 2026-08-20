import json
from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map
from protocol.feedback import EventsLog
from protocol.actions import parse_decision_frame, validate_action


def _make_gs():
    class Content:
        crops = {"wheat": {"grows_turns": 3, "sell": 15}}
        crops_meta = {"action_points_per_turn": 4, "retain_turns_default": 3}
        merchants = {
            "farmer_vesh": {
                "buys": {"wheat": 15},
                "sells": {"wheat_seed": 5, "reveal_quadrant": 120},
                "buy_discount": 0.8,
            },
        }
        merchants_meta = {"max_merchants_per_turn": 2, "buy_discount_base": 0.75}
        items = {"reveal_quadrant": {"effect": "reveal_quadrant"}}
        ap_per_turn = 4

        def find_item_by_effect(self, effect):
            for k, v in self.items.items():
                if v.get("effect") == effect:
                    return k
            raise KeyError(effect)

    class GS:
        pass

    gs = GS()
    gs.content = Content()
    gs.rng = Rng(1)
    gs.map = Map(10, generate_terrain(10, Rng(20260818)))
    gs.map.reveal_quadrant("top_left")
    gs.turn = 1
    gs.money = 80
    gs.inventory = {"wheat_seed": 4, "wheat": 10}
    gs.action_points_used = 0
    gs.merchants_today = ["farmer_vesh"]
    gs.events = EventsLog()
    return gs


def _parse(raw):
    return parse_decision_frame(raw)["ok"]


def test_parse_errors():
    assert _parse("not json") is False
    assert _parse("[1,2,3]") is False
    assert _parse('{"action":"plant"}') is False
    assert _parse(json.dumps({"schema_v": 999, "action": "plant"})) is False
    assert _parse(json.dumps({"schema_v": 1, "action": "frobnicate"})) is False


def test_parse_known_but_not_implemented():
    r = parse_decision_frame(json.dumps({"schema_v": 1, "action": "mine"}))
    assert r["ok"] is False and r["error"]["code"] == "NOT_IMPLEMENTED"


def test_validate_plant_errors_and_hints():
    g = _make_gs()
    farm = next(t for t in g.map.revealed_tiles() if t.terrain == "farm")
    r = validate_action(g, "plant", {"x": 7, "y": 7, "crop_kind": "wheat"})
    assert not r["ok"] and r["error"]["code"] == "TILE_NOT_REVEALED"
    r = validate_action(g, "plant", {"x": 12, "y": 0, "crop_kind": "wheat"})
    assert r["error"]["code"] == "INVALID_TARGET"
    r = validate_action(g, "plant", {"x": farm.x, "y": farm.y, "crop_kind": "unobtanium"})
    assert r["error"]["code"] == "UNKNOWN_CROP"


def test_validate_harvest_not_mature():
    g = _make_gs()
    farm = next(t for t in g.map.revealed_tiles() if t.terrain == "farm")
    from core.farm import plant
    plant(g, farm.x, farm.y, "wheat")
    r = validate_action(g, "harvest", {"x": farm.x, "y": farm.y})
    assert r["error"]["code"] == "NOT_MATURE"


def test_validate_trade_directions_and_qty():
    g = _make_gs()
    r = validate_action(g, "trade", {"merchant_id": "farmer_vesh", "direction": "steal",
                                      "item": "wheat", "qty": 1})
    assert r["error"]["code"] == "INVALID_DIRECTION"
    r = validate_action(g, "trade", {"merchant_id": "farmer_vesh", "direction": "sell",
                                      "item": "wheat", "qty": -1})
    assert r["error"]["code"] == "INVALID_AMOUNT"
    r = validate_action(g, "trade", {"merchant_id": "nope", "direction": "sell",
                                      "item": "wheat", "qty": 1})
    assert r["error"]["code"] == "MERCHANT_NOT_PRESENT"


def test_validate_reveal():
    g = _make_gs()
    r = validate_action(g, "reveal", {"quadrant": "north_west"})
    assert r["error"]["code"] == "INVALID_TARGET"
    r = validate_action(g, "reveal", {"quadrant": "top_left"})
    assert r["error"]["code"] == "QUADRANT_ALREADY_REVEALED"
    # 无道具
    r = validate_action(g, "reveal", {"quadrant": "top_right"})
    assert r["error"]["code"] == "INSUFFICIENT_INVENTORY"


def test_validate_end_turn_always_ok():
    g = _make_gs()
    r = validate_action(g, "end_turn", {})
    assert r["ok"] is True


def test_hint_present_on_invalid_target():
    g = _make_gs()
    r = validate_action(g, "plant", {"x": 6, "y": 6, "crop_kind": "wheat"})
    assert "hint" in r["error"] and isinstance(r["error"]["hint"], list)