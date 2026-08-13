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

# 作物定义（数值已调整以适配新收获系统）
CROPS = [
    {"id": "wheat",     "name": "小麦",   "base_gold": 20, "gold_range": 10, "growth_desc": "金黄饱满"},
    {"id": "rice",      "name": "水稻",   "base_gold": 22, "gold_range": 15, "growth_desc": "稻穗低垂"},
    {"id": "vegetable", "name": "蔬菜",   "base_gold": 25, "gold_range": 20, "growth_desc": "翠绿鲜嫩"},
    {"id": "fruit",     "name": "水果",   "base_gold": 30, "gold_range": 25, "growth_desc": "果香四溢"},
]

# 肥料定义（提供3次充能，每次收获消耗1层）
FERTILIZERS = [
    {"id": "basic_fert",    "name": "基础肥料",   "buff_multiplier": 1.3, "price": 20,  "desc": "温和滋养，收获+30%（3次充能）"},
    {"id": "advanced_fert", "name": "高级肥料",   "buff_multiplier": 1.6, "price": 40,  "desc": "强力催熟，收获+60%（3次充能）"},
    {"id": "miracle_fert",  "name": "奇迹肥料",   "buff_multiplier": 2.0, "price": 80,  "desc": "传说肥料，收获+100%（3次充能）"},
]

# 商店商品（按时段分组，基础肥料早中晚都有）
SHOP_ITEMS = {
    "morning": [
        {"id": "basic_fert",    "type": "fertilizer", "price": 20,  "stock": 5},
        {"id": "wooden_chair",  "type": "furniture",  "price": 80,  "stock": 1},
        {"id": "flower_pot",    "type": "furniture",  "price": 120, "stock": 1},
    ],
    "noon": [
        {"id": "basic_fert",    "type": "fertilizer", "price": 20,  "stock": 5},
        {"id": "advanced_fert", "type": "fertilizer", "price": 40,  "stock": 3},
        {"id": "land_permit",   "type": "permit",     "price": 150, "stock": 1},
        {"id": "bookshelf",     "type": "furniture",  "price": 300, "stock": 1},
        {"id": "clock",         "type": "furniture",  "price": 250, "stock": 1},
    ],
    "evening": [
        {"id": "basic_fert",    "type": "fertilizer", "price": 20,  "stock": 5},
        {"id": "miracle_fert",  "type": "fertilizer", "price": 80,  "stock": 2},
        {"id": "painting",      "type": "furniture",  "price": 500, "stock": 1},
        {"id": "fireplace",     "type": "furniture",  "price": 450, "stock": 1},
        {"id": "mirror",        "type": "furniture",  "price": 350, "stock": 1},
    ],
}

