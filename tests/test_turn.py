from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map
from core.farm import plant
from core.turn import end_turn, execute_action
from protocol.feedback import EventsLog


def make_game():
    class Content:
        crops = {"wheat": {"grows_turns": 3}}
        crops_meta = {"retain_turns_default": 3}
        merchants = {"farmer_vesh": {}, "blacksmith": {}}
        merchants_meta = {"max_merchants_per_turn": 2, "buy_discount_base": 0.75}
        items = {"reveal_quadrant": {"effect": "reveal_quadrant"}}
        ap_per_turn = 4

        def find_item_by_effect(self, effect):
            for k, v in self.items.items():
                if v.get("effect") == effect:
                    return k
            raise KeyError(effect)

    class G:
        pass

    g = G()
    g.content = Content()
    g.rng = Rng(9)
    g.map = Map(10, generate_terrain(10, Rng(111)))
    g.map.reveal_quadrant("top_left")
    g.turn = 1
    g.inventory = {"wheat_seed": 2}
    g.action_points_used = 2
    g.merchants_today = []
    g.purchased_reveals = 0
    g.events = EventsLog()
    return g


def test_end_turn_advances_and_resets():
    g = make_game()
    tile = next(t for t in g.map.revealed_tiles() if t.terrain == "farm")
    plant(g, tile.x, tile.y, "wheat")
    end_turn(g)
    assert g.turn == 2 and g.action_points_used == 0
    assert tile.crop.grown_at == 2
    assert len(g.merchants_today) <= 2 and g.merchants_today


def test_reveal_consumes_item():
    g = make_game()
    g.inventory["reveal_quadrant"] = 1
    result = execute_action(g, "reveal", {"quadrant": "top_right"})
    assert g.map.is_revealed(5, 0) is True and "top_right" in g.map.revealed_quadrants
    assert "reveal_quadrant" not in g.inventory
    assert g.purchased_reveals == 1
    assert result is None


def test_execute_action_bumps_ap():
    g = make_game()
    farm_tile = next(t for t in g.map.revealed_tiles() if t.terrain == "farm")
    execute_action(g, "plant", {"x": farm_tile.x, "y": farm_tile.y, "crop_kind": "wheat"})
    assert g.action_points_used == 3
    assert g.map.tile(farm_tile.x, farm_tile.y).crop is not None