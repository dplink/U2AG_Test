# Phase 1 MVP 实现计划 — AI 原生回合制地格探索建设游戏

> **For agentic workers:** 逐任务执行，用 `- [ ]` 追踪。执行时严格按计划，代码含具体实现、测试先行（TDD）、每任务提交。
>
> **进度快照（续跑版）**：Task 0–4 `[x]` 已提交；Task 5 进行中（测试已写好，待实现 farm.py）。当前从 Task 5 续跑。
>
> **体验修复补记（playtest 驱动）**：全部 Task 0–13 已完成并提交。随后依据真实 playtest 补齐协议可观测性：
> - `protocol/state.py` 观察快照新增 `merchants`（商人价目表）、`crops`（作物参考价）、`action_points_left`、`story_hints`（目标引导）。
> - `core/game.py` 执行响应补 `action_points_left`。
> - 新增 `AGENT_PLAY_GUIDE.md`（游玩铁律：**禁止后台脚本批量通关，须在对话内逐决策帧展示思考**）。
> - 回归：`pytest -q` 全绿（53 passed）。

**Goal:** 用 Python 标准库交付无 GUI、纯控制台、供 LLM agent 通过命令行 JSON I/O 游玩的确定性 AI 原生游戏 MVP；核心交付物是 `protocol/` 结构化协议。

**Architecture:** 三层隔离——`core/` 纯逻辑无 I/O、无打印；`protocol/` 仅做快照/决策帧/校验（禁打印）；`interfaces/` 是可替换外壳。mulberry32 随机且 `{seed,state}` 序列化进存档；双层护栏（协议校验 + 引擎兜底回合级原子回滚）保证任何输入绝不抛异常、存档永不损坏；`save.json` 是唯一真源，观察快照恒定大小、脱离 LLM 上下文。

**Tech Stack:** Python 3.9+ 纯标准库（json/argparse/dataclasses/copy/pathlib），pytest 测试。

---

## 0. 先决决策（已锁定，勿改）

| 主题 | 决策 |
|---|---|
| 落地 | 平铺于 `/workspace`（`content/`、`protocol/` 已存在于此，不引入子目录避免复制） |
| 包入口 | `core/` `protocol/` `interfaces/` `tests/` 各含 `__init__.py`；入口 `cli.py` 于根：`python cli.py --seed <n>` |
| 新局参数 | `money=80`、`inventory={"wheat_seed":4}`、`turn=1`、`revealed_quadrants=["top_left"]`、`purchased_reveals=0`、AP/回合=4（读 crops `_meta`） |
| 开局商人 | 建局即用 seeded RNG 抽样 `merchants_today`（≤2 不重复），首回合可交易 |
| 作物生命周期 | `planted_turn`→`grown_at`(初始=植时回合，每 end_turn+1)→`matures_at=planted_turn+grows_turns` 成孰。`wilts_at=matures_at+retain`，超期枯萎清除并记录 `wilt` |
| 收获产量 | 每格收获 1 个 |
| 交易折扣 | 玩家卖商人收购价=`round(buys价 × buy_discount 或 base 0.75)`；玩家向商人买价=`sells` 原价。`direction` 以玩家视角：`sell`=卖（走 buys+折扣）、`buy`=买（走 sells） |
| 未实现动作 | `mine/fish/build` → 受控 `NOT_IMPLEMENTED` 错误（非崩溃） |
| `reveal` | 消费 effect=`reveal_quadrant` 道具 1 个，解锁指定象限 |
| AP 消耗 | 除 `end_turn` 外所有合法动作耗 1 点；`end_turn` 后重置 0 |
| 事件日志 | `EventsLog` 上限 200，观察快照只暴露最近 8 条（恒定 token 大小） |

---

## 文件结构（实施后应存在）

```
/workspace/
├─ cli.py                 # 入口
├─ core/  {__init__, rng, terrain, map_, farm, economy, turn, game}.py
├─ protocol/ {__init__, schema, state, actions, feedback}.py
├─ interfaces/ {__init__, cli}.py
├─ content/ {crops.json, merchants.json, terrain.json, items.json}
├─ tests/ {__init__, conftest, test_{rng,terrain,map,farm,feedback,economy,turn,game,actions,protocol_state,cli,integration,fuzz}.py}
├─ pytest.ini             # pythonpath = .
└─ save-schema.md
```

---

## Task 0: 骨架与测试基础

**Files:** Create `/workspace/core/__init__.py`, `/workspace/protocol/__init__.py`, `/workspace/interfaces/__init__.py`, `/workspace/tests/__init__.py`, `/workspace/pytest.ini`, `/workspace/tests/conftest.py`

- [ ] **Step 1: 初始 git 与空包**
```bash
cd /workspace && git rev-parse --is-inside-work-tree 2>/dev/null || git init
mkdir -p core protocol interfaces tests && touch core/__init__.py protocol/__init__.py interfaces/__init__.py tests/__init__.py
```

- [ ] **Step 2: 写 pytest 配置** `/workspace/pytest.ini`：
```ini
[pytest]
pythonpath = .
testpaths = tests
```

- [ ] **Step 3: 写 conftest** `/workspace/tests/conftest.py`：
```python
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import pytest
@pytest.fixture
def seed():
    return 20260818
```

- [ ] **Step 4: 冒烟**
```bash
cd /workspace && python -c "import core, protocol, interfaces; print('packages ok')" && pytest --version
```

- [ ] **Step 5: Commit** `chore: scaffold package dirs and pytest config`

---

## Task 1: content 数据表补齐

**Files:** Create `/workspace/content/terrain.json`, `/workspace/content/items.json`

- [ ] **Step 1: terrain.json**
```json
{
  "farm":       {"actions": ["plant", "harvest"], "tile_icon": "田"},
  "mine":       {"actions": ["mine"],            "tile_icon": "矿"},
  "water":      {"actions": ["fish"],            "tile_icon": "水"},
  "foundation": {"actions": ["build"],           "tile_icon": "基", "build_unlocked": false},
  "void":       {"actions": [],                  "tile_icon": "?"}
}
```

- [ ] **Step 2: items.json**
```json
{
  "_meta": {"version": 1},
  "reveal_quadrant":       {"display": "象限开图道具", "effect": "reveal_quadrant", "visibility": 1, "price": 120, "unlock_gate": 0},
  "reveal_quadrant_plus":  {"display": "高级开图道具", "effect": "reveal_quadrant", "visibility": 4, "price": 400, "unlock_gate": 20}
}
```

- [ ] **Step 3: 校验**
```bash
cd /workspace && python -c "import json;[json.load(open('content/%s'%f)) for f in 'terrain.json items.json crops.json merchants.json'.split()];print('content json ok')"
```

- [ ] **Step 4: Commit** `feat(content): add terrain and items data tables`

---

## Task 2: `core/rng.py` — mulberry32 + 序列化

