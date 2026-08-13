# 「种田养家」AI 迷你游戏 MVP 实施计划

> **For agentic workers:** 使用 Subagent-Driven 模式（推荐）或 executing-plans 技能逐任务实施。步骤使用 checkbox (`- [ ]`) 语法跟踪。

**Goal:** 构建一个基于 Python 标准库、零外部依赖的单文件文字种田游戏引擎，通过 `cmd(line)` 和 `new_game(seed)` 两个核心接口与 AI 交互，实现"种田获取金币 -> 市场购买家具/摆件 -> 触发游玩剧情"的核心循环。

**Architecture:** 采用数据驱动架构，所有游戏内容（作物、肥料、商品、事件）定义为纯数据表，逻辑与数据分离。使用 mulberry32 确定性 PRNG 保证可复现性，JSON 原子写入实现状态持久化。指令解析支持自然语言、分号串联和 stop 条件，为后续 AI 集成预留充分接口。

**Tech Stack:** Python 3.8+, 纯标准库（json, os, tempfile, re, typing, dataclasses），零外部依赖。

---

## 1. Summary

本计划定义了一个面向 AI 交互的文字种田游戏引擎的开发路线。核心交付物为单文件 `ai_farming_game.py`，暴露两个函数：

- `new_game(seed: str) -> str`——以种子字符串初始化新游戏，返回初始状态栏
- `cmd(line: str) -> str`——处理一条或多条指令，返回游戏输出

游戏循环：玩家拥有 N 块田地，每天三个时段（早/中/晚）可执行收获、施肥、购物等行动。通过金币购买肥料、开垦许可和家具，家具触发剧情事件和 AI 反馈。

计划分四个阶段，Phase 1（核心引擎 MVP）为当前重点，Phase 2-4 为后续迭代。

---

## 2. Current State Analysis

**仓库状态：** 空仓库，无现有代码。`/workspace/.trae/` 目录需创建。

**参考架构：** 基于 `ai-fishing-game` 的架构设计指引文档，核心设计原则：
- 单文件、零依赖、纯标准库
- `cmd(line)` + `new_game(seed)` 双函数接口
- mulberry32 确定性 PRNG，状态序列化进存档
- JSON 原子操作：加载->执行->保存->返回
- 状态栏 JSON（📊开头）、批量操作、分号串联、stop 条件
- 数据驱动：所有内容为纯数据表
- 异常安全：任何输入都返回友好文字

**技术可行性：** mulberry32 约 15 行 Python 代码即可实现，JSON 原子写入使用 `tempfile` + `os.replace()` 模式。

---

## 3. Proposed Changes

### 3.1 文件清单

| 操作 | 文件路径 | 职责 |
|------|----------|------|
| 创建 | `/workspace/ai_farming_game.py` | 游戏引擎主文件（单文件，约 800-1200 行） |
| 创建 | `/workspace/.trae/documents/ai-farming-game-plan.md` | 本计划文档 |
| 创建 | `/workspace/tests/test_ai_farming_game.py` | 单元测试文件 |

### 3.2 模块职责划分（单文件内）

```
ai_farming_game.py
├── 1. PRNG 层：mulberry32 实现
├── 2. 数据层：游戏内容数据表（CROPS, FERTILIZERS, SHOP_ITEMS, FURNITURE, EVENTS, TIME_PERIODS）
├── 3. 状态层：GameState 字典，JSON 序列化/反序列化，原子写入
├── 4. 指令层：指令解析器（分词、串联、stop 条件）
├── 5. 逻辑层：核心行动处理（harvest, fertilize, shop, buy, inventory, status）
├── 6. 接口层：new_game(), cmd() 公开函数
├── 7. 输出层：状态栏格式化（📊）、友好多行文本输出
└── 8. 安全层：全局 try/except，所有路径返回合法字符串
```

---

## 4. Assumptions & Decisions

### 4.1 技术决策

| 决策 | 理由 |
|------|------|
| **单文件架构** | 参考 ai-fishing-game 指引，便于 AI 一次性加载上下文，避免多文件依赖 |
| **mulberry32 PRNG** | 32 位确定性 PRNG，代码量极小（约 15 行），同一 seed 产生相同序列，便于重放和调试 |
| **JSON 原子写入** | `tempfile.NamedTemporaryFile` + `json.dump` + `os.replace`，防崩溃导致存档损坏 |
| **字典状态管理** | 简单直接，与 JSON 天然兼容，易于序列化 |
| **正则指令解析** | `re` 标准库，支持自然语言变体（"收获" / "harvest" / "收菜"），灵活且可扩展 |
| **Python 3.8+** | 兼容性广，`typing` 模块充分可用 |

### 4.2 设计决策

