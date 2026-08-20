import copy
import json
import os
import tempfile

from core.game import Game


def test_new_save_load_continuity(seed):
    with tempfile.TemporaryDirectory() as d:
        save = os.path.join(d, "save.json")
        g1 = Game.new(seed, save_path=save)
        o1 = g1.observe()
        assert o1["turn"] == 1 and o1["money"] == 80
        farm = next(t for t in g1.state.map.revealed_tiles() if t.terrain == "farm")
        r1 = g1.execute(json.dumps({"schema_v": 1, "action": "plant",
                                    "args": {"x": farm.x, "y": farm.y, "crop_kind": "wheat"}}))
        assert r1["ok"] is True
        g2 = Game.load(save)
        assert g2.state.turn == g1.state.turn
        assert g2.state.map.tile(farm.x, farm.y).crop is not None
        assert g2.state.rng.to_dict() == g1.state.rng.to_dict()


def test_bad_input_returns_error_no_side_effect(seed):
    with tempfile.TemporaryDirectory() as d:
        save = os.path.join(d, "save.json")
        g = Game.new(seed, save_path=save)
        before = copy.deepcopy(g.state.to_dict())
        r = g.execute("# not json")
        assert r["ok"] is False and r["error"]["code"] == "PARSE_ERROR"
        assert g.state.to_dict() == before


def test_observe_schema_shape(seed):
    with tempfile.TemporaryDirectory() as d:
        g = Game.new(seed, save_path=os.path.join(d, "s.json"))
        o = g.observe()
        assert o["schema_v"] == 1 and o["map"]["size"] == 10
        assert "plant" in o["legal_actions"] and o["action_points_total"] == 4


def test_internal_error_rollback(seed):
    """If turn.execute_action somehow raises, we roll back cleanly."""
    with tempfile.TemporaryDirectory() as d:
        save = os.path.join(d, "save.json")
        g = Game.new(seed, save_path=save)
        before = copy.deepcopy(g.state.to_dict())
        # 注入一个会抛异常的场景：mock turn.execute_action
        from core import turn as _turn
        original = _turn.execute_action

        def boom(gs, action, args):
            raise RuntimeError("simulated crash")

        _turn.execute_action = boom
        try:
            r = g.execute(json.dumps({"schema_v": 1, "action": "end_turn", "args": {}}))
            assert r["ok"] is False and r["error"]["code"] == "INTERNAL_ERROR"
            assert g.state.to_dict() == before
        finally:
            _turn.execute_action = original