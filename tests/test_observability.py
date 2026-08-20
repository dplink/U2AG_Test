import json
import os
import tempfile

from core.game import Game


def _mk(save):
    return Game.new(20260818, save_path=save)


def test_observation_exposes_merchant_quotes(seed):
    with tempfile.TemporaryDirectory() as d:
        g = _mk(os.path.join(d, "s.json"))
        o = g.observe()
        assert o["merchants_today"], "首回合应有在场商人"
        assert isinstance(o["merchants"], list) and len(o["merchants"]) == len(o["merchants_today"])
        for m in o["merchants"]:
            assert {"id", "display", "buys", "sells"} <= set(m)
            # 至少一个商人有小麦报价信息，方便 agent 知情交易
    farmer = next((m for m in o["merchants"] if m["id"] in ("farmer_vesh", "blacksmith")), None)
    assert farmer and isinstance(farmer["buys"], dict) and isinstance(farmer["sells"], dict)


def test_observation_exposes_crop_reference_prices(seed):
    with tempfile.TemporaryDirectory() as d:
        o = _mk(os.path.join(d, "s.json")).observe()
        assert "crops" in o and "wheat" in o["crops"]
        wheat = o["crops"]["wheat"]
        assert wheat["sell"] == 15 and wheat["seed_buy"] == 5
        assert "grows_turns" in wheat and "display" in wheat


def test_observation_exposes_action_points_left(seed):
    with tempfile.TemporaryDirectory() as d:
        g = _mk(os.path.join(d, "s.json"))
        o = g.observe()
        assert "action_points_left" in o
        assert o["action_points_left"] == o["action_points_total"] - o["action_points_used"]
        # 执行一次 plant 后剩余 AP 减少
        farm = next(t for t in g.state.map.revealed_tiles() if t.terrain == "farm")
        g.execute(json.dumps({"schema_v": 1, "action": "plant",
                              "args": {"x": farm.x, "y": farm.y, "crop_kind": "wheat"}}))
        o2 = g.observe()
        assert o2["action_points_left"] == o["action_points_left"] - 1


def test_execute_response_has_action_points_left(seed):
    with tempfile.TemporaryDirectory() as d:
        g = _mk(os.path.join(d, "s.json"))
        farm = next(t for t in g.state.map.revealed_tiles() if t.terrain == "farm")
        r = g.execute(json.dumps({"schema_v": 1, "action": "plant",
                                  "args": {"x": farm.x, "y": farm.y, "crop_kind": "wheat"}}))
        assert r["ok"] is True and "action_points_left" in r
        assert r["action_points_left"] == 3


def test_story_hints_guide_progression(seed):
    with tempfile.TemporaryDirectory() as d:
        o = _mk(os.path.join(d, "s.json")).observe()
        assert isinstance(o["story_hints"], list) and len(o["story_hints"]) >= 1
        joined = "\n".join(o["story_hints"])
        # 开局钱(80) < 开图道具(120)，应引导攒钱买最便宜的开图道具
        assert "开图" in joined and "金币" in joined
        assert "120" in joined, "应指向最便宜的 reveal_quadrant(120) 而非 plus(400)"