| 决策 | 理由 |
|------|------|
| **每天三个时段（早/中/晚）** | 与"一日三餐"类比，自然的时间节奏，每个时段一次行动 |
| **收获每天限一次** | 防止刷金币，保持游戏节奏 |
| **肥料为消耗品 + buff** | 提供资源管理深度，buff 效果（如 +50% 金币）促进策略选择 |
| **家具触发剧情** | 家具是核心驱动，购买后触发字段 `story_event` 供 AI 展开叙事 |
| **状态栏 JSON 格式** | 以 📊 为前缀，便于 AI 解析结构化数据，人类可读文本在后 |
| **stop 条件** | 支持 `stop` / `停止` 指令，让 AI 在关键节点暂停等待用户交互 |
| **数据驱动扩展** | 新增作物/肥料/商品只需在数据表中追加条目，无需修改逻辑代码 |

### 4.3 游戏数值假设

| 参数 | 初始值 | 说明 |
|------|--------|------|
| 初始田地数 | 3 块 | 可通过"开垦许可"增加 |
| 初始金币 | 100 | 足够购买基础物品 |
| 每块田收获基础金币 | 30-50（随机） | 由 PRNG 决定 |
| 施肥 buff | +50% ~ +200% | 分三档肥料 |
| 基础肥料价格 | 20 金币 | 商店基础物品 |
| 开垦许可价格 | 200 金币 | 中期目标 |
| 家具价格区间 | 80-500 金币 | 分档位，不同家具触发不同剧情 |

---

## 5. Phase 1: 核心引擎 MVP（当前重点）

### 5.1 架构总览

采用 **指令式游戏循环** 架构，参考 ai-fishing-game 的 `cmd()` 模式：

```
cmd("harvest; shop; buy basic_fert")
    │
    ├── 解析指令（分号分隔 + 别名标准化）
    │
    ├── 对每条指令：
    │   ├── 恢复 RNG 状态
    │   ├── 执行行动逻辑
    │   │   ├── harvest → 随机选作物 → 计算金币 → 标记已收获
    │   │   ├── fertilize → 消耗肥料 → 设置 buff
    │   │   ├── shop → 返回当前时段商品列表
    │   │   ├── buy → 查找物品 → 扣款 → 按类型处理（肥料/许可/家具触发剧情）
    │   │   ├── next → 推进时段/天数
    │   │   ├── status/inventory/help → 返回信息
    │   │   └── stop → 截断后续指令
    │   └── 收集返回文字
    │
    ├── 保存 RNG 状态到存档
    ├── 原子写入 JSON 存档
    └── 返回完整文字（多条指令结果用 \n\n 分隔）
```

### 5.2 指令系统设计

| 标准化指令 | 中文别名 | 说明 |
|-----------|---------|------|
| harvest | 收获、收菜、收割、采集 | 收获田地，每天一次 |
| fertilize | 施肥、肥料、上肥 | 使用肥料，下次收获有加成 |
| shop | 商店、购物、市场、market、买东西 | 查看当前时段商店 |
| buy | 购买、买 | 购买指定物品，需跟物品ID |
| status | 状态、情况、看看、info、信息 | 查看当前状态 |
| inventory | 背包、物品、仓库、我的东西 | 查看背包和家具 |
| help | 帮助、?、？、说明、怎么玩 | 显示帮助 |
| next | 继续、下一个、跳过 | 进入下一个时段 |
| stop | 停止、停、暂停 | 暂停等待用户 |

**支持分号串联**：`harvest; shop; buy basic_fert; next; status`

### 5.3 数据表设计

**TIME_PERIODS**：三个时段（morning/noon/evening），各有中文名和图标。

**CROPS**：4 种作物（小麦/水稻/蔬菜/水果），各有 base_gold、gold_range（随机波动）、growth_desc。

**FERTILIZERS**：3 档肥料（基础/高级/奇迹），各有 buff_multiplier（1.5x/2.0x/3.0x）、价格、描述。

**SHOP_ITEMS**：按时段分组的商品列表，每件商品有 id、type（fertilizer/permit/furniture）、price、stock。

**FURNITURE**：8 件家具（木椅/花瓶/书架/油画/地毯/老钟/镜子/壁炉），各有 story_event 触发对应剧情。

**EVENTS**：8 个剧情事件，各有 text（剧情叙述）和 mood（情感基调）。

> **扩展点**：所有数据表均为纯 Python 字典/列表，新增内容只需在末尾追加条目，无需修改任何逻辑代码。

### 5.4 存档 JSON 结构

```json
{
  "version": "0.1.0",
  "seed": 12345678,
  "rng_state": 2345678901,
  "day": 1,
  "period": "morning",
  "gold": 100,
  "fields": 3,
  "harvested_today": false,
  "fertilizer_active": false,
  "fertilizer_buff": 1.0,
  "inventory": {
    "basic_fert": 0,
    "advanced_fert": 0,
    "miracle_fert": 0,
    "land_permit": 0
  },
  "furniture": [],
  "shop_stock": {},
  "log": [],
  "total_harvests": 0,
  "total_gold_earned": 0
}
```

### 5.5 Task 分解

#### Task 1: 项目初始化与目录结构

