import json
import os
import tempfile

from core.game import Game


def test_full_positive_loop(seed):
    with tempfile.TemporaryDirectory() as d:
        save = os.path.join(d, "s.json")
        g = Game.new(seed, save_path=save)
        tile = next(t for t in g.state.map.revealed_tiles()
                    if t.terrain == "farm" and t.crop is None)
        x, y = tile.x, tile.y

        def act(a, args):
            r = g.execute(json.dumps({"schema_v": 1, "action": a, "args": args}))
            assert r["ok"] is True, r
            return r

        act("plant", {"x": x, "y": y, "crop_kind": "wheat"})
        for _ in range(3):
            act("end_turn", {})
        assert g.state.map.tile(x, y).crop.mature()
        act("harvest", {"x": x, "y": y})
        assert g.state.inventory["wheat"] == 1

        sold = False
        for _ in range(10):
            mid = next(
                (m for m in g.state.merchants_today
                 if "wheat" in g.content.merchants[m].get("buys", {})),
                None,
            )
            if mid is not None and g.state.inventory.get("wheat", 0) >= 1:
                act("trade", {"merchant_id": mid, "direction": "sell",
                              "item": "wheat", "qty": 1})
                sold = True
                break
            else:
                act("end_turn", {})
        assert sold, "应在若干回合内遇到收小麦的商人"

        # 攒钱买开图道具并开图（等商人有售且钱够）
        revealed = False
        for _ in range(30):
            mid = next(
                (m for m in g.state.merchants_today
                 if "reveal_quadrant" in g.content.merchants[m].get("sells", {})
                 and g.state.money >= g.content.merchants[m]["sells"]["reveal_quadrant"]),
                None,
            )
            if mid is not None:
                act("trade", {"merchant_id": mid, "direction": "buy",
                              "item": "reveal_quadrant", "qty": 1})
                act("reveal", {"quadrant": "top_right"})
                assert g.state.map.is_revealed(5, 0) is True
                revealed = True
                break
            # 继续种小麦攒钱
            free_farms = [t for t in g.state.map.revealed_tiles()
                          if t.terrain == "farm" and t.crop is None]
            if free_farms and g.state.inventory.get("wheat_seed", 0) > 0 \
                    and g.state.action_points_used < g.content.ap_per_turn - 1:
                t = free_farms[0]
                act("plant", {"x": t.x, "y": t.y, "crop_kind": "wheat"})
            # 收成熟的
            for t in g.state.map.revealed_tiles():
                if t.terrain == "farm" and t.crop and t.crop.mature():
                    act("harvest", {"x": t.x, "y": t.y})
            # 能卖就卖
            if g.state.inventory.get("wheat", 0) > 0:
                sell_mid = next(
                    (m for m in g.state.merchants_today
                     if "wheat" in g.content.merchants[m].get("buys", {})),
                    None,
                )
                if sell_mid is not None:
                    act("trade", {"merchant_id": sell_mid, "direction": "sell",
                                  "item": "wheat", "qty": g.state.inventory["wheat"]})
            act("end_turn", {})
        assert revealed, "应在 30 回合内攒够钱买到开图道具并解锁右上象限"


def test_determinism_same_seed(seed):
    """同 seed 两次新档，观察快照第 1 回合 + 执行相同指令后结果一致。"""
    results = []
    for _ in range(2):
        with tempfile.TemporaryDirectory() as d:
            save = os.path.join(d, "s.json")
            g = Game.new(seed, save_path=save)
            r = g.execute(json.dumps({"schema_v": 1, "action": "end_turn", "args": {}}))
            results.append((g.state.to_dict(), r))
    # 对比完整状态字典
    assert results[0][0] == results[1][0]
    assert results[0][1]["turn"] == results[1][1]["turn"]