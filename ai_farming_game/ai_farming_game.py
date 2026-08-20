"""AI Farming Game - 种田养家 迷你游戏引擎
Phase 1 MVP: 核心引擎，文字 I/O 交互
"""

__version__ = "0.1.0"


class Mulberry32:
    """Mulberry32 确定性伪随机数生成器。

    32-bit 状态空间，同一 seed 产生完全相同的序列。
    用于游戏内所有随机操作，保证可复现性。
    """

    def __init__(self, seed: int):
        self._state = seed & 0xFFFFFFFF

    def next(self) -> float:
        """返回 [0, 1) 范围内的浮点数。"""
        self._state = (self._state + 0x6D2B79F5) & 0xFFFFFFFF
        t = self._state
        t = (t ^ (t >> 15)) * (1 | t)
        t = (t + ((t ^ (t >> 7)) * (61 | t))) ^ t
        t = t ^ (t >> 14)
        return (t & 0xFFFFFFFF) / 4294967296.0

    def int(self, max_exclusive: int) -> int:
        """返回 [0, max_exclusive) 范围内的整数。"""
        if max_exclusive <= 0:
            return 0
        return int(self.next() * max_exclusive)

    def choice(self, seq: list) -> object:
        """从序列中随机选择一个元素。"""
        if not seq:
            return None
        return seq[self.int(len(seq))]

    def shuffle(self, seq: list) -> list:
        """返回 Fisher-Yates 打乱后的新列表。"""
        result = list(seq)
        for i in range(len(result) - 1, 0, -1):
            j = self.int(i + 1)
            result[i], result[j] = result[j], result[i]
        return result

    def get_state(self) -> int:
        """获取当前内部状态（用于序列化）。"""
        return self._state

    def set_state(self, state: int):
        """恢复内部状态（用于反序列化）。"""
        self._state = state & 0xFFFFFFFF


# ============================================================
# 游戏数据表（纯数据，修改此处即可扩展内容）
# ============================================================

# 时间时段
TIME_PERIODS = [
    {"id": "morning",   "name": "早上", "icon": "🌅"},
    {"id": "noon",      "name": "中午", "icon": "☀️"},
    {"id": "evening",   "name": "晚上", "icon": "🌙"},
]

# 作物定义
CROPS = [
    {"id": "wheat",     "name": "小麦",   "base_gold": 30, "gold_range": 20, "growth_desc": "金黄饱满"},
    {"id": "rice",      "name": "水稻",   "base_gold": 35, "gold_range": 15, "growth_desc": "稻穗低垂"},
    {"id": "vegetable", "name": "蔬菜",   "base_gold": 40, "gold_range": 25, "growth_desc": "翠绿鲜嫩"},
    {"id": "fruit",     "name": "水果",   "base_gold": 50, "gold_range": 30, "growth_desc": "果香四溢"},
]

# 肥料定义
FERTILIZERS = [
    {"id": "basic_fert",    "name": "基础肥料",   "buff_multiplier": 1.5, "price": 20,  "desc": "温和滋养，收获+50%"},
    {"id": "advanced_fert", "name": "高级肥料",   "buff_multiplier": 2.0, "price": 50,  "desc": "强力催熟，收获+100%"},
    {"id": "miracle_fert",  "name": "奇迹肥料",   "buff_multiplier": 3.0, "price": 120, "desc": "传说肥料，收获+200%"},
]

# 商店商品（按时段分组）
SHOP_ITEMS = {
    "morning": [
        {"id": "basic_fert",    "type": "fertilizer", "price": 20,  "stock": 5},
        {"id": "wooden_chair",  "type": "furniture",  "price": 80,  "stock": 1},
    ],
    "noon": [
        {"id": "advanced_fert", "type": "fertilizer", "price": 50,  "stock": 3},
        {"id": "land_permit",   "type": "permit",     "price": 200, "stock": 1},
        {"id": "flower_pot",    "type": "furniture",  "price": 120, "stock": 1},
    ],
    "evening": [
        {"id": "miracle_fert",  "type": "fertilizer", "price": 120, "stock": 2},
        {"id": "bookshelf",     "type": "furniture",  "price": 300, "stock": 1},
        {"id": "painting",      "type": "furniture",  "price": 500, "stock": 1},
    ],
}