**Files:** Create `/workspace/core/rng.py`, Tests `/workspace/tests/test_rng.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_rng.py`：
```python
from core.rng import Rng

def test_lockstep_deterministic():
    a, b = Rng(20260818), Rng(20260818)
    for _ in range(50):
        assert a.next_u32() == b.next_u32()
        assert a.next_float() == b.next_float()

def test_serialization_continuation():
    a = Rng(42)
    for _ in range(5): a.next_u32()
    snap = a.to_dict(); assert snap["algo"] == "mulberry32"
    b = Rng.from_dict(snap)
    for _ in range(25): assert a.next_u32() == b.next_u32()

def test_ranges():
    r = Rng(7)
    for _ in range(200):
        v = r.next_float(); assert 0.0 <= v < 1.0
        u = r.next_u32();   assert 0 <= u < 2**32
        i = r.randint(3, 9); assert 3 <= i <= 9
        assert r.choice(["w","x","y"]) in ["w","x","y"]

def test_chance_edges():
    r = Rng(1);  assert r.chance(1.0) is True
    r2 = Rng(1); assert r2.chance(0.0) is False
```

- [ ] **Step 2: 运行确认失败** `pytest tests/test_rng.py -v` → FAIL（`No module named 'core.rng'`）

- [ ] **Step 3: 实现** `/workspace/core/rng.py`：
```python
"""mulberry32 PRNG (single 32-bit state, period 2^32).
Reference: ContribKit wiki mulberry32 / Emanuele Feronato walkthrough (both identical)."""
_U32MASK = 0xFFFFFFFF
_WEYL = 0x6D2B79F5
_U32RANGE = 4294967296
def _u32(x): return int(x) & _U32MASK

class Rng:
    def __init__(self, seed):
        self.seed = _u32(seed); self.state = self.seed
    def next_u32(self):
        self.state = _u32(self.state + _WEYL)
        t = self.state
        t = _u32((t ^ (t >> 15)) * (t | 1))
        t = _u32(t ^ _u32(t + _u32((t ^ (t >> 7)) * (t | 61))))
        return _u32(t ^ (t >> 14))
    def next_float(self): return self.next_u32() / _U32RANGE
    def randint(self, lo, hi): return lo + (self.next_u32() % (hi - lo + 1))
    def choice(self, seq): return seq[self.randint(0, len(seq) - 1)]
    def shuffle(self, seq):
        out = list(seq)
        for i in range(len(out) - 1, 0, -1):
            j = self.randint(0, i); out[i], out[j] = out[j], out[i]
        return out
    def chance(self, p): return self.next_float() < p
    def to_dict(self): return {"algo": "mulberry32", "seed": self.seed, "state": self.state}
    @classmethod
    def from_dict(cls, d):
        obj = cls(d.get("seed", 0)); obj.state = _u32(d.get("state", obj.seed)); return obj
```

- [ ] **Step 4: 确认通过** `pytest tests/test_rng.py -v` → PASS
- [ ] **Step 5: Commit** `feat(core): mulberry32 rng with serializable state`

---

## Task 3: `core/terrain.py` + `core/map_.py` — 地形与迷雾

**Files:** Create `/workspace/core/terrain.py`, `/workspace/core/map_.py`, Tests `/workspace/tests/test_terrain.py`, `/workspace/tests/test_map.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_terrain.py`:
```python
from core.rng import Rng
from core.terrain import TERRAIN_KINDS, generate_terrain
def test_deterministic_generation(seed):
    assert generate_terrain(10, Rng(seed)) == generate_terrain(10, Rng(seed))
def test_all_valid_kinds(seed):
    flat = [g for row in generate_terrain(10, Rng(seed)) for g in row]
    assert len(flat) == 100 and set(flat) <= set(TERRAIN_KINDS)
def test_start_quadrant_has_farm(seed):
    grid = generate_terrain(10, Rng(seed))
    farm = sum(1 for y in range(5) for x in range(5) if grid[y][x] == "farm")
    assert farm >= 4
```

- [ ] **Step 2: 失败测试** `/workspace/tests/test_map.py`:
```python
from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map, QUADRANTS, quadrant_of, quadrant_coords, in_bounds
def make_map():
    m = Map(10, generate_terrain(10, Rng(20260818))); m.reveal_quadrant("top_left"); return m
def test_quadrant_mapping():
    assert quadrant_of(0,0)=="top_left" and quadrant_of(9,0)=="top_right"
    assert quadrant_of(0,9)=="bottom_left" and quadrant_of(9,9)=="bottom_right"
def test_quadrant_coords_cover():
    tl = set(quadrant_coords("top_left", 10))
    assert tl == {(x, y) for y in range(5) for x in range(5)}
def test_fog_start():
    m = make_map()
    assert m.is_revealed(0,0) is True and m.is_revealed(6,6) is False
def test_reveal_quadrant():
    m = make_map(); m.reveal_quadrant("top_right")
    assert m.is_revealed(5,0) is True and "top_right" in m.revealed_quadrants
def test_in_bounds_and_nearest():
    m = make_map()
    assert in_bounds(9,9,10) and not in_bounds(10,0,10)
    assert m.nearest_revealed(5,5, lambda t: t.terrain == "farm") is not None
```

- [ ] **Step 3: 运行确认失败** `pytest tests/test_terrain.py tests/test_map.py -v`

- [ ] **Step 4: 实现 terrain.py** `/workspace/core/terrain.py`:
```python
"""Seed-based terrain generation. Deterministic given rng call order."""
TERRAIN_KINDS = ("farm", "mine", "water", "foundation", "void")
_WEIGHTS = (0.34, 0.20, 0.18, 0.10, 0.18)

def generate_terrain(size, rng, force_start_farms=4):
    total = sum(_WEIGHTS)
    grid = []
    for _y in range(size):
        row = []
        for _x in range(size):
            r = rng.next_float(); cum = 0.0; kind = TERRAIN_KINDS[-1]
            for k, w in zip(TERRAIN_KINDS, _WEIGHTS):
                cum += w / total
                if r < cum: kind = k; break
            row.append(kind)
        grid.append(row)
    _ensure_start_farm(grid, size, force_start_farms)
    return grid

def _ensure_start_farm(grid, size, target):
    half = max(size // 2, 1)
    count = sum(1 for y in range(half) for x in range(half) if grid[y][x] == "farm")
    for y in range(half):
        for x in range(half):
            if count >= target: return
            if grid[y][x] != "farm": grid[y][x] = "farm"; count += 1
```

