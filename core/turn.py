"""Turn engine: action dispatch + end-of-turn settlement."""
from core import farm, economy


def execute_action(game, action, args):
    if action == "end_turn":
        return end_turn(game)
    game.action_points_used += 1
    handler = {
        "plant": lambda g, a: farm.plant(g, a["x"], a["y"], a["crop_kind"]),
        "harvest": lambda g, a: farm.harvest(g, a["x"], a["y"]),
        "trade": lambda g, a: economy.trade(g, a["merchant_id"], a["direction"], a["item"], a["qty"]),
        "reveal": _reveal,
    }
    return handler[action](game, args)


def _reveal(game, args):
    q = args["quadrant"]
    item = game.content.find_item_by_effect("reveal_quadrant")
    game.inventory[item] -= 1
    if game.inventory[item] <= 0:
        del game.inventory[item]
    game.map.reveal_quadrant(q)
    game.purchased_reveals += 1
    game.events.record(game.turn, "reveal", quadrant=q, item=item)


def end_turn(game):
    farm.advance_growth(game)
    game.turn += 1
    game.action_points_used = 0
    game.merchants_today = economy.sample_merchants(game)
    game.events.record(game.turn, "end_turn")
    return [ev for ev in game.events.recent(1)]