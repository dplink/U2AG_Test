import copy
import itertools
import json
import os
import random
import tempfile

from core.game import Game


def _inputs():
    rnd = random.Random(12345)
    seeds = [
        "",
        "not json",
        "[]",
        '"str"',
        "null",
        "{}",
        '{"schema_v":1,"action":"plant","args":{"x":999,"y":-1}}',
        '{"schema_v":"1","action":"end_turn","args":{}}',
        '{"schema_v":1,"action":"trade","args":{"qty":-3}}',
        '{"schema_v":1,"action":"reveal","args":{"quadrant":"x"}}',
        '{"' + "a" * 5000 + '":1}',
        '{"schema_v":1,"action":123,"args":{}}',
    ]
    yield from seeds
    acts = ["plant", "harvest", "trade", "reveal", "end_turn"]
    for _ in range(300):
        frame = {"schema_v": 1, "action": rnd.choice(acts), "args": {}}
        if rnd.random() < 0.3:
            frame["args"] = {
                "x": rnd.randint(-5, 15),
                "y": rnd.randint(-5, 15),
                "crop_kind": rnd.choice(["wheat", "zzz", 4]),
            }
        elif rnd.random() < 0.2:
            frame["args"] = {
                "merchant_id": rnd.choice(["farmer_vesh", "nope"]),
                "direction": rnd.choice(["buy", "sell", "x"]),
                "item": rnd.choice(["wheat", "ore"]),
                "qty": rnd.randint(-4, 20),
            }
        elif rnd.random() < 0.1:
            frame["args"] = {"quadrant": rnd.choice(["top_left", "mars"])}
        if rnd.random() < 0.15:
            frame["schema_v"] = rnd.choice([0, 2, "1", None])
        yield json.dumps(frame)


def test_fuzz_never_raises_and_state_consistent(seed):
    with tempfile.TemporaryDirectory() as d:
        g = Game.new(seed, save_path=os.path.join(d, "s.json"))
        for raw in itertools.islice(_inputs(), 400):
            before = copy.deepcopy(g.state.to_dict())
            res = g.execute(raw)
            assert isinstance(res, dict)
            if res["ok"]:
                assert "turn" in res
            else:
                assert isinstance(res.get("error", {}).get("code"), str)
                assert g.state.to_dict() == before
            d2 = g.state.to_dict()
            assert isinstance(d2["rng"]["state"], int)
            assert 0 <= d2["rng"]["state"] < 2**32


def test_ok_paths_advance_cleanly(seed):
    with tempfile.TemporaryDirectory() as d:
        g = Game.new(seed, save_path=os.path.join(d, "s.json"))
        for _ in range(40):
            r = g.execute(json.dumps({"schema_v": 1, "action": "end_turn", "args": {}}))
            assert r["ok"] is True
        assert g.state.turn == 41