- [ ] **Step 5: 实现 map_.py** `/workspace/core/map_.py`:
```python
"""Grid, coordinates, fog layer (independent of terrain values)."""
from dataclasses import dataclass
from typing import Optional

QUADRANTS = ("top_left", "top_right", "bottom_left", "bottom_right")

@dataclass(eq=False)
class Tile:
    x: int; y: int; terrain: str; revealed: bool = False
    crop: Optional["Crop"] = None   # set by farm; avoids import cycle
    def to_dict(self):
        d = {"x": self.x, "y": self.y, "terrain": self.terrain, "revealed": self.revealed}
        if self.crop is not None: d["crop"] = self.crop.to_dict()
        return d

def quadrant_of(x, y, size=10):
    half = max(size // 2, 1)
    lr = "top" if y < half else "bottom"; bt = "left" if x < half else "right"
    return f"{lr}_{bt}"

def quadrant_coords(name, size=10):
    half = max(size // 2, 1)
    y0 = 0 if name.startswith("top") else half
    x0 = 0 if name.endswith("left") else half
    return [(x, y) for y in range(y0, min(y0 + half, size)) for x in range(x0, min(x0 + half, size))]

def in_bounds(x, y, size): return 0 <= x < size and 0 <= y < size

class Map:
    def __init__(self, size, terrain_grid):
        self.size = size
        self._tiles = [[Tile(x, y, terrain_grid[y][x]) for x in range(size)] for y in range(size)]
        self.revealed_quadrants = set()
    def tile(self, x, y): return self._tiles[y][x]
    def is_revealed(self, x, y): return self.tile(x, y).revealed
    def reveal(self, x, y): self.tile(x, y).revealed = True
    def reveal_quadrant(self, name):
        for x, y in quadrant_coords(name, self.size): self.reveal(x, y)
        self.revealed_quadrants.add(name)
    def revealed_tiles(self): return [t for row in self._tiles for t in row if t.revealed]
    def nearest_revealed(self, x, y, predicate):
        best, bd = None, None
        for t in self.revealed_tiles():
            if predicate(t):
                d = abs(t.x - x) + abs(t.y - y)
                if bd is None or d < bd: best, bd = (t.x, t.y), d
        return best
    def to_dict(self):
        return {"size": self.size, "revealed_quadrants": sorted(self.revealed_quadrants),
                "tiles": [t.to_dict() for t in self.revealed_tiles()]}
```

- [ ] **Step 6: 确认通过** `pytest tests/test_terrain.py tests/test_map.py -v` → PASS
- [ ] **Step 7: Commit** `feat(core): seeded terrain and fog map with quadrant reveal`

---

## Task 4: `protocol/feedback.py` — 有界事件日志（先做，消除对 farm 的依赖）

**Files:** Create `/workspace/protocol/feedback.py`, Tests `/workspace/tests/test_feedback.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_feedback.py`:
```python
from protocol.feedback import EventsLog
def test_record_and_recent_and_cap():
    log = EventsLog(cap=3)
    for i in range(5): log.record(t=i, type="x", n=i)
    assert log.to_list()[-1]["n"] == 4
    assert [e["n"] for e in log.recent(2)] == [3, 4]
    assert len(log.to_list()) == 3
def test_event_shape():
    log = EventsLog(); log.record(t=1, type="harvest", x=0, y=0, gain={"wheat": 1})
    ev = log.to_list()[0]
    assert ev["t"] == 1 and ev["type"] == "harvest" and ev["gain"] == {"wheat": 1}
```

- [ ] **Step 2: 运行确认失败** `pytest tests/test_feedback.py -v`
- [ ] **Step 3: 实现** `/workspace/protocol/feedback.py`:
```python
"""Bounded structured event log carried in the save, surfaced in observations."""
from collections import deque

class EventsLog:
    def __init__(self, cap=200, events=None):
        self.cap = cap; self._events = deque(events or [], maxlen=cap)
    def record(self, t, type, **data):
        ev = {"t": t, "type": type}; ev.update(data); self._events.append(ev)
    def recent(self, n): return list(self._events)[-n:]
    def to_list(self): return list(self._events)
    def __len__(self): return len(self._events)
    def to_dict(self): return {"cap": self.cap, "events": self.to_list()}
    @classmethod
    def from_dict(cls, d): return cls(cap=d.get("cap", 200), events=d.get("events", []))
```

- [ ] **Step 4: 确认通过** `pytest tests/test_feedback.py -v` → PASS
- [ ] **Step 5: Commit** `feat(protocol): bounded structured event log`

---

## Task 5: `core/farm.py` — 农业闭环

**Files:** Create `/workspace/core/farm.py`, Tests `/workspace/tests/test_farm.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_farm.py`:
```python
from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map
from core.farm import plant, harvest, advance_growth
from protocol.feedback import EventsLog

def first_farm_tile(m):
    for t in m.revealed_tiles():
        if t.terrain == "farm" and t.crop is None: return t.x, t.y
    raise AssertionError("no revealed empty farm tile")

def make_game_at():
    class Content:
        crops = {"wheat": {"grows_turns": 3}}
        crops_meta = {"retain_turns_default": 3}
    class G: pass
    g = G(); g.content = Content()
    g.map = Map(10, generate_terrain(10, Rng(20260818))); g.map.reveal_quadrant("top_left")
    g.inventory = {"wheat_seed": 4}; g.turn = 1; g.events = EventsLog()
    return g

def test_plant_consumes_seed_and_sets_crop():
    g = make_game_at(); x, y = first_farm_tile(g.map)
    plant(g, x, y, "wheat")
    assert g.inventory["wheat_seed"] == 3
    c = g.map.tile(x, y).crop
    assert c.kind == "wheat" and c.grown_at == 1 and c.matures_at == 4

def test_growth_maturity_harvest():
    g = make_game_at(); x, y = first_farm_tile(g.map)
    plant(g, x, y, "wheat")
    for _ in range(3): advance_growth(g); g.turn += 1
    c = g.map.tile(x, y).crop
    assert c.mature() is True and c.wilted(3) is False
    harvest(g, x, y)
    assert g.inventory["wheat"] == 1 and g.map.tile(x, y).crop is None

def test_wither_after_retain_turns():
    g = make_game_at(); x, y = first_farm_tile(g.map)
    plant(g, x, y, "wheat")  # matures_at=4, wilts_at=7
    for _ in range(9): advance_growth(g)
    assert g.map.tile(x, y).crop is None
```

- [ ] **Step 2: 运行确认失败** `pytest tests/test_farm.py -v`
- [ ] **Step 3: 实现** `/workspace/core/farm.py`:
```python
"""Farm loop: plant -> grow -> mature -> harvest; mature crops retain N turns."""
class Crop:
    def __init__(self, kind, planted_turn, grows_turns):
        self.kind = kind; self.planted_turn = planted_turn
        self.grown_at = planted_turn; self.matures_at = planted_turn + grows_turns
    def mature(self): return self.grown_at >= self.matures_at
    def wilted(self, retain_turns): return self.grown_at > self.matures_at + retain_turns
    def to_dict(self):
        return {"kind": self.kind, "planted_turn": self.planted_turn,
                "grown_at": self.grown_at, "matures_at": self.matures_at}
    @classmethod
    def from_dict(cls, d):
        c = cls(d["kind"], d["planted_turn"], 0)
        c.grown_at = d["grown_at"]; c.matures_at = d["matures_at"]; return c

def _seed(kind): return f"{kind}_seed"

def plant(game, x, y, crop_kind):
    crop_def = game.content.crops[crop_kind]
    game.inventory[_seed(crop_kind)] -= 1
    if game.inventory[_seed(crop_kind)] <= 0: del game.inventory[_seed(crop_kind)]
    tile = game.map.tile(x, y)
    tile.crop = Crop(crop_kind, game.turn, crop_def["grows_turns"])
    game.events.record(game.turn, "plant", x=x, y=y, crop=crop_kind)

def harvest(game, x, y):
    tile = game.map.tile(x, y); kind = tile.crop.kind
    game.inventory[kind] = game.inventory.get(kind, 0) + 1
    game.events.record(game.turn, "harvest", x=x, y=y, crop=kind, gain={kind: 1})
    tile.crop = None

def advance_growth(game):
    retain = game.content.crops_meta.get("retain_turns_default", 3)
    for t in game.map.revealed_tiles():
        c = t.crop
        if c is None: continue
        c.grown_at += 1
        if c.wilted(retain):
            game.events.record(game.turn, "wilt", x=t.x, y=t.y, crop=c.kind)
            t.crop = None
```