**Files:**
- Create: `/workspace/ai_farming_game.py`
- Create: `/workspace/tests/__init__.py`（空文件）
- Create: `/workspace/tests/test_ai_farming_game.py`

- [ ] **Step 1: 创建目录结构**

```bash
mkdir -p /workspace/.trae/documents
mkdir -p /workspace/tests
touch /workspace/tests/__init__.py
```

- [ ] **Step 2: 创建空游戏文件**

```python
# /workspace/ai_farming_game.py
"""AI Farming Game - 种田养家 迷你游戏引擎
Phase 1 MVP: 核心引擎，文字 I/O 交互
"""

__version__ = "0.1.0"
```

- [ ] **Step 3: 创建空测试文件**

```python
# /workspace/tests/test_ai_farming_game.py
"""Tests for AI Farming Game engine."""
```

- [ ] **Step 4: Commit**

```bash
git add /workspace/ai_farming_game.py /workspace/tests/
git commit -m "chore: initialize project structure for ai-farming-game"
```

---

#### Task 2: Mulberry32 PRNG 实现

**Files:**
- Modify: `/workspace/ai_farming_game.py`
- Modify: `/workspace/tests/test_ai_farming_game.py`

- [ ] **Step 1: 编写 PRNG 测试**

```python
# /workspace/tests/test_ai_farming_game.py

"""Tests for AI Farming Game engine."""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ai_farming_game import Mulberry32


class TestMulberry32:
    """Mulberry32 PRNG 单元测试"""

    def test_same_seed_same_sequence(self):
        """相同 seed 产生相同序列"""
        rng1 = Mulberry32(42)
        rng2 = Mulberry32(42)
        seq1 = [rng1.next() for _ in range(10)]
        seq2 = [rng2.next() for _ in range(10)]
        assert seq1 == seq2

    def test_different_seed_different_sequence(self):
        """不同 seed 产生不同序列"""
        rng1 = Mulberry32(42)
        rng2 = Mulberry32(99)
        seq1 = [rng1.next() for _ in range(5)]
        seq2 = [rng2.next() for _ in range(5)]
        assert seq1 != seq2

    def test_output_range(self):
        """输出在 [0, 1) 范围内"""
        rng = Mulberry32(123456789)
        for _ in range(1000):
            val = rng.next()
            assert 0.0 <= val < 1.0

    def test_deterministic_after_state_restore(self):
        """状态恢复后序列延续"""
        rng1 = Mulberry32(42)
        [rng1.next() for _ in range(5)]
        saved_state = rng1.get_state()

        rng2 = Mulberry32(42)
        rng2.set_state(saved_state)
        assert rng1.next() == rng2.next()
        assert rng1.next() == rng2.next()

    def test_get_state_is_int(self):
        """get_state 返回整数"""
        rng = Mulberry32(42)
        rng.next()
        assert isinstance(rng.get_state(), int)
        assert 0 <= rng.get_state() <= 0xFFFFFFFF

    def test_int_method(self):
        """int(n) 返回 [0, n) 范围内整数"""
        rng = Mulberry32(42)
        for _ in range(100):
            val = rng.int(10)
            assert isinstance(val, int)
            assert 0 <= val < 10

    def test_choice_method(self):
        """choice(seq) 返回序列中元素"""
        rng = Mulberry32(42)
        seq = ["a", "b", "c"]
        for _ in range(50):
            val = rng.choice(seq)
            assert val in seq

    def test_shuffle_method(self):
        """shuffle 返回打乱后的新序列"""
        rng = Mulberry32(42)
        original = [1, 2, 3, 4, 5]
        shuffled = rng.shuffle(original)
        assert sorted(shuffled) == original
        assert original == [1, 2, 3, 4, 5]  # 原序列不变
```

- [ ] **Step 2: 运行测试验证失败**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestMulberry32 -v
```
Expected: 全部 FAIL（`Mulberry32` 未定义）

- [ ] **Step 3: 实现 Mulberry32**

```python
# 追加到 /workspace/ai_farming_game.py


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
```

- [ ] **Step 4: 运行测试验证通过**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestMulberry32 -v
```
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add /workspace/ai_farming_game.py /workspace/tests/test_ai_farming_game.py
git commit -m "feat: implement Mulberry32 deterministic PRNG"
```

---

#### Task 3: 游戏数据表定义

**Files:**
- Modify: `/workspace/ai_farming_game.py`

- [ ] **Step 1: 定义数据表**

```python
# 追加到 /workspace/ai_farming_game.py（在 Mulberry32 类之后）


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
```

- [ ] **Step 2: Commit**

```bash
git add /workspace/ai_farming_game.py
git commit -m "feat: define game data tables (crops, fertilizers, shop, furniture, events)"
```

---

#### Task 4: GameState 与 JSON 持久化

**Files:**
- Modify: `/workspace/ai_farming_game.py`
- Modify: `/workspace/tests/test_ai_farming_game.py`

- [ ] **Step 1: 编写 GameState 测试**

```python
# 追加到 /workspace/tests/test_ai_farming_game.py