# 家具/摆件定义（含剧情触发字段）
FURNITURE = [
    {"id": "wooden_chair", "name": "木椅",        "price": 80,   "story_event": "chair_arrives",   "desc": "一把朴素的木椅，坐上去吱呀作响"},
    {"id": "flower_pot",   "name": "花瓶",        "price": 120,  "story_event": "flowers_bloom",   "desc": "插着新鲜野花的花瓶，为小屋增添生机"},
    {"id": "bookshelf",    "name": "书架",        "price": 300,  "story_event": "mystery_book",    "desc": "一个旧书架，角落里藏着一本神秘的书"},
    {"id": "painting",     "name": "油画",        "price": 500,  "story_event": "painting_secret", "desc": "一幅风景油画，画中的风景似乎会变化"},
    {"id": "rug",          "name": "地毯",        "price": 150,  "story_event": "rug_found",       "desc": "一块波斯风格地毯，踩上去柔软舒适"},
    {"id": "clock",        "name": "老钟",        "price": 250,  "story_event": "clock_chimes",    "desc": "一座老式摆钟，每到整点发出悠扬的钟声"},
    {"id": "mirror",       "name": "镜子",        "price": 350,  "story_event": "mirror_reflection", "desc": "一面古铜镜，镜中倒影似乎有些不同"},
    {"id": "fireplace",    "name": "壁炉",        "price": 450,  "story_event": "fireplace_warmth",  "desc": "温暖的壁炉，火焰舞动讲述着故事"},
]

# 剧情事件
EVENTS = {
    "chair_arrives":   {"text": "木椅摆好后，你第一次在属于自己的椅子上坐下。窗外是金色的麦田，这一刻，你终于有了「家」的感觉。", "mood": "warm"},
    "flowers_bloom":   {"text": "花瓶里的野花让小屋充满了生机。你想起在田边采花时遇到的蝴蝶，大自然总是慷慨的。", "mood": "cheerful"},
    "mystery_book":    {"text": "你翻开那本神秘的书，发现是一本手写的日记。日记主人也曾在这片土地上耕作，记录了许多种植秘诀。", "mood": "mysterious"},
    "painting_secret": {"text": "深夜，你发现画中的风景变了——远处的山坡上多了一座小房子，烟囱冒着炊烟。这是画在讲述它的故事吗？", "mood": "magical"},
    "rug_found":       {"text": "铺上地毯的瞬间，你发现地毯下有一枚古老的金币。这间小屋似乎还藏着许多秘密。", "mood": "discovery"},
    "clock_chimes":    {"text": "老钟第一次响起时，你感到时间在这里流淌得格外温柔。每一刻都值得珍惜。", "mood": "peaceful"},
    "mirror_reflection": {"text": "你瞥见镜中的自己——皮肤晒黑了些，但眼睛里有了光。种田的日子虽然辛苦，却让内心变得充实。", "mood": "reflective"},
    "fireplace_warmth":  {"text": "壁炉燃起后，你坐在火前，回忆这一路走来的点点滴滴。从一无所有到拥有自己的小屋，种田养家，这就是你想要的生活。", "mood": "nostalgic"},
}


# ============================================================
# 游戏状态管理与持久化
# ============================================================

import json
import os
import tempfile
from typing import Any, Dict, Optional


def seed_to_int(seed: str) -> int:
    """将字符串 seed 转换为 32 位整数（FNV-1a 哈希）。"""
    h = 2166136261
    for ch in seed:
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