- [ ] **Step 4: 确认通过** `pytest tests/test_farm.py -v` → PASS
- [ ] **Step 5: Commit** `feat(core): crop lifecycle plant/grow/harvest/wither`

---

## Task 6: `core/economy.py` — 商人价差交易

**Files:** Create `/workspace/core/economy.py`, Tests `/workspace/tests/test_economy.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_economy.py`:
```python
from core.rng import Rng
from core.economy import buy_price, sell_price, trade, sample_merchants
from protocol.feedback import EventsLog

def make_game():
    class Content:
        crops = {"wheat": {"grows_turns": 3, "sell": 15, "seed_buy": 5}}
        crops_meta = {}
        merchants = {"farmer_vesh": {"buys": {"wheat": 15}, "sells": {"wheat_seed": 5, "reveal_quadrant": 120}, "buy_discount": 0.8}}
        merchants_meta = {"buy_discount_base": 0.75, "buy_discount_high": 0.9, "max_merchants_per_turn": 2}
    class G: pass
    g = G(); g.content = Content(); g.rng = Rng(1)
    g.money = 80; g.inventory = {"wheat": 8, "wheat_seed": 4}
    g.merchants_today = ["farmer_vesh"]; g.turn = 3; g.events = EventsLog()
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
    g = make_game(); s = sample_merchants(g)
    assert len(s) <= 2 and len(set(s)) == len(s)
```

- [ ] **Step 2: 运行确认失败** `pytest tests/test_economy.py -v`
- [ ] **Step 3: 实现** `/workspace/core/economy.py`:
```python
"""Merchant sampling, price-spread trading, discount buying."""
def _discount(game, mid):
    m = game.content.merchants[mid]
    return m["buy_discount"] if "buy_discount" in m else game.content.merchants_meta.get("buy_discount_base", 0.75)

def buy_price(game, mid, item):
    base = game.content.merchants[mid]["buys"][item]
    return int(round(base * _discount(game, mid)))

def sell_price(game, mid, item):
    return int(game.content.merchants[mid]["sells"][item])

def sample_merchants(game, k=None):
    meta = game.content.merchants_meta
    k = k or meta.get("max_merchants_per_turn", 2)
    ids = list(game.content.merchants)
    return game.rng.shuffle(ids)[:k]

def trade(game, mid, direction, item, qty):
    if direction == "sell":
        price = buy_price(game, mid, item); gain = price * qty
        game.money += gain
        game.inventory[item] -= qty
        if game.inventory[item] <= 0: del game.inventory[item]
        game.events.record(game.turn, "trade", merchant=mid, direction="sell", item=item, qty=qty, delta=gain)
    else:
        price = sell_price(game, mid, item); cost = price * qty
        game.money -= cost
        game.inventory[item] = game.inventory.get(item, 0) + qty
        game.events.record(game.turn, "trade", merchant=mid, direction="buy", item=item, qty=qty, delta=-cost)
```

- [ ] **Step 4: 确认通过** `pytest tests/test_economy.py -v` → PASS
- [ ] **Step 5: Commit** `feat(core): merchant price-spread trading`

---

## Task 7: `core/turn.py` — 动作分发 + end_turn

**Files:** Create `/workspace/core/turn.py`, Tests `/workspace/tests/test_turn.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_turn.py`:
```python
from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map
from core.farm import plant
from core.turn import end_turn
from protocol.feedback import EventsLog

def make_game():
    class Content:
        crops = {"wheat": {"grows_turns": 3}}
        crops_meta = {"retain_turns_default": 3}
        merchants = {"farmer_vesh": {}, "blacksmith": {}}
        merchants_meta = {"max_merchants_per_turn": 2, "buy_discount_base": 0.75}
        items = {"reveal_quadrant": {"effect": "reveal_quadrant"}}
        ap_per_turn = 4
    class G: pass
    g = G(); g.content = Content(); g.rng = Rng(9)
    g.map = Map(10, generate_terrain(10, Rng(111))); g.map.reveal_quadrant("top_left")
    g.turn = 1; g.inventory = {"wheat_seed": 2}
    g.action_points_used = 2; g.merchants_today = []
    g.purchased_reveals = 0; g.events = EventsLog()
    return g

def test_end_turn_advances_and_resets():
    g = make_game()
    tile = next(t for t in g.map.revealed_tiles() if t.terrain == "farm")
    plant(g, tile.x, tile.y, "wheat")
    end_turn(g)
    assert g.turn == 2 and g.action_points_used == 0
    assert tile.crop.grown_at == 2 and len(g.merchants_today) <= 2 and g.merchants_today

def test_reveal_consumes_item():
    g = make_game(); g.inventory["reveal_quadrant"] = 1
    from core.turn import execute_action
    execute_action(g, "reveal", {"quadrant": "top_right"})
    assert g.map.is_revealed(5, 0) is True and "reveal_quadrant" not in g.inventory
    assert g.purchased_reveals == 1
```

- [ ] **Step 2: 运行确认失败** `pytest tests/test_turn.py -v`
- [ ] **Step 3: 实现** `/workspace/core/turn.py`:
```python
"""Turn engine: action dispatch + end-of-turn settlement."""
from core import farm, economy

def execute_action(game, action, args):
    if action == "end_turn":
        return end_turn(game)
    game.action_points_used += 1
    handler = {
        "plant":   lambda g, a: farm.plant(g, a["x"], a["y"], a["crop_kind"]),
        "harvest": lambda g, a: farm.harvest(g, a["x"], a["y"]),
        "trade":   lambda g, a: economy.trade(g, a["merchant_id"], a["direction"], a["item"], a["qty"]),
        "reveal":  _reveal,
    }[action]
    return handler(game, args)

def _reveal(game, args):
    q = args["quadrant"]
    item = game.content.find_item_by_effect("reveal_quadrant")
    game.inventory[item] -= 1
    if game.inventory[item] <= 0: del game.inventory[item]
    game.map.reveal_quadrant(q); game.purchased_reveals += 1
    game.events.record(game.turn, "reveal", quadrant=q, item=item)

def end_turn(game):
    farm.advance_growth(game)
    game.turn += 1
    game.action_points_used = 0
    game.merchants_today = economy.sample_merchants(game)
    game.events.record(game.turn, "end_turn")
    return [ev for ev in game.events.recent(1)]
```

- [ ] **Step 4: 确认通过** `pytest tests/test_turn.py -v` → PASS
- [ ] **Step 5: Commit** `feat(core): action dispatch and end_turn settlement`

---

## Task 8: `core/game.py` — facade + 存档 + 原子回滚