# 家具/摆件定义（按价格排序，含剧情触发字段）
FURNITURE = [
    {"id": "wooden_chair", "name": "木椅",    "price": 80,  "story_event": "chair_arrives",   "desc": "一把朴素的木椅，坐上去吱呀作响"},
    {"id": "flower_pot",   "name": "花瓶",    "price": 120, "story_event": "flowers_bloom",   "desc": "插着新鲜野花的花瓶，为小屋增添生机"},
    {"id": "rug",          "name": "地毯",    "price": 150, "story_event": "rug_found",       "desc": "一块波斯风格地毯，踩上去柔软舒适"},
    {"id": "clock",        "name": "老钟",    "price": 250, "story_event": "clock_chimes",    "desc": "一座老式摆钟，每到整点发出悠扬的钟声"},
    {"id": "bookshelf",    "name": "书架",    "price": 300, "story_event": "mystery_book",    "desc": "一个旧书架，角落里藏着一本神秘的书"},
    {"id": "mirror",       "name": "镜子",    "price": 350, "story_event": "mirror_reflection", "desc": "一面古铜镜，镜中倒影似乎有些不同"},
    {"id": "fireplace",    "name": "壁炉",    "price": 450, "story_event": "fireplace_warmth",  "desc": "温暖的壁炉，火焰舞动讲述着故事"},
    {"id": "painting",     "name": "油画",    "price": 500, "story_event": "painting_secret", "desc": "一幅风景油画，画中的风景似乎会变化"},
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

# 每日随机事件（每天清晨触发一个）
DAILY_EVENTS = [
    {"id": "sunny_morning", "text": "☀️ 清晨的阳光洒在麦田上，露珠闪闪发光。今天是个好天气！", "gold_bonus": 10, "rarity": "common"},
    {"id": "bird_visit", "text": "🐦 一只小鸟停在窗台上，叽叽喳喳地叫着，好像在说早上好。", "gold_bonus": 5, "rarity": "common"},
    {"id": "gentle_breeze", "text": "🍃 微风吹过，麦浪起伏，空气中弥漫着泥土的芬芳。", "gold_bonus": 0, "rarity": "common"},
    {"id": "morning_dew", "text": "💧 晨露打湿了你的鞋，田里的作物喝足了水，格外精神。", "gold_bonus": 8, "rarity": "common"},
    {"id": "butterfly_dance", "text": "🦋 一只彩蝶在花丛中翩翩起舞，你看着它，心情也变得愉快起来。", "gold_bonus": 0, "rarity": "common"},
    {"id": "wild_rabbit", "text": "🐰 一只野兔从田边窜过，差点撞到你的脚。你笑了笑，生活总是充满惊喜。", "gold_bonus": 0, "rarity": "common"},
    {"id": "golden_cloud", "text": "🌅 朝霞映红了半边天，金色的云层像麦浪一样翻滚。", "gold_bonus": 5, "rarity": "common"},
    {"id": "neighbor_gift", "text": "🧑‍🌾 隔壁的老农夫送来一篮新鲜蔬菜，还顺手帮你除了几棵杂草。", "gold_bonus": 15, "rarity": "uncommon"},
    {"id": "rain_night", "text": "🌧️ 昨夜下了一场雨，田里的泥土松软湿润，作物长势喜人。", "gold_bonus": 12, "rarity": "uncommon"},
    {"id": "market_boom", "text": "📈 听说城里粮食涨价了！今天收获能卖个好价钱。", "gold_bonus": 0, "harvest_multiplier": 1.3, "rarity": "uncommon"},
    {"id": "shooting_star", "text": "⭐ 昨夜你看到了一颗流星划过天际。你许了个愿：希望今年风调雨顺。", "gold_bonus": 20, "rarity": "rare"},
    {"id": "festival_prep", "text": "🎉 镇上在准备丰收节，到处都挂满了彩带。你决定今天好好干一场。", "gold_bonus": 25, "rarity": "rare"},
]

# 成就系统
ACHIEVEMENTS = [
    {"id": "first_harvest", "name": "🌾 初出茅庐", "condition": "harvests>=1", "reward": 20,
     "text": "你完成了第一次收获！金黄的麦穗在手中沉甸甸的，这是你劳动的第一份果实。"},
    {"id": "gold_500", "name": "💰 小有积蓄", "condition": "earned>=500", "reward": 50,
     "text": "你数了数钱袋，已经有500金币了！从一贫如洗到小有积蓄，努力没有白费。"},
    {"id": "gold_2000", "name": "👑 小富翁", "condition": "earned>=2000", "reward": 100,
     "text": "两千金币！你已经是个小富翁了，但你的目光望向更远的地方。"},
    {"id": "furniture_3", "name": "🏠 温馨小屋", "condition": "furniture>=3", "reward": 30,
     "text": "小屋渐渐有了家的模样。三件家具虽不算多，但每一件都承载着你的回忆。"},
    {"id": "furniture_5", "name": "🎨 收藏家", "condition": "furniture>=5", "reward": 80,
     "text": "你的小屋已经成了一个微型展览馆。朋友们都说你的品味很好。"},
    {"id": "furniture_8", "name": "🎊 全套收藏", "condition": "furniture>=8", "reward": 200,
     "text": "你集齐了所有家具！小屋里充满了温馨和故事。每一件家具都有一段回忆。"},
    {"id": "fields_5", "name": "🌱 小小地主", "condition": "fields>=5", "reward": 50,
     "text": "五块田地！你已经是个小地主了。站在田埂上，你感到无比自豪。"},
    {"id": "fields_10", "name": "🏆 大地主", "condition": "fields>=10", "reward": 150,
     "text": "十块田地连成一片，风吹过时像金色的海洋。你终于实现了梦想。"},
    {"id": "day_7", "name": "📅 一周之约", "condition": "day>=7", "reward": 30,
     "text": "已经过去一周了。你看着镜子里晒黑但精神饱满的自己，露出了微笑。"},
    {"id": "day_30", "name": "🌕 满月纪念", "condition": "day>=30", "reward": 100,
     "text": "一个月了！你为自己的坚持感到骄傲。这片土地已经成了你的家。"},
    {"id": "fertilize_10", "name": "🧪 施肥达人", "condition": "fertilizes>=10", "reward": 40,
     "text": "你已经熟练掌握了施肥技巧。田里的作物长得比邻居家的都好。"},
    {"id": "triple_harvest", "name": "⚡ 一日三收", "condition": "triple_harvest>=1", "reward": 60,
     "text": "你一天内收获了三次！有了肥料的帮助，田地焕发出了惊人的生产力。"},
]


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
        "version": "0.2.0",
        "seed": seed_int,
        "rng_state": rng.get_state(),
        "day": 1,
        "period": "morning",
        "gold": 100,
        "fields": 3,
        "harvested_today": 0,          # 今日已收获次数 (0-3)
        "fertilizer_charges": 0,        # 当前肥料充能 (0-3)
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
        "total_fertilizes": 0,
        "achievements": [],
        "events_seen": [],
        "had_triple_harvest": False,
        "today_event": None,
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
    """计算收获金币（如果肥料充能 > 0，享受加成）。"""
    base = crop["base_gold"]
    variance = rng.int(crop["gold_range"] + 1)
    gold = base + variance
    # 肥料充能加成
    if state["fertilizer_charges"] > 0:
        # 查找使用的肥料倍率（取已激活的最高级）
        buff = 1.0
        # 实际上，应该从施肥时记录的 buff 倍率取
        # 但为了简化，我们从状态中获取
        pass
    return gold * state["fields"]


def _calc_harvest_with_buff(crop: dict, state: dict, rng: Mulberry32, buff: float) -> int:
    """计算带肥料加成的收获金币。"""
    base = crop["base_gold"]
    variance = rng.int(crop["gold_range"] + 1)
    gold = int((base + variance) * buff)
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


def _trigger_daily_event(state: dict, rng: Mulberry32) -> str:
    """触发每日随机事件，返回事件文本。"""
    # 不重复触发
    if state.get("today_event"):
        return ""

    # 从可用事件中随机选一个
    available = [e for e in DAILY_EVENTS if e["id"] not in state.get("events_seen", [])]
    if not available:
        available = DAILY_EVENTS  # 循环使用

    event = rng.choice(available)
    event_id = event["id"]

    # 记录事件
    state["today_event"] = event_id
    if "events_seen" in state:
        state["events_seen"].append(event_id)

    # 应用效果
    gold_bonus = event.get("gold_bonus", 0)
    if gold_bonus > 0:
        state["gold"] += gold_bonus
        state["total_gold_earned"] += gold_bonus

    lines = [f"【每日事件】{event['text']}"]
    if gold_bonus > 0:
        lines.append(f"✨ 获得 {gold_bonus} 金币的额外收入！")
    if event.get("harvest_multiplier", 1.0) > 1.0:
        state["event_harvest_multiplier"] = event["harvest_multiplier"]
        lines.append(f"📈 今天收获金币 x{event['harvest_multiplier']}！")

    return "\n".join(lines)


def _check_achievements(state: dict) -> list:
    """检查是否有新成就达成，返回新成就文本列表。"""
    unlocked = set(state.get("achievements", []))
    new_texts = []

    # 条件检查函数映射
    def _val(key):
        mapping = {
            "harvests": state["total_harvests"],
            "earned": state["total_gold_earned"],
            "furniture": len(state["furniture"]),
            "fields": state["fields"],
            "day": state["day"],
            "fertilizes": state.get("total_fertilizes", 0),
            "triple_harvest": 1 if state.get("had_triple_harvest", False) else 0,
        }
        return mapping.get(key, 0)

    for ach in ACHIEVEMENTS:
        if ach["id"] in unlocked:
            continue
        # 解析条件 "key>=value"
        cond = ach["condition"]
        # 支持 ">=" 和 ">=" 格式
        if ">=" in cond:
            key, val_str = cond.split(">=")
            threshold = int(val_str)
            if _val(key) >= threshold:
                unlocked.add(ach["id"])
                state["gold"] += ach["reward"]
                state["total_gold_earned"] += ach["reward"]
                new_texts.append(
                    f"🏆 成就解锁：{ach['name']}！\n"
                    f"{ach['text']}\n"
                    f"✨ 获得 {ach['reward']} 金币奖励！"
                )

    state["achievements"] = list(unlocked)
    return new_texts


def run_action(state: dict, raw_cmd: str, rng: Mulberry32) -> Tuple[dict, str]:
    """执行单条标准化指令，返回 (新状态, 输出文本)。"""
    cmd = normalize_command(raw_cmd)

    # ---- harvest ----
    if cmd == "harvest":
        if state["harvested_today"] >= 3:
            return state, "今天已经收获三次了，田地需要休息一下~ 明天再来吧！"

        if state["fertilizer_charges"] > 0:
            # 肥料充能收获：消耗 1 层充能，享受加成
            state["fertilizer_charges"] -= 1
            crop = _get_crop_for_field(rng)
            # 计算肥料倍率（从最近一次施肥记录）
            buff = state.get("current_fert_buff", 1.0)
            # 每日事件额外加成
            event_mult = state.get("event_harvest_multiplier", 1.0)
            gold = _calc_harvest_with_buff(crop, state, rng, buff * event_mult)
            state["gold"] += gold
            state["harvested_today"] += 1
            state["total_harvests"] += 1
            state["total_gold_earned"] += gold
            charges_left = state["fertilizer_charges"]
            return state, (
                f"🌾 收获！{state['fields']}块田地收获了{crop['growth_desc']}的{crop['name']}，"
                f"获得 {gold} 金币！(肥料加成 x{buff})\n"
                f"⚡ 肥料充能剩余 {charges_left} 次"
            )
        else:
            # 无肥料充能：每天只能收获一次
            if state["harvested_today"] > 0:
                return state, "今天已经收获过了，没有肥料的话只能收一次哦~ 去商店买点肥料吧！"
            crop = _get_crop_for_field(rng)
            gold = _calc_harvest_gold(crop, state, rng)
            state["gold"] += gold
            state["harvested_today"] += 1
            state["total_harvests"] += 1
            state["total_gold_earned"] += gold
            return state, f"🌾 收获！{state['fields']}块田地收获了{crop['growth_desc']}的{crop['name']}，获得 {gold} 金币！"

    # ---- fertilize ----
    elif cmd == "fertilize":
        if state["fertilizer_charges"] > 0:
            return state, f"已经施过肥了~ 当前肥料充能还有 {state['fertilizer_charges']} 次，快去收获吧！"

        # 检查是否有肥料
        available = []
        for fert in FERTILIZERS:
            if state["inventory"].get(fert["id"], 0) > 0:
                available.append(fert)
        if not available:
            return state, "背包里没有肥料呢~ 去商店买一些吧！"

        # 使用最低级肥料（背包中有的最便宜）
        used = available[0]
        state["inventory"][used["id"]] -= 1
        state["fertilizer_charges"] = 3
        state["current_fert_buff"] = used["buff_multiplier"]
        state["total_fertilizes"] = state.get("total_fertilizes", 0) + 1
        return state, (
            f"🧪 施用了{used['name']}！获得 3 次肥料充能。\n"
            f"今天可以在早/中/晚各收获一次，每次享受 x{used['buff_multiplier']} 金币加成！"
        )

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
        lines.append(f"\n💡 提示：不同时段商品不同哦~ 想买家具可以多逛逛！")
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
        event_output = ""
        if idx < 2:
            state["period"] = periods[idx + 1]
        else:
            # 进入新的一天
            state["period"] = "morning"
            state["day"] += 1
            state["harvested_today"] = 0
            state["fertilizer_charges"] = 0  # 肥料过期
            state["today_event"] = None
            state["event_harvest_multiplier"] = 1.0
            # 触发每日随机事件
            event_output = _trigger_daily_event(state, rng)

        period_info = next(p for p in TIME_PERIODS if p["id"] == state["period"])
        base_text = f"{period_info['icon']} 第 {state['day']} 天 - {period_info['name']}"

        if event_output:
            base_text = f"{event_output}\n\n{base_text}"

        return state, base_text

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
        # 肥料充能提示
        if state["fertilizer_charges"] > 0:
            lines.append(f"\n⚡ 肥料充能: {state['fertilizer_charges']}/3 次")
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
        "fert_charges": state["fertilizer_charges"],
        "furniture": len(state["furniture"]),
        "achievements": len(state.get("achievements", [])),
    }
    json_str = json.dumps(json_part, ensure_ascii=False)

    period_info = next(p for p in TIME_PERIODS if p["id"] == state["period"])
    lines = [
        f"📊{json_str}",
        "",
        f"{period_info['icon']} 第 {state['day']} 天 - {period_info['name']}",
        f"💰 金币: {state['gold']} | 🌾 田地: {state['fields']} | 🪑 家具: {len(state['furniture'])} 件",
    ]
    # 收获状态
    if state["harvested_today"] > 0:
        lines.append(f"📋 今日已收获 {state['harvested_today']}/3 次")
    else:
        lines.append("📋 今日尚未收获")
    # 肥料充能
    if state["fertilizer_charges"] > 0:
        buff = state.get("current_fert_buff", 1.0)
        lines.append(f"⚡ 肥料充能: {state['fertilizer_charges']}/3 (x{buff})")
    # 成就
    ach_count = len(state.get("achievements", []))
    if ach_count > 0:
        lines.append(f"🏆 已解锁成就: {ach_count} 个")
    return "\n".join(lines)


def format_help() -> str:
    """生成帮助信息。"""
    return """📖 可用指令：
  harvest / 收获     - 收获田地（有肥料充能时每时段可收一次）
  fertilize / 施肥   - 使用肥料，获得3次充能（早中晚各可收获一次）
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

            # 提前检查一日三收标记（让成就系统能正确识别）
            if _GAME_STATE["harvested_today"] >= 3 and not _GAME_STATE.get("had_triple_harvest", False):
                _GAME_STATE["had_triple_harvest"] = True

            # 检查成就（每次行动后）
            if cmd_str not in ("stop", "status", "help", "shop"):
                ach_texts = _check_achievements(_GAME_STATE)
                for at in ach_texts:
                    outputs.append(at)

        # 保存状态
        _GAME_STATE["rng_state"] = _RNG.get_state()
        save_game(_GAME_STATE, _SAVE_PATH)
        return "\n\n".join(outputs)

    except Exception as e:
        # 异常安全：任何异常都返回友好文本
        return f"哎呀，出了点小问题... (╥﹏╥)\n但游戏数据已经安全保存啦！\n技术细节: {type(e).__name__}"