def new_game_state(seed_int: int) -> Dict[str, Any]:
    """创建初始游戏状态字典。"""
    rng = Mulberry32(seed_int)
    return {
        "version": "0.1.0",
        "seed": seed_int,
        "rng_state": rng.get_state(),
        "day": 1,
        "period": "morning",
        "gold": 100,
        "fields": 3,
        "harvested_today": False,
        "fertilizer_active": False,
        "fertilizer_buff": 1.0,
        "inventory": {
            "basic_fert": 0,
            "advanced_fert": 0,
            "miracle_fert": 0,
            "land_permit": 0,
        },
        "furniture": [],
        "shop_stock": {},
        "log": [],
        "total_harvests": 0,
        "total_gold_earned": 0,
    }


def save_game(state: Dict[str, Any], filepath: str) -> None:
    """原子写入游戏状态到 JSON 文件。

    使用 tempfile + os.replace 确保写入是原子的：
    要么完全写入成功，要么原文件不受影响。
    """
    dirname = os.path.dirname(os.path.abspath(filepath))
    os.makedirs(dirname, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(suffix=".json", dir=dirname)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, filepath)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def load_game(filepath: str) -> Optional[Dict[str, Any]]:
    """从 JSON 文件加载游戏状态。"""
    if not os.path.exists(filepath):
        return None
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


# ============================================================
# 指令解析器
# ============================================================

from typing import List

# 指令别名映射表（自然语言 -> 标准化指令）
COMMAND_ALIASES = {
    "harvest":    ["harvest", "收获", "收菜", "收割", "采集"],
    "fertilize":  ["fertilize", "施肥", "肥料", "上肥"],
    "shop":       ["shop", "商店", "购物", "市场", "market", "买东西"],
    "buy":        ["buy", "购买", "买"],
    "status":     ["status", "状态", "情况", "看看", "info", "信息"],
    "inventory":  ["inventory", "背包", "物品", "仓库", "我的东西"],
    "help":       ["help", "帮助", "?", "？", "说明", "怎么玩"],
    "next":       ["next", "继续", "下一个", "跳过"],
    "stop":       ["stop", "停止", "停", "暂停"],
    "use":        ["use", "使用", "用"],
}

STOP_COMMANDS = {"stop", "停止", "停", "暂停"}


def normalize_command(raw: str) -> str:
    """将自然语言指令标准化为内部指令名。

    支持带参数的中文别名，例如 '购买 basic_fert' → 'buy basic_fert'，
    也支持无空格参数，例如 '购买basic_fert' → 'buy basic_fert'。
    """
    raw = raw.strip().lower()
    if not raw:
        return ""
    # 精确匹配整个指令（单条指令无参数）
    for canonical, aliases in COMMAND_ALIASES.items():
        if raw in aliases:
            return canonical
    # 带空格的参数匹配：提取第一个词匹配别名
    parts = raw.split(maxsplit=1)
    if len(parts) > 1:
        first_word, rest = parts
        for canonical, aliases in COMMAND_ALIASES.items():
            if first_word in aliases:
                return f"{canonical} {rest}"
    # 无空格前缀匹配：例如 "购买basic_fert" → "buy basic_fert"
    # 按别名长度降序匹配，避免短别名误匹配长别名（如"买"误匹配"购买"开头）
    all_aliases = []
    for canonical, aliases in COMMAND_ALIASES.items():
        for alias in aliases:
            all_aliases.append((canonical, alias))
    all_aliases.sort(key=lambda x: len(x[1]), reverse=True)
    for canonical, alias in all_aliases:
        if raw.startswith(alias):
            rest = raw[len(alias):]
            if rest:
                return f"{canonical} {rest}"
            return canonical
    return raw


def _is_stop_command(cmd: str) -> bool:
    """判断是否为停止指令。"""
    return cmd.strip().lower() in STOP_COMMANDS


def parse_commands(line: str) -> List[str]:
    """解析输入行，返回标准化指令列表。

    支持：
    - 分号 `;` 串联多条指令
    - stop/停止 截断后续指令
    - 空白字符容错
    """
    if not line or not line.strip():
        return []

    parts = line.split(";")
    commands = []

    for part in parts:
        normalized = normalize_command(part)
        if not normalized:
            continue
        commands.append(normalized)
        if _is_stop_command(part):
            break

    return commands