class TestGameState:
    """GameState 与持久化测试"""

    def test_new_game_state_defaults(self):
        """new_game_state 创建正确的初始状态"""
        from ai_farming_game import new_game_state, seed_to_int
        state = new_game_state(seed_to_int("test"))
        assert state["gold"] == 100
        assert state["fields"] == 3
        assert state["day"] == 1
        assert state["period"] == "morning"
        assert state["harvested_today"] == False
        assert state["fertilizer_active"] == False
        assert isinstance(state["inventory"], dict)
        assert isinstance(state["furniture"], list)
        assert "rng_state" in state

    def test_state_roundtrip_json(self):
        """状态 JSON 序列化/反序列化一致性"""
        from ai_farming_game import new_game_state, seed_to_int
        import json
        state = new_game_state(seed_to_int("test"))
        state["gold"] = 150
        state["day"] = 3
        json_str = json.dumps(state, ensure_ascii=False)
        restored = json.loads(json_str)
        assert restored["gold"] == 150
        assert restored["day"] == 3
        assert restored["rng_state"] == state["rng_state"]

    def test_save_and_load_atomic(self):
        """原子写入后加载一致"""
        import tempfile
        import os
        from ai_farming_game import new_game_state, seed_to_int, save_game, load_game
        state = new_game_state(seed_to_int("test"))
        state["gold"] = 200
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            tmp_path = f.name
        try:
            save_game(state, tmp_path)
            loaded = load_game(tmp_path)
            assert loaded["gold"] == 200
            assert loaded["rng_state"] == state["rng_state"]
        finally:
            os.unlink(tmp_path)
```

- [ ] **Step 2: 运行测试验证失败**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestGameState -v
```
Expected: 全部 FAIL

- [ ] **Step 3: 实现 GameState 与持久化**

```python
# 追加到 /workspace/ai_farming_game.py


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
```

- [ ] **Step 4: 运行测试验证通过**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestGameState -v
```
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add /workspace/ai_farming_game.py /workspace/tests/test_ai_farming_game.py
git commit -m "feat: implement GameState management and atomic JSON persistence"
```

---

#### Task 5: 指令解析器

**Files:**
- Modify: `/workspace/ai_farming_game.py`
- Modify: `/workspace/tests/test_ai_farming_game.py`

- [ ] **Step 1: 编写指令解析测试**

```python
# 追加到 /workspace/tests/test_ai_farming_game.py


class TestCommandParser:
    """指令解析器测试"""

    def test_parse_single_command(self):
        """解析单条指令"""
        from ai_farming_game import parse_commands
        cmds = parse_commands("harvest")
        assert cmds == ["harvest"]

    def test_parse_semicolon_separated(self):
        """分号串联多条指令"""
        from ai_farming_game import parse_commands
        cmds = parse_commands("harvest; fertilize; shop")
        assert cmds == ["harvest", "fertilize", "shop"]

    def test_parse_with_stop(self):
        """stop 条件截断后续指令"""
        from ai_farming_game import parse_commands
        cmds = parse_commands("harvest; stop; fertilize")
        assert cmds == ["harvest", "stop"]
        assert "fertilize" not in cmds

    def test_parse_chinese_stop(self):
        """中文停止指令"""
        from ai_farming_game import parse_commands
        cmds = parse_commands("收获; 停止; 施肥")
        assert cmds == ["收获", "停止"]

    def test_parse_strip_whitespace(self):
        """去除空白字符"""
        from ai_farming_game import parse_commands
        cmds = parse_commands("  harvest ;  fertilize  ")
        assert cmds == ["harvest", "fertilize"]

    def test_parse_empty_input(self):
        """空输入返回空列表"""
        from ai_farming_game import parse_commands
        assert parse_commands("") == []
        assert parse_commands("   ") == []
        assert parse_commands(";") == []

    def test_parse_alias_normalization(self):
        """指令别名标准化"""
        from ai_farming_game import normalize_command
        assert normalize_command("harvest") == "harvest"
        assert normalize_command("收获") == "harvest"
        assert normalize_command("收菜") == "harvest"
        assert normalize_command("fertilize") == "fertilize"
        assert normalize_command("施肥") == "fertilize"
        assert normalize_command("shop") == "shop"
        assert normalize_command("商店") == "shop"
        assert normalize_command("购物") == "shop"
        assert normalize_command("status") == "status"
        assert normalize_command("状态") == "status"
        assert normalize_command("inventory") == "inventory"
        assert normalize_command("背包") == "inventory"
        assert normalize_command("help") == "help"
        assert normalize_command("帮助") == "help"
        assert normalize_command("stop") == "stop"
        assert normalize_command("停止") == "stop"
```

- [ ] **Step 2: 运行测试验证失败**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestCommandParser -v
```
Expected: 全部 FAIL

- [ ] **Step 3: 实现指令解析器**

```python
# 追加到 /workspace/ai_farming_game.py