**Files:** Create `/workspace/core/game.py`, Tests `/workspace/tests/test_game.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_game.py`:
```python
import copy, json, tempfile, os
from core.game import Game

def test_new_save_load_continuity(seed):
    with tempfile.TemporaryDirectory() as d:
        save = os.path.join(d, "save.json")
        g1 = Game.new(seed, save_path=save)
        o1 = g1.observe()
        assert o1["turn"] == 1 and o1["money"] == 80
        farm = next(t for t in g1.state.map.revealed_tiles() if t.terrain == "farm")
        r1 = g1.execute(json.dumps({"schema_v": 1, "action": "plant",
                                    "args": {"x": farm.x, "y": farm.y, "crop_kind": "wheat"}}))
        assert r1["ok"] is True
        g2 = Game.load(save)
        assert g2.state.turn == g1.state.turn
        assert g2.state.map.tile(farm.x, farm.y).crop is not None
        assert g2.state.rng.to_dict() == g1.state.rng.to_dict()

def test_bad_input_returns_error_no_side_effect(seed):
    with tempfile.TemporaryDirectory() as d:
        save = os.path.join(d, "save.json")
        g = Game.new(seed, save_path=save)
        before = copy.deepcopy(g.state.to_dict())
        r = g.execute("# not json")
        assert r["ok"] is False and r["error"]["code"] == "PARSE_ERROR"
        assert g.state.to_dict() == before

def test_observe_schema_shape(seed):
    with tempfile.TemporaryDirectory() as d:
        g = Game.new(seed, save_path=os.path.join(d, "s.json"))
        o = g.observe()
        assert o["schema_v"] == 1 and o["map"]["size"] == 10
        assert "plant" in o["legal_actions"] and o["action_points_total"] == 4
```

- [ ] **Step 2: 运行确认失败** `pytest tests/test_game.py -v`
- [ ] **Step 3: 实现** `/workspace/core/game.py`:
```python
"""GameState assembly + the ONLY execution facade with two-layer guardrail."""
import copy, json, pathlib
from dataclasses import dataclass
from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map
from core import turn, economy
from protocol.feedback import EventsLog
from protocol import actions, state

SAVE_VERSION = 1
START_MONEY = 80
START_INVENTORY = {"wheat_seed": 4}
DEFAULT_SAVE = pathlib.Path("save.json")
_CONTENT_DIR = pathlib.Path(__file__).resolve().parent.parent / "content"

@dataclass
class Content:
    crops: dict; crops_meta: dict; terrain: dict; items: dict
    merchants: dict; merchants_meta: dict
    @property
    def ap_per_turn(self): return int(self.crops_meta.get("action_points_per_turn", 4))
    def find_item_by_effect(self, effect):
        for k, v in self.items.items():
            if v.get("effect") == effect: return k
        raise KeyError(effect)

def load_content():
    def _r(n): return json.loads((_CONTENT_DIR / n).read_text(encoding="utf-8"))
    crops = _r("crops.json"); merch = _r("merchants.json")
    return Content(
        crops={k: v for k, v in crops.items() if not k.startswith("_")},
        crops_meta=crops.get("_meta", {}),
        terrain={k: v for k, v in _r("terrain.json").items() if not k.startswith("_")},
        items={k: v for k, v in _r("items.json").items() if not k.startswith("_")},
        merchants={k: v for k, v in merch.items() if not k.startswith("_")},
        merchants_meta=merch.get("_meta", {}))

class GameState:
    def __init__(self, content, rng, game_map):
        self.content = content; self.rng = rng; self.map = game_map
        self.turn = 1; self.money = START_MONEY
        self.inventory = dict(START_INVENTORY)
        self.action_points_used = 0
        self.merchants_today = []; self.purchased_reveals = 0
        self.events = EventsLog()
    def to_dict(self):
        return {"version": SAVE_VERSION, "seed": self.rng.seed, "rng": self.rng.to_dict(),
                "turn": self.turn, "money": self.money, "inventory": self.inventory,
                "merchants_today": self.merchants_today, "purchased_reveals": self.purchased_reveals,
                "map": self.map.to_dict(), "events": self.events.to_dict()}
    @classmethod
    def from_dict(cls, d, content):
        from core.farm import Crop
        rng = Rng.from_dict(d["rng"])
        tiles = {(t["x"], t["y"]): t for t in d["map"]["tiles"]}
        m = Map(d["map"]["size"], generate_terrain(d["map"]["size"], Rng(d["seed"])))
        for (x, y), td in tiles.items():
            m.tile(x, y).revealed = True
            if td.get("crop"): m.tile(x, y).crop = Crop.from_dict(td["crop"])
        for q in d["map"].get("revealed_quadrants", []): m.revealed_quadrants.add(q)
        gs = cls(content, rng, m)
        gs.turn = d["turn"]; gs.money = d["money"]; gs.inventory = d["inventory"]
        gs.merchants_today = d["merchants_today"]
        gs.purchased_reveals = d.get("purchased_reveals", 0)
        gs.events = EventsLog.from_dict(d.get("events", {"events": []}))
        return gs

class Game:
    def __init__(self, content, gs, save_path):
        self.content = content; self.state = gs
        self.save_path = pathlib.Path(save_path)
        self._last_saved = copy.deepcopy(gs)
    @classmethod
    def new(cls, seed, save_path=DEFAULT_SAVE, content=None):
        content = content or load_content()
        rng = Rng(seed)
        m = Map(10, generate_terrain(10, rng)); m.reveal_quadrant("top_left")
        gs = GameState(content, rng, m)
        gs.merchants_today = economy.sample_merchants(gs)
        game = cls(content, gs, save_path); game._persist(); return game
    @classmethod
    def load(cls, save_path=DEFAULT_SAVE, content=None):
        content = content or load_content()
        d = json.loads(pathlib.Path(save_path).read_text(encoding="utf-8"))
        return cls(content, GameState.from_dict(d, content), save_path)
    def observe(self): return state.build_observation(self.state)
    def execute(self, raw):
        try:
            parsed = actions.parse_decision_frame(raw)
            if not parsed["ok"]: return parsed
            frame = parsed["frame"]
            val = actions.validate_action(self.state, frame["action"], frame["args"])
            if not val["ok"]: return val
            turn.execute_action(self.state, frame["action"], val["args"])
            self._persist(); self._last_saved = copy.deepcopy(self.state)
            return {"ok": True, "turn": self.state.turn, "action": frame["action"],
                    "events": self.state.events.recent(8)}
        except Exception as e:
            self._rollback()
            return {"ok": False, "error": {"code": "INTERNAL_ERROR", "message": str(e),
                                           "hint": ["已安全回滚到上一回合存档"]}}
    def _persist(self):
        self.save_path.write_text(json.dumps(self.state.to_dict(), ensure_ascii=False), encoding="utf-8")
    def _rollback(self):
        if self._last_saved is not None:
            self.state = copy.deepcopy(self._last_saved)
            try: self._persist()
            except Exception: pass
```

- [ ] **Step 4: 确认通过** `pytest tests/test_game.py -v` → PASS
- [ ] **Step 5: Commit** `feat(core): game facade, save/load, atomic rollback`

---

## Task 9: `protocol/schema.py` + `protocol/state.py` — 观察 schema

