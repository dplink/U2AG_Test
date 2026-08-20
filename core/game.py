import copy
import json
import pathlib
from dataclasses import dataclass

from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map
from core import turn, economy
from protocol.feedback import EventsLog
from protocol import actions, state


SAVE_VERSION = 1
START_MONEY = 80
START_INVENTORY = {"wheat_seed": 4}
DEFAULT_SAVE = pathlib.Path("save.json")
_CONTENT_DIR = pathlib.Path(__file__).resolve().parent.parent / "content"


@dataclass
class Content:
    crops: dict
    crops_meta: dict
    terrain: dict
    items: dict
    merchants: dict
    merchants_meta: dict

    @property
    def ap_per_turn(self):
        return int(self.crops_meta.get("action_points_per_turn", 4))

    def find_item_by_effect(self, effect):
        for k, v in self.items.items():
            if v.get("effect") == effect:
                return k
        raise KeyError(effect)


def load_content():
    def _r(n):
        return json.loads((_CONTENT_DIR / n).read_text(encoding="utf-8"))

    crops = _r("crops.json")
    merch = _r("merchants.json")
    return Content(
        crops={k: v for k, v in crops.items() if not k.startswith("_")},
        crops_meta=crops.get("_meta", {}),
        terrain={k: v for k, v in _r("terrain.json").items() if not k.startswith("_")},
        items={k: v for k, v in _r("items.json").items() if not k.startswith("_")},
        merchants={k: v for k, v in merch.items() if not k.startswith("_")},
        merchants_meta=merch.get("_meta", {}),
    )


class GameState:
    def __init__(self, content, rng, game_map):
        self.content = content
        self.rng = rng
        self.map = game_map
        self.turn = 1
        self.money = START_MONEY
        self.inventory = dict(START_INVENTORY)
        self.action_points_used = 0
        self.merchants_today = []
        self.purchased_reveals = 0
        self.events = EventsLog()

    def to_dict(self):
        return {
            "version": SAVE_VERSION,
            "seed": self.rng.seed,
            "rng": self.rng.to_dict(),
            "turn": self.turn,
            "money": self.money,
            "inventory": self.inventory,
            "action_points_used": self.action_points_used,
            "merchants_today": self.merchants_today,
            "purchased_reveals": self.purchased_reveals,
            "map": self.map.to_dict(),
            "events": self.events.to_dict(),
        }

    @classmethod
    def from_dict(cls, d, content):
        from core.farm import Crop

        rng = Rng.from_dict(d["rng"])
        tiles = {(t["x"], t["y"]): t for t in d["map"]["tiles"]}
        m = Map(d["map"]["size"], generate_terrain(d["map"]["size"], Rng(d["seed"])))
        for (x, y), td in tiles.items():
            m.tile(x, y).revealed = True
            if td.get("crop"):
                m.tile(x, y).crop = Crop.from_dict(td["crop"])
        for q in d["map"].get("revealed_quadrants", []):
            m.revealed_quadrants.add(q)
        gs = cls(content, rng, m)
        gs.turn = d["turn"]
        gs.money = d["money"]
        gs.inventory = d["inventory"]
        gs.action_points_used = d.get("action_points_used", 0)
        gs.merchants_today = d["merchants_today"]
        gs.purchased_reveals = d.get("purchased_reveals", 0)
        gs.events = EventsLog.from_dict(d.get("events", {"events": []}))
        return gs


class Game:
    def __init__(self, content, gs, save_path):
        self.content = content
        self.state = gs
        self.save_path = pathlib.Path(save_path)
        self._last_saved = copy.deepcopy(gs)

    @classmethod
    def new(cls, seed, save_path=DEFAULT_SAVE, content=None):
        content = content or load_content()
        rng = Rng(seed)
        m = Map(10, generate_terrain(10, rng))
        m.reveal_quadrant("top_left")
        gs = GameState(content, rng, m)
        gs.merchants_today = economy.sample_merchants(gs)
        game = cls(content, gs, save_path)
        game._persist()
        return game

    @classmethod
    def load(cls, save_path=DEFAULT_SAVE, content=None):
        content = content or load_content()
        d = json.loads(pathlib.Path(save_path).read_text(encoding="utf-8"))
        return cls(content, GameState.from_dict(d, content), save_path)

    def observe(self):
        return state.build_observation(self.state)

    def execute(self, raw):
        try:
            parsed = actions.parse_decision_frame(raw)
            if not parsed["ok"]:
                return parsed
            frame = parsed["frame"]
            val = actions.validate_action(self.state, frame["action"], frame["args"])
            if not val["ok"]:
                return val
            turn.execute_action(self.state, frame["action"], val["args"])
            self._persist()
            self._last_saved = copy.deepcopy(self.state)
            ap_total = int(self.state.content.ap_per_turn)
            return {
                "ok": True,
                "turn": self.state.turn,
                "action": frame["action"],
                "action_points_left": max(0, ap_total - self.state.action_points_used),
                "events": self.state.events.recent(8),
            }
        except Exception as e:
            self._rollback()
            return {
                "ok": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": str(e),
                    "hint": ["已安全回滚到上一回合存档"],
                },
            }

    def _persist(self):
        self.save_path.write_text(
            json.dumps(self.state.to_dict(), ensure_ascii=False),
            encoding="utf-8",
        )

    def _rollback(self):
        if self._last_saved is not None:
            self.state = copy.deepcopy(self._last_saved)
            try:
                self._persist()
            except Exception:
                pass