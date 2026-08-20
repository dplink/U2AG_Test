"""Constant-size per-turn observation snapshot (schema v1)."""
from protocol.schema import SCHEMA_VERSION, IMPLEMENTED_ACTIONS


def _merchant_rows(gs):
    """在场商人的报价明细，让 agent 能知情交易。"""
    content = gs.content
    merchants = getattr(content, "merchants", {}) or {}
    rows = []
    for mid in gs.merchants_today:
        m = merchants.get(mid, {})
        rows.append({
            "id": mid,
            "display": m.get("display", mid),
            "buys": dict(m.get("buys", {}) or {}),
            "sells": dict(m.get("sells", {}) or {}),
            "rarity": m.get("rarity", "common"),
        })
    return rows


def _crop_prices(gs):
    """作物参考价，供 agent 理性选种。"""
    content = gs.content
    crops = getattr(content, "crops", {}) or {}
    out = {}
    for ck, cv in crops.items():
        out[ck] = {
            "display": cv.get("display", ck),
            "grows_turns": cv.get("grows_turns"),
            "seed_buy": cv.get("seed_buy"),
            "sell": cv.get("sell"),
            "retain_turns": cv.get("retain_turns"),
        }
    return out


def _story_hints(gs):
    """渐进式目标引导：攒钱 → 买开图道具 → 解锁新象限。"""
    from core.map_ import QUADRANTS
    content = gs.content
    items = getattr(content, "items", {}) or {}
    # 指向最便宜、当前即可达的开图道具作为第一个目标
    reveal_price = None
    for v in items.values():
        if v.get("effect") == "reveal_quadrant":
            p = v.get("price")
            if p is not None and (reveal_price is None or p < reveal_price):
                reveal_price = p
    total = len(QUADRANTS)
    unlocked = len(gs.map.revealed_quadrants)
    misses = total - unlocked
    hints = []
    if misses and reveal_price is not None:
        if gs.money < reveal_price:
            hints.append(
                f"[目标] 已解锁 {unlocked}/{total} 象限；攒够 {reveal_price} 金币买『开图道具』"
                f"解锁新象限——卖作物、挑报更高的商人在场时出货。当前金币 {gs.money}。"
            )
        else:
            hints.append(
                f"[目标] 资金已足够（{gs.money} ≥ {reveal_price}）！可在场商人处 buy "
                f"reveal_quadrant，再用 reveal 解锁一个未开象限。"
            )
    hints.append("plant / harvest / trade / reveal 各耗 1 行动点；end_turn 结束本回合并结算作物生长。")
    return hints


def build_observation(gs):
    tiles = []
    for t in gs.map.revealed_tiles():
        entry = {"x": t.x, "y": t.y, "terrain": t.terrain, "revealed": True}
        if t.crop is not None:
            entry["crop"] = {
                "kind": t.crop.kind,
                "grown_at": t.crop.grown_at,
                "matures_at": t.crop.matures_at,
            }
        tiles.append(entry)
    ap_total = int(getattr(gs.content, "ap_per_turn", 4))
    ap_left = max(0, ap_total - gs.action_points_used)
    return {
        "schema_v": SCHEMA_VERSION,
        "turn": gs.turn,
        "money": gs.money,
        "action_points_used": gs.action_points_used,
        "action_points_total": ap_total,
        "action_points_left": ap_left,
        "inventory": dict(gs.inventory),
        "map": {
            "size": gs.map.size,
            "size_x": gs.map.size,
            "size_y": gs.map.size,
            "revealed": [[t.x, t.y] for t in gs.map.revealed_tiles()],
            "tiles": tiles,
        },
        "merchants_today": list(gs.merchants_today),
        "merchants": _merchant_rows(gs),
        "crops": _crop_prices(gs),
        "events": gs.events.recent(8),
        "legal_actions": list(IMPLEMENTED_ACTIONS),
        "story_hints": _story_hints(gs),
    }