**Files:** Create `/workspace/protocol/schema.py`, `/workspace/protocol/state.py`, Tests `/workspace/tests/test_protocol_state.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_protocol_state.py`:
```python
import json, tempfile, os
from core.game import Game
from protocol.schema import SCHEMA_VERSION, IMPLEMENTED_ACTIONS
def _game():
    with tempfile.TemporaryDirectory() as d: return Game.new(20260818, os.path.join(d, "s.json"))
def test_observation_contract():
    o = _game().observe()
    assert o["schema_v"] == SCHEMA_VERSION
    assert set(["turn","money","inventory","map","events","legal_actions","action_points_total"]).issubset(o)
def test_map_revealed_only_top_left():
    for t in _game().observe()["map"]["tiles"]:
        assert t["revealed"] and t["x"] < 5 and t["y"] < 5
def test_constant_size_events():
    g = _game()
    for _ in range(30):
        g.execute(json.dumps({"schema_v":1,"action":"end_turn","args":{}}))
    assert len(g.observe()["events"]) <= 8
def test_actions_legal():
    o = _game().observe()
    assert "plant" in o["legal_actions"]
    assert all(a in IMPLEMENTED_ACTIONS for a in o["legal_actions"])
```

- [ ] **Step 2: 运行确认失败** `pytest tests/test_protocol_state.py -v`
- [ ] **Step 3: 实现 schema.py** `/workspace/protocol/schema.py`:
```python
"""Versioned schema constants. Bump SCHEMA_VERSION when observable shape breaks compat."""
SCHEMA_VERSION = 1
IMPLEMENTED_ACTIONS = ("plant", "harvest", "trade", "reveal", "end_turn")
KNOWN_BUT_NOT_IMPLEMENTED = ("mine", "fish", "build")
DECISION_FRAME_REQUIRED = ("schema_v", "action")
DECISION_FRAME_OPTIONAL = ("args", "intent", "plan", "step", "rationale", "cost")
QUADRANTS = ("top_left", "top_right", "bottom_left", "bottom_right")
```

- [ ] **Step 4: 实现 state.py** `/workspace/protocol/state.py`:
```python
"""Constant-size per-turn observation snapshot (schema v1)."""
from protocol.schema import SCHEMA_VERSION, IMPLEMENTED_ACTIONS

def build_observation(gs):
    tiles = []
    for t in gs.map.revealed_tiles():
        entry = {"x": t.x, "y": t.y, "terrain": t.terrain, "revealed": True}
        if t.crop is not None:
            entry["crop"] = {"kind": t.crop.kind, "grown_at": t.crop.grown_at,
                             "matures_at": t.crop.matures_at}
        tiles.append(entry)
    return {
        "schema_v": SCHEMA_VERSION, "turn": gs.turn, "money": gs.money,
        "action_points_used": gs.action_points_used,
        "action_points_total": gs.content.ap_per_turn,
        "inventory": dict(gs.inventory),
        "map": {"size": gs.map.size, "size_x": gs.map.size, "size_y": gs.map.size,
                "revealed": [[t.x, t.y] for t in gs.map.revealed_tiles()], "tiles": tiles},
        "merchants_today": gs.merchants_today,
        "events": gs.events.recent(8),
        "legal_actions": list(IMPLEMENTED_ACTIONS),
        "story_hints": [],
    }
```

- [ ] **Step 5: 确认通过** `pytest tests/test_protocol_state.py -v` → PASS
- [ ] **Step 6: Commit** `feat(protocol): versioned observation schema and snapshot builder`

---

## Task 10: `protocol/actions.py` — 决策帧解析 + 校验 + 结构化错误

**Files:** Create `/workspace/protocol/actions.py`, Tests `/workspace/tests/test_actions.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_actions.py`:
```python
import json, tempfile, os
from core.game import Game
from protocol.actions import parse_decision_frame, validate_action
def _game():
    with tempfile.TemporaryDirectory() as d: return Game.new(42, os.path.join(d, "s.json"))
def _parse(raw): return parse_decision_frame(raw)["ok"]
def test_parse_errors():
    g = _game()
    assert _parse("not json") is False and _parse("[1,2,3]") is False
    assert _parse('{"action":"plant"}') is False
    assert _parse(json.dumps({"schema_v":999,"action":"plant"})) is False
    assert _parse(json.dumps({"schema_v":1,"action":"frobnicate"})) is False
def test_validate_plant_errors_and_hints():
    g = _game()
    farm = next(t for t in g.state.map.revealed_tiles() if t.terrain == "farm")
    r = validate_action(g.state, "plant", {"x":7,"y":7,"crop_kind":"wheat"})
    assert not r["ok"] and r["error"]["code"] == "TILE_NOT_REVEALED"
    r = validate_action(g.state, "plant", {"x":12,"y":0,"crop_kind":"wheat"})
    assert r["error"]["code"] == "INVALID_TARGET"
    r = validate_action(g.state, "plant", {"x":farm.x,"y":farm.y,"crop_kind":"unobtanium"})
    assert r["error"]["code"] == "UNKNOWN_CROP"
def test_validate_reveal():
    g = _game()
    r = validate_action(g.state, "reveal", {"quadrant":"north_west"})
    assert r["error"]["code"] == "INVALID_TARGET"
    r = validate_action(g.state, "reveal", {"quadrant":"top_left"})
    assert r["error"]["code"] == "QUADRANT_ALREADY_REVEALED"
```

