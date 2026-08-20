"""Merchant sampling, price-spread trading, discount buying."""


def _discount(game, mid):
    m = game.content.merchants[mid]
    return m["buy_discount"] if "buy_discount" in m else game.content.merchants_meta.get("buy_discount_base", 0.75)


def buy_price(game, mid, item):
    """Player-facing price when SELLING to a merchant (they buy at a discount)."""
    base = game.content.merchants[mid]["buys"][item]
    return int(round(base * _discount(game, mid)))


def sell_price(game, mid, item):
    """Player-facing price when BUYING from a merchant (face value)."""
    return int(game.content.merchants[mid]["sells"][item])


def sample_merchants(game, k=None):
    meta = game.content.merchants_meta
    k = k or meta.get("max_merchants_per_turn", 2)
    ids = list(game.content.merchants)
    return game.rng.shuffle(ids)[:k]


def trade(game, mid, direction, item, qty):
    if direction == "sell":
        price = buy_price(game, mid, item)
        gain = price * qty
        game.money += gain
        game.inventory[item] -= qty
        if game.inventory[item] <= 0:
            del game.inventory[item]
        game.events.record(game.turn, "trade", merchant=mid, direction="sell", item=item, qty=qty, delta=gain)
    else:
        price = sell_price(game, mid, item)
        cost = price * qty
        game.money -= cost
        game.inventory[item] = game.inventory.get(item, 0) + qty
        game.events.record(game.turn, "trade", merchant=mid, direction="buy", item=item, qty=qty, delta=-cost)