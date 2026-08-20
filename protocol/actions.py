"""Layer-1 guardrail: parse + validate any instruction into a controlled response."""
import json
from protocol import schema


def error(code, message, hint=None):
    return {"ok": False, "error": {"code": code, "message": message, "hint": hint or []}}


def parse_decision_frame(raw):
    if not isinstance(raw, str):
        raw = json.dumps(raw)
    try:
        obj = json.loads(raw)
    except Exception:
        return error("PARSE_ERROR", "无法解析为 JSON 决策帧",
                     ['参考: {"schema_v":1,"action":"end_turn","args":{}}'])
    if not isinstance(obj, dict):
        return error("PARSE_ERROR", "决策帧必须是 JSON 对象")
    if obj.get("schema_v") != schema.SCHEMA_VERSION:
        return error("INVALID_SCHEMA", f"schema_v 应为 {schema.SCHEMA_VERSION}")
    action = obj.get("action")
    if not isinstance(action, str) or not action:
        return error("INVALID_ACTION", "缺少 action 字段")
    if action not in schema.IMPLEMENTED_ACTIONS:
        if action in schema.KNOWN_BUT_NOT_IMPLEMENTED:
            return error("NOT_IMPLEMENTED", f"动作 {action} 尚未在 MVP 实现",
                         [f"可尝试: {', '.join(schema.IMPLEMENTED_ACTIONS)}"])
        return error("UNKNOWN_ACTION", f"未知动作: {action}",
                     [f"合法动作: {', '.join(schema.IMPLEMENTED_ACTIONS)}"])
    args = obj.get("args") or {}
    if not isinstance(args, dict):
        return error("INVALID_ARGS", "args 必须是对象")
    return {"ok": True, "frame": {"schema_v": obj["schema_v"], "action": action, "args": args}}


def _int_arg(args, key):
    val = args.get(key)
    try:
        return int(val) if val is not None else None
    except (TypeError, ValueError):
        return None


def _in_bounds(gs, x, y):
    return 0 <= x < gs.map.size and 0 <= y < gs.map.size


def validate_action(gs, action, args):
    from core.map_ import QUADRANTS
    ap = gs.content.ap_per_turn
    if action != "end_turn" and gs.action_points_used >= ap:
        return error("NO_ACTION_POINTS", "行动点已用尽，请 end_turn", ["可 end_turn 进入下一回合"])
    if action == "end_turn":
        return {"ok": True, "args": args}
    if action == "plant":
        x, y, crop_kind = _int_arg(args, "x"), _int_arg(args, "y"), args.get("crop_kind")
        if not _in_bounds(gs, x if x is not None else -1, y if y is not None else -1):
            return error("INVALID_TARGET", "坐标越界")
        if not gs.map.is_revealed(x, y):
            return error("TILE_NOT_REVEALED", "迷雾未解锁，无法操作")
        t = gs.map.tile(x, y)
        if t.terrain != "farm":
            near = gs.map.nearest_revealed(x, y, lambda e: e.terrain == "farm")
            return error("INVALID_TARGET", f"该地格不是耕地 (terrain={t.terrain})",
                         [f"可尝试最近耕地: {list(near) if near else '无'}"])
        if crop_kind not in gs.content.crops:
            return error("UNKNOWN_CROP", f"未知作物: {crop_kind}",
                         [f"可用: {', '.join(gs.content.crops)}"])
        if t.crop is not None:
            return error("TILE_OCCUPIED", "该格已有作物，请先收获")
        seed = f"{crop_kind}_seed"
        if gs.inventory.get(seed, 0) < 1:
            return error("INSUFFICIENT_INVENTORY", f"缺少 {seed}", [f"可向商人 buy {seed}"])
        return {"ok": True, "args": {"x": x, "y": y, "crop_kind": crop_kind}}
    if action == "harvest":
        x, y = _int_arg(args, "x"), _int_arg(args, "y")
        if not _in_bounds(gs, x if x is not None else -1, y if y is not None else -1):
            return error("INVALID_TARGET", "坐标越界")
        if not gs.map.is_revealed(x, y):
            return error("TILE_NOT_REVEALED", "该格未揭示")
        t = gs.map.tile(x, y)
        if t.crop is None:
            return error("NOTHING_TO_HARVEST", "该格没有作物")
        if not t.crop.mature():
            return error("NOT_MATURE", f"{t.crop.kind} 尚未成熟")
        return {"ok": True, "args": {"x": x, "y": y}}
    if action == "trade":
        mid, direction, item = args.get("merchant_id"), args.get("direction"), args.get("item")
        qty = _int_arg(args, "qty")
        if qty is None or qty < 1:
            return error("INVALID_AMOUNT", "qty 必须是正整数")
        if direction not in ("buy", "sell"):
            return error("INVALID_DIRECTION", "direction 只能是 buy/sell")
        if mid not in gs.merchants_today:
            return error("MERCHANT_NOT_PRESENT", f"商人 {mid} 今天不在",
                         [f"今日: {', '.join(gs.merchants_today)}"])
        m = gs.content.merchants[mid]
        table = m.get("buys") if direction == "sell" else m.get("sells")
        if item not in (table or {}):
            return error("INVALID_ITEM", f"{mid} {direction} 不收 {item}",
                         [f"支持: {', '.join(table or {})}"])
        if direction == "sell" and gs.inventory.get(item, 0) < qty:
            return error("INSUFFICIENT_INVENTORY", "库存不足")
        if direction == "buy":
            from core.economy import sell_price
            if gs.money < sell_price(gs, mid, item) * qty:
                return error("INSUFFICIENT_MONEY", "金币不足购买")
        return {"ok": True, "args": {"merchant_id": mid, "direction": direction,
                                     "item": item, "qty": qty}}
    if action == "reveal":
        q = args.get("quadrant")
        if q not in QUADRANTS:
            return error("INVALID_TARGET", f"未知象限: {q}", [f"象限: {', '.join(QUADRANTS)}"])
        if q in gs.map.revealed_quadrants:
            return error("QUADRANT_ALREADY_REVEALED", f"{q} 已解锁")
        item = gs.content.find_item_by_effect("reveal_quadrant")
        if gs.inventory.get(item, 0) < 1:
            return error("INSUFFICIENT_INVENTORY", "需要开图道具", ["可向商人 buy 后 reveal"])
        return {"ok": True, "args": {"quadrant": q}}
    return error("NOT_IMPLEMENTED", f"动作 {action} 未实现")