- [ ] **Step 2: 运行确认失败** `pytest tests/test_actions.py -v`
- [ ] **Step 3: 实现** `/workspace/protocol/actions.py`:
```python
"""Layer-1 guardrail: parse + validate any instruction into a controlled response."""
import json
from protocol import schema

def error(code, message, hint=None):
    return {"ok": False, "error": {"code": code, "message": message, "hint": hint or []}}

def parse_decision_frame(raw):
    if not isinstance(raw, str): raw = json.dumps(raw)
    try:
        obj = json.loads(raw)
    except Exception:
        return error("PARSE_ERROR", "无法解析为 JSON 决策帧",
                     ['参考: {"schema_v":1,"action":"end_turn","args":{}}'])
    if not isinstance(obj, dict): return error("PARSE_ERROR", "决策帧必须是 JSON 对象")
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
    if not isinstance(args, dict): return error("INVALID_ARGS", "args 必须是对象")
    return {"ok": True, "frame": {"schema_v": obj["schema_v"], "action": action, "args": args}}

def _int_arg(args, key):
    val = args.get(key)
    try: return int(val) if val is not None else None
    except (TypeError, ValueError): return None

def _in_bounds(gs, x, y): return 0 <= x < gs.map.size and 0 <= y < gs.map.size

def validate_action(gs, action, args):
    from core.map_ import QUADRANTS
    ap = gs.content.ap_per_turn
    if gs.action_points_used >= ap:
        return error("NO_ACTION_POINTS", "行动点已用尽，请 end_turn", ["可 end_turn 进入下一回合"])
    if action == "end_turn":
        return {"ok": True, "args": args}
    if action == "plant":
        x, y, crop_kind = _int_arg(args, "x"), _int_arg(args, "y"), args.get("crop_kind")
        if not (_in_bounds(gs, x or -1, y or -1)): return error("INVALID_TARGET", "坐标越界")
        if not gs.map.is_revealed(x, y): return error("TILE_NOT_REVEALED", "迷雾未解锁，无法操作")
        t = gs.map.tile(x, y)
        if t.terrain != "farm":
            near = gs.map.nearest_revealed(x, y, lambda e: e.terrain == "farm")
            return error("INVALID_TARGET", f"该地格不是耕地 (terrain={t.terrain})",
                         [f"可尝试最近耕地: {list(near) if near else '无'}"])
        if crop_kind not in gs.content.crops: return error("UNKNOWN_CROP", f"未知作物: {crop_kind}",
                            [f"可用: {', '.join(gs.content.crops)}"])
        if t.crop is not None: return error("TILE_OCCUPIED", "该格已有作物，请先收获")
        seed = f"{crop_kind}_seed"
        if gs.inventory.get(seed, 0) < 1:
            return error("INSUFFICIENT_INVENTORY", f"缺少 {seed}", [f"可向商人 buy {seed}"])
        return {"ok": True, "args": {"x": x, "y": y, "crop_kind": crop_kind}}
    if action == "harvest":
        x, y = _int_arg(args, "x"), _int_arg(args, "y")
        if not _in_bounds(gs, x or -1, y or -1): return error("INVALID_TARGET", "坐标越界")
        if not gs.map.is_revealed(x, y): return error("TILE_NOT_REVEALED", "该格未揭示")
        t = gs.map.tile(x, y)
        if t.crop is None: return error("NOTHING_TO_HARVEST", "该格没有作物")
        if not t.crop.mature(): return error("NOT_MATURE", f"{t.crop.kind} 尚未成熟")
        return {"ok": True, "args": {"x": x, "y": y}}
    if action == "trade":
        mid, direction, item = args.get("merchant_id"), args.get("direction"), args.get("item")
        qty = _int_arg(args, "qty")
        if qty is None or qty < 1: return error("INVALID_AMOUNT", "qty 必须是正整数")
        if direction not in ("buy", "sell"): return error("INVALID_DIRECTION", "direction 只能是 buy/sell")
        if mid not in gs.merchants_today:
            return error("MERCHANT_NOT_PRESENT", f"商人 {mid} 今天不在",
                         [f"今日: {', '.join(gs.merchants_today)}"])
        m = gs.content.merchants[mid]
        table = m.get("buys") if direction == "sell" else m.get("sells")
        if item not in (table or {}):
            return error("INVALID_ITEM", f"{mid} {direction} 不收 {item}", [f"支持: {', '.join(table or {})}"])
        if direction == "sell" and gs.inventory.get(item, 0) < qty:
            return error("INSUFFICIENT_INVENTORY", f"库存不足")
        if direction == "buy":
            from core.economy import sell_price
            if gs.money < sell_price(gs, mid, item) * qty:
                return error("INSUFFICIENT_MONEY", "金币不足购买")
        return {"ok": True, "args": {"merchant_id": mid, "direction": direction, "item": item, "qty": qty}}
    if action == "reveal":
        q = args.get("quadrant")
        if q not in QUADRANTS: return error("INVALID_TARGET", f"未知象限: {q}", [f"象限: {', '.join(QUADRANTS)}"])
        if q in gs.map.revealed_quadrants: return error("QUADRANT_ALREADY_REVEALED", f"{q} 已解锁")
        item = gs.content.find_item_by_effect("reveal_quadrant")
        if gs.inventory.get(item, 0) < 1:
            return error("INSUFFICIENT_INVENTORY", "需要开图道具", ["可向商人 buy 后 reveal"])
        return {"ok": True, "args": {"quadrant": q}}
    return error("NOT_IMPLEMENTED", f"动作 {action} 未实现")
```

- [ ] **Step 4: 确认通过** `pytest tests/test_actions.py -v` → PASS
- [ ] **Step 5: Commit** `feat(protocol): decision-frame parser and state-aware validator`

---

## Task 11: `interfaces/cli.py` + 入口 `cli.py`

**Files:** Create `/workspace/interfaces/cli.py`, `/workspace/cli.py`, Tests `/workspace/tests/test_cli.py`

- [ ] **Step 1: 失败测试** `/workspace/tests/test_cli.py`:
```python
import io, json, tempfile, os
from interfaces.cli import run_cli
from core.game import Game
def test_run_cli_e2e(seed):
    inp = io.StringIO(json.dumps({"schema_v":1,"action":"end_turn","args":{}})+"\n")
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as d:
        g = Game.new(seed, save_path=os.path.join(d, "s.json"))
        run_cli(g, inp, out)
        lines = [json.loads(l) for l in out.getvalue().splitlines() if l.strip()]
        assert lines[0]["schema_v"] == 1
        result = next(l for l in lines[1:] if "ok" in l)
        assert result["ok"] is True and result["action"] == "end_turn"
```

- [ ] **Step 2: 运行确认失败** `pytest tests/test_cli.py -v`
- [ ] **Step 3: 实现 interfaces/cli.py** `/workspace/interfaces/cli.py`:
```python
"""Minimal agent-facing console shell. Read decision-frame lines, emit JSON lines.
The CUI/GUI layer replaces this file entirely; core/protocol untouched."""
import json

def run_cli(game, in_stream, out_stream):
    def emit(obj): out_stream.write(json.dumps(obj, ensure_ascii=False) + "\n")
    emit(game.observe())
    while True:
        line = in_stream.readline()
        if not line: break
        line = line.strip()
        if not line: continue
        result = game.execute(line)
        emit(result)
        if result.get("ok"): emit(game.observe())
```

- [ ] **Step 4: 实现入口** `/workspace/cli.py`:
```python
#!/usr/bin/env python3
"""Entry point: python cli.py --seed <n>  (loads save.json if exists)."""
import argparse, pathlib, sys
from core.game import Game, load_content

def main(argv=None):
    ap = argparse.ArgumentParser(description="AI-native grid game CLI")
    ap.add_argument("--seed", type=int, default=20260818, help="seed for a NEW game")
    ap.add_argument("--save", default="save.json", help="path to save file")
    ap.add_argument("--force-new", action="store_true", help="start fresh, overwrite save")
    args = ap.parse_args(argv)
    save_path = pathlib.Path(args.save); content = load_content()
    if save_path.exists() and not args.force_new:
        game = Game.load(save_path, content=content)
    else:
        game = Game.new(args.seed, save_path=save_path, content=content)
    from interfaces.cli import run_cli
    run_cli(game, sys.stdin, sys.stdout)

if __name__ == "__main__":
    main()
```

- [ ] **Step 5: 冒烟**
```bash
cd /workspace && echo '{"schema_v":1,"action":"end_turn","args":{}}' | python cli.py --seed 20260818 --save /tmp/agent-smoke.json | head -c 400
```
Expected: 首行含 `"schema_v":1`，随后含 `"ok":true`

- [ ] **Step 6: 确认通过** `pytest tests/test_cli.py -v` → PASS
- [ ] **Step 7: Commit** `feat(interfaces): minimal JSON-line CLI and cli entrypoint`

---

## Task 12: 集成回归 + fuzz 验收

**Files:** Create `/workspace/tests/test_integration.py`, `/workspace/tests/test_fuzz.py`

