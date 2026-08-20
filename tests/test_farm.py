from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map
from core.farm import plant, harvest, advance_growth
from protocol.feedback import EventsLog


def first_farm_tile(m):
    for t in m.revealed_tiles():
        if t.terrain == "farm" and t.crop is None:
            return t.x, t.y
    raise AssertionError("no revealed empty farm tile")


def make_game_at():
    class Content:
        crops = {"wheat": {"grows_turns": 3}}
        crops_meta = {"retain_turns_default": 3}

    class G:
        pass

    g = G()
    g.content = Content()
    g.map = Map(10, generate_terrain(10, Rng(20260818)))
    g.map.reveal_quadrant("top_left")
    g.inventory = {"wheat_seed": 4}
    g.turn = 1
    g.events = EventsLog()
    return g


def test_plant_consumes_seed_and_sets_crop():
    g = make_game_at()
    x, y = first_farm_tile(g.map)
    plant(g, x, y, "wheat")
    assert g.inventory["wheat_seed"] == 3
    c = g.map.tile(x, y).crop
    assert c.kind == "wheat"
    assert c.grown_at == 1
    assert c.matures_at == 4  # 1 + 3


def test_growth_maturity_harvest():
    g = make_game_at()
    x, y = first_farm_tile(g.map)
    plant(g, x, y, "wheat")
    for _ in range(3):
        advance_growth(g)
        g.turn += 1
    c = g.map.tile(x, y).crop
    assert c.mature() is True
    assert c.wilted(3) is False
    harvest(g, x, y)
    assert g.inventory["wheat"] == 1
    assert g.map.tile(x, y).crop is None


def test_wither_after_retain_turns():
    g = make_game_at()
    x, y = first_farm_tile(g.map)
    plant(g, x, y, "wheat")  # matures_at = 4, wilts_at = 4 + 3 = 7
    for _ in range(9):
        advance_growth(g)
    assert g.map.tile(x, y).crop is None  # withered away