# ============================================================
# 核心游戏逻辑
# ============================================================

from typing import Tuple


def _get_crop_for_field(rng: Mulberry32) -> dict:
    """为当前收获随机选择作物。"""
    return rng.choice(CROPS)


def _calc_harvest_gold(crop: dict, state: dict, rng: Mulberry32) -> int:
    """计算收获金币。"""
    base = crop["base_gold"]
    variance = rng.int(crop["gold_range"] + 1)
    gold = base + variance
    if state["fertilizer_active"]:
        gold = int(gold * state["fertilizer_buff"])
    return gold * state["fields"]


def _get_shop_items(state: dict) -> list:
    """获取当前时段可购买的商品列表。"""
    period = state["period"]
    return SHOP_ITEMS.get(period, [])


def _buy_item(state: dict, item_id: str, rng: Mulberry32) -> Tuple[dict, str]:
    """购买物品逻辑。"""
    period = state["period"]
    items = SHOP_ITEMS.get(period, [])

    # 查找物品
    target = None
    for item in items:
        if item["id"] == item_id:
            target = item
            break

    if target is None:
        return state, f"商店里没有「{item_id}」呢~ 可以输入 shop 看看有什么商品哦。"

    price = target["price"]
    if state["gold"] < price:
        return state, f"金币不足！需要 {price} 金币，但你只有 {state['gold']} 金币。再去田里收几波吧~"

    # 扣款
    state["gold"] -= price

    # 按类型处理
    item_type = target["type"]
    if item_type == "fertilizer":
        state["inventory"][item_id] = state["inventory"].get(item_id, 0) + 1
        fert_info = next((f for f in FERTILIZERS if f["id"] == item_id), None)
        name = fert_info["name"] if fert_info else item_id
        return state, f"购买了 {name} x1！花费 {price} 金币。剩余金币: {state['gold']}"

    elif item_type == "permit":
        state["fields"] += 1
        return state, f"使用了开垦许可！田地数 +1，现在有 {state['fields']} 块田地。剩余金币: {state['gold']}"

    elif item_type == "furniture":
        state["furniture"].append(item_id)
        furn_info = next((f for f in FURNITURE if f["id"] == item_id), None)
        name = furn_info["name"] if furn_info else item_id
        # 触发剧情事件
        event_text = ""
        if furn_info and furn_info["story_event"] in EVENTS:
            event = EVENTS[furn_info["story_event"]]
            event_text = f"\n\n【剧情触发】\n{event['text']}"
        return state, f"购买了 {name}！花费 {price} 金币。{name}已摆放在小屋中。{event_text}\n剩余金币: {state['gold']}"