- [ ] **Step 1: 集成正向循环** `/workspace/tests/test_integration.py`:
```python
import json, tempfile, os
from core.game import Game
def test_full_positive_loop(seed):
    with tempfile.TemporaryDirectory() as d:
        save = os.path.join(d, "s.json"); g = Game.new(seed, save_path=save)
        tile = next(t for t in g.state.map.revealed_tiles() if t.terrain == "farm" and t.crop is None)
        x, y = tile.x, tile.y
        def act(a, args):
            r = g.execute(json.dumps({"schema_v":1,"action":a,"args":args}))
            assert r["ok"] is True, r; return r
        act("plant", {"x":x,"y":y,"crop_kind":"wheat"})
        for _ in range(3): act("end_turn", {})
        assert g.state.map.tile(x, y).crop.mature()
        act("harvest", {"x":x,"y":y}); assert g.state.inventory["wheat"] == 1
        sold = False
        for _ in range(10):
            mid = next((m for m in g.state.merchants_today if "wheat" in g.content.merchants[m].get("buys", {})), None)
            if mid is not None and g.state.inventory.get("wheat",0) >= 1:
                act("trade", {"merchant_id":mid,"direction":"sell","item":"wheat","qty":1}); sold = True; break
            else: act("end_turn", {})
        assert sold, "应在若干回合内遇到收小麦的商人"
        mid = g.state.merchants_today[0]
        if "reveal_quadrant" in g.content.merchants[mid].get("sells", {}):
            act("trade", {"merchant_id":mid,"direction":"buy","item":"reveal_quadrant","qty":1})
            act("reveal", {"quadrant":"top_right"})
            assert g.state.map.is_revealed(5, 0) is True
```

- [ ] **Step 2: 护栏 fuzz** `/workspace/tests/test_fuzz.py`:
```python
import copy, json, random, tempfile, os, itertools
from core.game import Game
def _inputs():
    rnd = random.Random(12345)
    seeds = ["", "not json", "[]", '"str"', "null", "{}",
             '{"schema_v":1,"action":"plant","args":{"x":999,"y":-1}}',
             '{"schema_v":"1","action":"end_turn","args":{}}',
             '{"schema_v":1,"action":"trade","args":{"qty":-3}}',
             '{"schema_v":1,"action":"reveal","args":{"quadrant":"x"}}',
             '{"' + 'a'*5000 + '":1}',
             '{"schema_v":1,"action":123,"args":{}}']
    yield from seeds
    acts = ["plant","harvest","trade","reveal","end_turn"]
    for _ in range(300):
        frame = {"schema_v":1,"action":rnd.choice(acts),"args":{}}
        if rnd.random() < 0.3:
            frame["args"] = {"x":rnd.randint(-5,15),"y":rnd.randint(-5,15),"crop_kind":rnd.choice(["wheat","zzz",4])}
        elif rnd.random() < 0.2:
            frame["args"] = {"merchant_id":rnd.choice(["farmer_vesh","nope"]),"direction":rnd.choice(["buy","sell","x"]),"item":rnd.choice(["wheat","ore"]),"qty":rnd.randint(-4,20)}
        elif rnd.random() < 0.1:
            frame["args"] = {"quadrant":rnd.choice(["top_left","mars"])}
        if rnd.random() < 0.15: frame["schema_v"] = rnd.choice([0,2,"1",None])
        yield json.dumps(frame)
def test_fuzz_never_raises_and_state_consistent(seed):
    with tempfile.TemporaryDirectory() as d:
        g = Game.new(seed, save_path=os.path.join(d, "s.json"))
        for raw in itertools.islice(_inputs(), 400):
            before = copy.deepcopy(g.state.to_dict())
            res = g.execute(raw)
            assert isinstance(res, dict)
            if res["ok"]: assert "turn" in res
            else:
                assert isinstance(res.get("error",{}).get("code"), str)
                assert g.state.to_dict() == before
            d2 = g.state.to_dict()
            assert isinstance(d2["rng"]["state"], int) and 0 <= d2["rng"]["state"] < 2**32
def test_ok_paths_advance_cleanly(seed):
    with tempfile.TemporaryDirectory() as d:
        g = Game.new(seed, save_path=os.path.join(d, "s.json"))
        for _ in range(40):
            assert g.execute(json.dumps({"schema_v":1,"action":"end_turn","args":{}}))["ok"] is True
        assert g.state.turn == 41
```

- [ ] **Step 3: 全量回归**
```bash
cd /workspace && pytest -q
```
Expected: 全部 PASS

- [ ] **Step 4: Commit** `test: full positive loop regression and dirty fuzz for dual guardrail`

---

## Task 13: `save-schema.md` 存档说明

**Files:** Create `/workspace/save-schema.md`

- [ ] **Step 1: 写文档**
```markdown
# save.json 存档格式 (version 1)
- `version`: 存档版本（=1）
- `seed` / `rng`: 建局种子与 mulberry32 状态 `{algo,seed,state}`，`state` 是关键，存盘即精确复现
- `turn` / `money` / `inventory` / `purchased_reveals`: 玩家经济
- `action_points_used`: 本回合已用 AP（end_turn 重置为 0，无需持久 total）
- `merchants_today`: 今日在场商人 id
- `map`: `{size, revealed_quadrants, tiles}`；tiles 仅存已揭示格，crop 记 `{kind, planted_turn, grown_at, matures_at}`
- `events`: 有界事件日志（cap 200）
约束：`python cli.py --save <path>` 无缝续跑，存档即唯一真源，与 LLM 上下文无关。
```

- [ ] **Step 2: Commit** `docs: save schema reference and deterministic re-run contract`

---

## 验收清单（全部满足才算完成）

- [ ] `python cli.py --seed 20260818` 可启动，首行输出合法 JSON 观察快照
- [ ] 通过 CLI 完成「种→收→卖→买种子→开图」正向循环（Task 12 集成测试）
- [ ] 400 条脏输入下 `pytest tests/test_fuzz.py` 全部通过：永不抛异常、失败零副作用、RNG 状态合法
- [ ] `pytest -q` 全量通过（确定性）
- [ ] 同 seed 两次运行输出完全一致
- [ ] `core/`、`protocol/` 内无 `print`（仅 interfaces/cli 写注入流）

## 假设与决策记录

1. **Project 平铺于 /workspace**：`content/`、`protocol/` 已存在于此，不引入子目录，避免复制数据与协议。
2. **事件日志前置（Task 4）**：原计划中 `farm.py` 依赖事件日志，故 feedabck 排到 farm 之前，消除依赖顺序问题。
3. **收割产量 1 个/格**：MVP 简化；后续可扩展。
4. **UI 输出走注入流**：`interfaces/cli.py` 用 `in_stream/out_stream` 参数而非直接 `print`，便于测试注入。
5. **`Game.new/load` 的内容加载/装配错误可抛异常**：属服务器装配，非玩家动作，不纳入护栏；护栏只覆盖 `Game.execute`。
6. **决策帧 `intent/plan/step/rationale/cost` 字段**：MVP 阶段 schema 声明 + 类型软校验，不在 actions 执行逻辑中强制，后续 CUI 阶段消费。