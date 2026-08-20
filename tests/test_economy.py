from core.rng import Rng
from core.economy import buy_price, sell_price, trade, sample_merchants
from protocol.feedback import EventsLog


def make_game():
    class Content:
        crops = {"wheat": {"grows_turns": 3, "sell": 15, "seed_buy": 5}}
        crops_meta = {}
        merchants = {
            "farmer_vesh": {
                "buys": {"wheat": 15},
                "sells": {"wheat_seed": 5, "reveal_quadrant": 120},
                "buy_discount": 0.8,
            }
        }
        merchants_meta = {
            "buy_discount_base": 0.75,
            "buy_discount_high": 0.9,
            "max_merchants_per_turn": 2,
        }
        ap_per_turn = 4

    class G:
        pass

    g = G()
    g.content = Content()
    g.rng = Rng(1)
    g.money = 80
    g.inventory = {"wheat": 8, "wheat_seed": 4}
    g.merchants_today = ["farmer_vesh"]
    g.turn = 3
    g.events = EventsLog()
    return g


def test_discounted_buy_price():
    assert buy_price(make_game(), "farmer_vesh", "wheat") == 12


def test_sell_price_is_face():
    assert sell_price(make_game(), "farmer_vesh", "wheat_seed") == 5


def test_trade_sell_and_buy():
    g = make_game()
    trade(g, "farmer_vesh", "sell", "wheat", 2)
    assert g.money == 80 + 24 and g.inventory["wheat"] == 6
    trade(g, "farmer_vesh", "buy", "wheat_seed", 2)
    assert g.money == 80 + 24 - 10 and g.inventory["wheat_seed"] == 6


def test_sample_merchants():
    g = make_game()
    s = sample_merchants(g)
    assert len(s) <= 2 and len(set(s)) == len(s)


def test_merchant_absent_buy_price():
    g = make_game()
    try:
        buy_price(g, "blacksmith", "wheat")
        assert False, "should raise for unknown merchant"
    except KeyError:
        pass