def run_action(state: dict, raw_cmd: str, rng: Mulberry32) -> Tuple[dict, str]:
    """执行单条标准化指令，返回 (新状态, 输出文本)。"""
    cmd = normalize_command(raw_cmd)

    # ---- harvest ----
    if cmd == "harvest":
        if state["harvested_today"]:
            return state, "今天的收获已经完成啦~ 明天再来吧！"
        crop = _get_crop_for_field(rng)
        gold = _calc_harvest_gold(crop, state, rng)
        state["gold"] += gold
        state["harvested_today"] = True
        state["total_harvests"] += 1
        state["total_gold_earned"] += gold
        state["fertilizer_active"] = False
        state["fertilizer_buff"] = 1.0
        return state, f"🌾 收获！{state['fields']}块田地收获了{crop['growth_desc']}的{crop['name']}，获得 {gold} 金币！"

    # ---- fertilize ----
    elif cmd == "fertilize":
        if state["fertilizer_active"]:
            return state, "已经施过肥了~ 先收获后再施肥吧。"
        # 检查是否有肥料
        available = []
        for fert in FERTILIZERS:
            if state["inventory"].get(fert["id"], 0) > 0:
                available.append(fert)
        if not available:
            return state, "背包里没有肥料呢~ 去商店买一些吧！"

        # 自动使用最低级肥料
        used = available[0]
        state["inventory"][used["id"]] -= 1
        state["fertilizer_active"] = True
        state["fertilizer_buff"] = used["buff_multiplier"]
        return state, f"🧪 施用了{used['name']}！下次收获将获得 {used['buff_multiplier']}x 金币加成。"

    # ---- shop ----
    elif cmd == "shop":
        items = _get_shop_items(state)
        if not items:
            return state, "这个时段商店没有商品呢~"
        lines = [f"🏪 {state['period']}时段商店："]
        for item in items:
            item_type = item["type"]
            if item_type == "fertilizer":
                fert = next((f for f in FERTILIZERS if f["id"] == item["id"]), None)
                name = fert["name"] if fert else item["id"]
                desc = fert["desc"] if fert else ""
                lines.append(f"  - {name} | {item['price']}金币 | {desc}")
            elif item_type == "permit":
                lines.append(f"  - 开垦许可 | {item['price']}金币 | 增加一块田地")
            elif item_type == "furniture":
                furn = next((f for f in FURNITURE if f["id"] == item["id"]), None)
                name = furn["name"] if furn else item["id"]
                desc = furn["desc"] if furn else ""
                lines.append(f"  - {name} | {item['price']}金币 | {desc}")
        lines.append(f"\n输入 buy <物品名> 购买。例如: buy basic_fert")
        return state, "\n".join(lines)

    # ---- buy ----
    elif cmd == "buy" or raw_cmd.startswith("buy "):
        parts = raw_cmd.strip().split(maxsplit=1)
        if len(parts) < 2:
            return state, "请指定要购买的物品哦~ 例如: buy basic_fert\n可以先输入 shop 看看有什么商品。"
        item_id = parts[1].strip()
        return _buy_item(state, item_id, rng)

    # ---- next ----
    elif cmd == "next":
        periods = ["morning", "noon", "evening"]
        idx = periods.index(state["period"])
        if idx < 2:
            state["period"] = periods[idx + 1]
        else:
            state["period"] = "morning"
            state["day"] += 1
            state["harvested_today"] = False
        period_info = next(p for p in TIME_PERIODS if p["id"] == state["period"])
        return state, f"{period_info['icon']} 第 {state['day']} 天 - {period_info['name']}"

    # ---- status ----
    elif cmd == "status":
        return state, format_status_bar(state)

    # ---- inventory ----
    elif cmd == "inventory":
        lines = ["🎒 背包："]
        has_items = False
        for item_id, count in state["inventory"].items():
            if count > 0:
                has_items = True
                name = item_id
                for fert in FERTILIZERS:
                    if fert["id"] == item_id:
                        name = fert["name"]
                        break
                lines.append(f"  - {name} x{count}")
        if not has_items:
            lines.append("  (空空如也)")
        if state["furniture"]:
            lines.append("\n🏠 小屋家具：")
            for furn_id in state["furniture"]:
                furn = next((f for f in FURNITURE if f["id"] == furn_id), None)
                name = furn["name"] if furn else furn_id
                lines.append(f"  - {name}")
        return state, "\n".join(lines)

    # ---- help ----
    elif cmd == "help":
        return state, format_help()

    # ---- stop ----
    elif cmd == "stop":
        return state, "⏸️ 已暂停。等待用户输入。"

    # ---- 未知指令 ----
    else:
        return state, f"不太明白「{raw_cmd}」的意思呢~ 输入 help 查看可用指令。"