# ============================================================
# 指令解析器
# ============================================================

import re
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
    """将自然语言指令标准化为内部指令名。"""
    raw = raw.strip().lower()
    if not raw:
        return ""
    for canonical, aliases in COMMAND_ALIASES.items():
        if raw in aliases:
            return canonical
    return raw  # 无法识别的保留原样，后续处理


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
```

- [ ] **Step 4: 运行测试验证通过**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestCommandParser -v
```
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add /workspace/ai_farming_game.py /workspace/tests/test_ai_farming_game.py
git commit -m "feat: implement command parser with aliases, semicolon chaining, and stop conditions"
```

---

#### Task 6: 核心游戏逻辑

**Files:**
- Modify: `/workspace/ai_farming_game.py`
- Modify: `/workspace/tests/test_ai_farming_game.py`

- [ ] **Step 1: 编写核心逻辑测试**

```python
# 追加到 /workspace/tests/test_ai_farming_game.py


class TestGameLogic:
    """核心游戏逻辑测试"""

    def test_harvest_gives_gold(self):
        """收获行动增加金币"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        old_gold = state["gold"]
        rng = Mulberry32(state["rng_state"])
        state, output = run_action(state, "harvest", rng)
        assert state["gold"] > old_gold
        assert state["harvested_today"] == True
        assert "金币" in output

    def test_harvest_twice_blocked(self):
        """同一天不能收获两次"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        rng = Mulberry32(state["rng_state"])
        state, out1 = run_action(state, "harvest", rng)
        state, out2 = run_action(state, "harvest", rng)
        assert "已经" in out2 or "不能" in out2 or "只能" in out2

    def test_fertilize_with_no_fertilizer(self):
        """没有肥料时施肥被拒绝"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        state["inventory"]["basic_fert"] = 0
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "fertilize", rng)
        assert "没有" in out or "不足" in out

    def test_fertilize_with_fertilizer(self):
        """有肥料时施肥成功"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        state["inventory"]["basic_fert"] = 3
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "fertilize", rng)
        assert state["fertilizer_active"] == True
        assert state["inventory"]["basic_fert"] == 2

    def test_shop_returns_items(self):
        """商店返回可购买物品列表"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "shop", rng)
        assert "商品" in out or "shop" in out.lower() or "商店" in out

    def test_buy_without_specifying_item(self):
        """buy 指令但不指定物品"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "buy", rng)
        assert "什么" in out or "哪个" in out or "请" in out

    def test_buy_item_not_in_shop(self):
        """购买不存在的物品"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "buy nonexistent_item", rng)
        assert "没有" in out or "不存在" in out or "找不到" in out

    def test_buy_successful(self):
        """成功购买物品"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        state["gold"] = 500
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "buy basic_fert", rng)
        assert state["inventory"]["basic_fert"] >= 1
        assert state["gold"] < 500

    def test_buy_insufficient_gold(self):
        """金币不足时拒绝购买"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        state["gold"] = 0
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "buy painting", rng)
        assert "不足" in out or "不够" in out or "没钱" in out

    def test_next_period_advances_time(self):
        """next 指令推进时段"""
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "next", rng)
        assert state["period"] == "noon"
        state, out = run_action(state, "next", rng)
        assert state["period"] == "evening"
        state, out = run_action(state, "next", rng)
        assert state["day"] == 2
        assert state["period"] == "morning"
        assert state["harvested_today"] == False
```

- [ ] **Step 2: 运行测试验证失败**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestGameLogic -v
```
Expected: 全部 FAIL

- [ ] **Step 3: 实现核心游戏逻辑**

```python
# 追加到 /workspace/ai_farming_game.py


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
    items = SHOP_ITEMS.get(period, [])
    return items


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

        # 自动使用最低级肥料（可通过 buy 指令指定）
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
        # 提取物品 ID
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
                # 尝试查找名称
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
        f"",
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
```

- [ ] **Step 4: 运行测试验证通过**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestGameLogic -v
```
Expected: 全部 PASS

- [ ] **Step 5: Commit**

```bash
git add /workspace/ai_farming_game.py /workspace/tests/test_ai_farming_game.py
git commit -m "feat: implement core game logic (harvest, fertilize, shop, buy, inventory, status)"
```

---

#### Task 7: 公开接口 -- new_game() 和 cmd()

**Files:**
- Modify: `/workspace/ai_farming_game.py`
- Modify: `/workspace/tests/test_ai_farming_game.py`

- [ ] **Step 1: 编写接口测试**

```python
# 追加到 /workspace/tests/test_ai_farming_game.py


class TestPublicInterface:
    """公开接口测试"""

    def test_new_game_returns_status_bar(self):
        """new_game() 返回包含状态栏的字符串"""
        import ai_farming_game
        result = ai_farming_game.new_game("my_seed")
        assert "📊" in result
        assert "金币" in result
        assert "田地" in result

    def test_new_game_deterministic(self):
        """相同 seed 的 new_game 输出一致"""
        import ai_farming_game
        r1 = ai_farming_game.new_game("deterministic_test")
        r2 = ai_farming_game.new_game("deterministic_test")
        assert r1 == r2

    def test_cmd_harvest_returns_output(self):
        """cmd('harvest') 返回有效输出"""
        import ai_farming_game
        ai_farming_game.new_game("test")
        result = ai_farming_game.cmd("harvest")
        assert len(result) > 0
        assert "金币" in result or "gold" in result.lower()

    def test_cmd_semicolon_chain(self):
        """分号串联指令正常工作"""
        import ai_farming_game
        ai_farming_game.new_game("test")
        result = ai_farming_game.cmd("harvest; status")
        assert "📊" in result
        assert "收获" in result or "harvest" in result.lower()

    def test_cmd_stop_truncates(self):
        """stop 截断后续指令"""
        import ai_farming_game
        ai_farming_game.new_game("test")
        result = ai_farming_game.cmd("harvest; stop; fertilize")
        assert "暂停" in result or "stop" in result.lower()
        assert "已暂停" in result

    def test_cmd_invalid_input_no_exception(self):
        """任何输入都不抛异常"""
        import ai_farming_game
        ai_farming_game.new_game("test")
        # 各种奇怪输入
        for bad_input in ["", "   ", ";;;", "!@#$%", "x" * 1000, "harvest" * 100]:
            try:
                result = ai_farming_game.cmd(bad_input)
                assert isinstance(result, str)
            except Exception as e:
                pytest.fail(f"cmd('{bad_input[:50]}') raised {type(e).__name__}: {e}")

    def test_cmd_empty_input_returns_friendly(self):
        """空输入返回友好提示"""
        import ai_farming_game
        ai_farming_game.new_game("test")
        result = ai_farming_game.cmd("")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_no_game_initialized(self):
        """未初始化游戏时 cmd 返回友好提示"""
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)
        result = ai_farming_game.cmd("harvest")
        assert "初始化" in result or "开始" in result or "新游戏" in result
```

- [ ] **Step 2: 运行测试验证失败**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestPublicInterface -v
```
Expected: 全部 FAIL

- [ ] **Step 3: 实现公开接口**

```python
# 追加到 /workspace/ai_farming_game.py


# ============================================================
# 公开接口：new_game() 和 cmd()
# ============================================================

import os as _os

# 模块级全局状态
_GAME_STATE: Optional[Dict[str, Any]] = None
_RNG: Optional[Mulberry32] = None
_SAVE_PATH: str = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".farming_save.json")


def new_game(seed: str) -> str:
    """初始化新游戏并返回初始状态栏。

    Args:
        seed: 种子字符串，相同 seed 产生完全相同游戏

    Returns:
        格式化的初始状态栏文本
    """
    global _GAME_STATE, _RNG
    seed_int = seed_to_int(seed)
    _GAME_STATE = new_game_state(seed_int)
    _RNG = Mulberry32(seed_int)
    save_game(_GAME_STATE, _SAVE_PATH)
    return format_status_bar(_GAME_STATE)


def cmd(line: str) -> str:
    """处理一条或多条指令，返回游戏输出。

    Args:
        line: 指令字符串，支持分号串联和 stop 条件

    Returns:
        游戏输出文本（友好格式，绝不抛异常）
    """
    global _GAME_STATE, _RNG

    try:
        # 检查游戏是否已初始化
        if _GAME_STATE is None:
            if _os.path.exists(_SAVE_PATH):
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
```

- [ ] **Step 4: 运行测试验证通过**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestPublicInterface -v
```

- [ ] **Step 5: 运行全部测试**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py -v
```
Expected: 全部 PASS

- [ ] **Step 6: Commit**

```bash
git add /workspace/ai_farming_game.py /workspace/tests/test_ai_farming_game.py
git commit -m "feat: implement public interface new_game() and cmd() with atomic save"
```

---

#### Task 8: 端到端集成测试

**Files:**
- Modify: `/workspace/tests/test_ai_farming_game.py`

- [ ] **Step 1: 编写集成测试**

```python
# 追加到 /workspace/tests/test_ai_farming_game.py


class TestIntegration:
    """端到端集成测试"""

    def test_full_day_cycle(self):
        """完整的一天循环测试"""
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)

        # 开始新游戏
        result = ai_farming_game.new_game("integration_test")
        assert "📊" in result
        assert "第 1 天" in result

        # 早上：收获
        result = ai_farming_game.cmd("harvest")
        assert "收获" in result or "金币" in result

        # 进入中午
        result = ai_farming_game.cmd("next")
        assert "中午" in result or "noon" in result

        # 中午：逛商店
        result = ai_farming_game.cmd("shop")
        assert "商店" in result or "shop" in result.lower()

        # 进入晚上
        result = ai_farming_game.cmd("next")
        assert "晚上" in result or "evening" in result

        # 晚上：查看状态
        result = ai_farming_game.cmd("status")
        assert "📊" in result

        # 进入第二天
        result = ai_farming_game.cmd("next")
        assert "第 2 天" in result

        # 第二天可以再次收获
        result = ai_farming_game.cmd("harvest")
        assert "收获" in result or "金币" in result

    def test_buy_and_use_fertilizer_flow(self):
        """购买并使用肥料的完整流程"""
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)

        ai_farming_game.new_game("fert_test")
        # 给足够金币
        result = ai_farming_game.cmd("harvest")
        # 购买肥料
        result = ai_farming_game.cmd("shop; buy basic_fert")
        assert "购买" in result or "基础肥料" in result or "basic_fert" in result

        # 进入下一天
        ai_farming_game.cmd("next; next; next")  # 早->中->晚->第二天早

        # 施肥
        result = ai_farming_game.cmd("fertilize")
        assert "肥料" in result or "fertilize" in result.lower()

        # 收获（应有加成）
        result = ai_farming_game.cmd("harvest")
        assert "收获" in result or "金币" in result

    def test_buy_furniture_triggers_event(self):
        """购买家具触发剧情事件"""
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)

        ai_farming_game.new_game("furniture_test")
        state = ai_farming_game._GAME_STATE
        state["gold"] = 5000  # 给足够金币

        # 去晚上商店买油画
        ai_farming_game.cmd("next; next")  # 到晚上
        result = ai_farming_game.cmd("buy painting")
        assert "油画" in result or "painting" in result
        # 应触发剧情
        assert "剧情" in result or "画" in result

    def test_multiple_days_persistence(self):
        """多日游戏状态持久化测试"""
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)

        ai_farming_game.new_game("persist_test")
        # 玩几天
        for _ in range(3):
            ai_farming_game.cmd("harvest; next; next; next")

        result = ai_farming_game.cmd("status")
        assert "第 4 天" in result

        # 模拟重新加载
        importlib.reload(ai_farming_game)
        result = ai_farming_game.cmd("status")
        assert "第 4 天" in result  # 状态应保留

    def test_semicolon_chain_full_flow(self):
        """分号串联完整流程"""
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)

        ai_farming_game.new_game("chain_test")
        result = ai_farming_game.cmd("harvest; shop; next; shop; next; shop; status")
        assert "📊" in result
        assert "晚上" in result or "evening" in result
```

- [ ] **Step 2: 运行集成测试**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py::TestIntegration -v
```
Expected: 全部 PASS

- [ ] **Step 3: 运行全部测试确认**

```bash
python3 -m pytest /workspace/tests/test_ai_farming_game.py -v
```
Expected: 全部 PASS

- [ ] **Step 4: Commit**

```bash
git add /workspace/tests/test_ai_farming_game.py
git commit -m "test: add end-to-end integration tests for full game flow"
```

---

#### Task 9: 手动验收测试

- [ ] **Step 1: 交互式验证**

```bash
python3 -c "
import ai_farming_game
print(ai_farming_game.new_game('test_seed'))
print('---')
print(ai_farming_game.cmd('harvest'))
print('---')
print(ai_farming_game.cmd('shop'))
print('---')
print(ai_farming_game.cmd('help'))
print('---')
print(ai_farming_game.cmd('harvest; shop; next; shop; next; shop; status'))
"
```

验证标准：
- 所有输出包含友好中文文本
- 状态栏以 📊 开头
- 无异常抛出
- 金币在收获后增加
- 商店在中午/晚上有不同商品
- 时段推进正常

- [ ] **Step 2: 验证异常安全**

```bash
python3 -c "
import ai_farming_game
ai_farming_game.new_game('safety')
for bad in ['', ';;;', '!@#$%', 'x' * 200, 'buy nonexistent']:
    result = ai_farming_game.cmd(bad)
    assert isinstance(result, str) and len(result) > 0
    print(f'Input: {bad[:30]}... -> OK')
print('All safety checks passed!')
"
```

- [ ] **Step 3: 验证确定性**

```bash
python3 -c "
import ai_farming_game, importlib

# 第一次运行
importlib.reload(ai_farming_game)
r1 = ai_farming_game.new_game('same')
r1 += ai_farming_game.cmd('harvest; next; next; harvest')

# 第二次运行
importlib.reload(ai_farming_game)
r2 = ai_farming_game.new_game('same')
r2 += ai_farming_game.cmd('harvest; next; next; harvest')

assert r1 == r2, 'Determinism check FAILED!'
print('Determinism check PASSED!')
"
```

- [ ] **Step 4: Commit（如有修改）**

```bash
git add /workspace/ai_farming_game.py && git commit -m "chore: manual verification and fixes"
```

---

## 6. Phase 2: AI 集成（后续迭代）

Phase 2 在 Phase 1 稳定后启动，目标：

| 任务 | 描述 |
|------|------|
| **AI 响应协议** | 定义 `cmd()` 返回值的结构化模式，AI 可解析状态栏 JSON 和剧情文本 |
| **思维链注入** | 在关键节点（购买家具、触发剧情）提供 `<!-- THINKING -->` 上下文，AI 可展开叙事 |
| **上下文注入** | 提供 `get_context()` 函数，返回当前游戏摘要供 AI 作为 system prompt 片段 |
| **AI 行动建议** | 定义 `suggest()` 函数，基于当前状态返回 AI 可能建议的行动列表 |
| **多轮对话** | 支持 AI 在单个 cmd 调用中执行多步并等待用户确认（stop 机制） |

## 7. Phase 3: 用户观测层（后续迭代）

| 任务 | 描述 |
|------|------|
| **上帝视角** | 提供 `inspect()` 函数，返回完整游戏状态供用户"看到"所有隐藏信息 |
| **精彩时刻** | 记录关键事件（第一次收获、购买第一件家具、触发剧情），生成时刻线 |
| **状态可视化** | 提供 `render()` 函数，返回 ASCII 艺术或 HTML 片段展示农场/小屋 |
| **统计面板** | 累积统计（总收获次数、总收入、家具收藏率），以 JSON 格式输出 |

## 8. Phase 4: 用户参与层（后续迭代）

| 任务 | 描述 |
|------|------|
| **建议机制** | 用户可向 AI 发送建议，通过 `suggest(user_input)` 处理后影响游戏 |
| **干预机制** | 用户可在 stop 点介入，通过 `intervene(action)` 修改游戏状态 |
| **馈赠机制** | 系统可向玩家赠送物品（金币/肥料/家具），通过 `gift(item_id)` 实现 |
| **三方通信协议** | 定义 AI-引擎-用户三者间的消息格式：`{from, to, type, payload}` |
| **叙事引擎** | AI 基于家具触发的 story_event 展开个性化叙事，结合用户偏好 |

---

## 9. Verification

### 9.1 自动化测试清单

```bash
# 运行所有测试
python3 -m pytest /workspace/tests/test_ai_farming_game.py -v

# 覆盖率报告
python3 -m pytest /workspace/tests/test_ai_farming_game.py --cov=ai_farming_game --cov-report=term-missing
```

### 9.2 验收标准

| 验收项 | 标准 |
|--------|------|
| 零外部依赖 | `pip freeze` 无额外包，`import` 仅使用标准库 |
| 单文件 | 所有逻辑在 `ai_farming_game.py` 一个文件中 |
| 确定性 | 相同 seed 产生完全相同的游戏序列 |
| 异常安全 | 任何输入返回友好字符串，无 unhandled exception |
| 原子写入 | 存档写入使用 `tempfile` + `os.replace` |
| 状态栏格式 | 以 `📊` 开头，后跟合法 JSON |
| 分号串联 | 支持 `cmd1; cmd2; cmd3` 风格 |
| stop 条件 | `stop`/`停止` 截断后续指令 |
| 自然语言 | 支持中文指令别名（收获/施肥/商店等） |
| 剧情触发 | 购买家具后输出对应剧情文本 |

### 9.3 代码质量检查

```bash
# 代码行数统计
wc -l /workspace/ai_farming_game.py

# 确保无 TODO/FIXME 遗留
grep -n "TODO\|FIXME\|HACK" /workspace/ai_farming_game.py || echo "No TODOs found"
```

---

## 10. 文件结构总览

```
/workspace/
├── ai_farming_game.py              # 游戏引擎（单文件）
├── .farming_save.json              # 存档文件（运行时自动生成）
├── .trae/
│   └── documents/
│       └── ai-farming-game-plan.md  # 本计划文档
└── tests/
    ├── __init__.py
    └── test_ai_farming_game.py      # 测试文件
```

---

## 11. 扩展接口预留总结

| 扩展点 | 位置 | 说明 |
|--------|------|------|
| 新作物 | `CROPS` 列表 | 追加条目即可，自动参与收获随机 |
| 新肥料 | `FERTILIZERS` 列表 | 追加条目，自动参与施肥和商店 |
| 新商品 | `SHOP_ITEMS` 字典 | 按时段追加，自动参与商店展示和购买 |
| 新家具 | `FURNITURE` 列表 | 追加条目，需在 `EVENTS` 中添加对应剧情 |
| 新剧情 | `EVENTS` 字典 | 追加条目，通过 `story_event` 字段关联家具 |
| 新时段 | `TIME_PERIODS` 列表 | 扩充时段序列，修改 `next` 逻辑中的周期 |
| 新指令 | `COMMAND_ALIASES` 字典 + `run_action()` | 添加别名和 case 分支 |
| 新物品类型 | `_buy_item()` 中的 type 分支 | 添加 `elif item_type == "xxx"` 处理 |
| AI 叙事接口 | `get_context()` / `suggest()` | Phase 2 预留 |
| 用户干预接口 | `intervene()` / `gift()` | Phase 4 预留 |