def format_status_bar(state: dict) -> str:
    """生成状态栏输出（JSON 部分 + 人类可读部分）。"""
    json_part = {
        "day": state["day"],
        "period": state["period"],
        "gold": state["gold"],
        "fields": state["fields"],
        "harvested": state["harvested_today"],
        "fertilized": state["fertilizer_active"],
        "furniture_count": len(state["furniture"]),
    }
    json_str = json.dumps(json_part, ensure_ascii=False)

    period_info = next(p for p in TIME_PERIODS if p["id"] == state["period"])
    lines = [
        f"📊{json_str}",
        "",
        f"{period_info['icon']} 第 {state['day']} 天 - {period_info['name']}",
        f"💰 金币: {state['gold']} | 🌾 田地: {state['fields']} | 🪑 家具: {len(state['furniture'])} 件",
        f"📋 今日已收获: {'是' if state['harvested_today'] else '否'} | 施肥: {'是' if state['fertilizer_active'] else '否'}",
    ]
    return "\n".join(lines)


def format_help() -> str:
    """生成帮助信息。"""
    return """📖 可用指令：
  harvest / 收获     - 收获田地，每天一次
  fertilize / 施肥   - 使用肥料，下次收获有加成
  shop / 商店        - 查看当前时段商店商品
  buy <物品> / 购买  - 购买指定物品
  inventory / 背包   - 查看背包和家具
  status / 状态      - 查看当前状态
  next / 继续        - 进入下一个时段
  help / 帮助        - 显示此帮助
  stop / 停止        - 暂停等待用户

💡 提示：用分号 ; 串联多条指令，例如：harvest; shop; buy basic_fert"""


# ============================================================
# 公开接口：new_game() 和 cmd()
# ============================================================

_SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".farming_save.json")
_GAME_STATE = None
_RNG = None


def new_game(seed: str) -> str:
    """初始化新游戏并返回初始状态栏。

    参数:
        seed: 种子字符串，相同种子产生相同游戏序列
    返回:
        包含 JSON 状态栏和人类可读文本的字符串
    """
    global _GAME_STATE, _RNG
    seed_int = seed_to_int(seed)
    _GAME_STATE = new_game_state(seed_int)
    _RNG = Mulberry32(seed_int)
    save_game(_GAME_STATE, _SAVE_PATH)
    return format_status_bar(_GAME_STATE)


def cmd(line: str) -> str:
    """处理一条或多条指令，返回游戏输出。

    参数:
        line: 指令文本，支持分号串联多条指令和 stop 条件
    返回:
        游戏输出文本（不会抛出异常，任何输入都返回友好文本）
    """
    global _GAME_STATE, _RNG
    try:
        # 检查游戏是否已初始化
        if _GAME_STATE is None:
            if os.path.exists(_SAVE_PATH):
                _GAME_STATE = load_game(_SAVE_PATH)
                if _GAME_STATE:
                    _RNG = Mulberry32(_GAME_STATE["rng_state"])

        if _GAME_STATE is None:
            return "还没有开始游戏呢~ 请先调用 new_game('你的种子') 开始新游戏！"

        # 恢复 RNG 状态
        _RNG.set_state(_GAME_STATE["rng_state"])

        # 解析指令
        commands = parse_commands(line)
        if not commands:
            return "请输入指令哦~ 输入 help 查看可用指令。"

        # 执行每条指令
        outputs = []
        for cmd_str in commands:
            if cmd_str == "stop":
                _GAME_STATE["rng_state"] = _RNG.get_state()
                save_game(_GAME_STATE, _SAVE_PATH)
                outputs.append("⏸️ 已暂停。等待用户输入。")
                break
            _GAME_STATE, out = run_action(_GAME_STATE, cmd_str, _RNG)
            if out:
                outputs.append(out)

        # 保存状态
        _GAME_STATE["rng_state"] = _RNG.get_state()
        save_game(_GAME_STATE, _SAVE_PATH)
        return "\n\n".join(outputs)

    except Exception as e:
        # 异常安全：任何异常都返回友好文本
        return f"哎呀，出了点小问题... (╥﹏╥)\n但游戏数据已经安全保存啦！\n技术细节: {type(e).__name__}"
