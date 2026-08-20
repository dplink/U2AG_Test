# PROJECT_SPEC — AI 原生回合制地格探索建设游戏

> 本规格已与需求方逐点敲定（含本文底部的「未决待办」），供新线程 vibe coding 直接使用。
> 核心原则：**Agent 是玩家，用户是观察者/协作者**。Phase 1 交付物是 `protocol/` 结构化协议，而非"能玩的界面"。

---

## 0. 项目定性

- **品类**：AI 原生（agent-native）二维网格探索建设游戏，类似 Minecraft / 星谷露的玩法内核，采用 4X（Civilization / Stellaris）风格的回合制。
- **核心创新**：假设玩家为 LLM agent，通过**命令行 I/O** 控制进程；重视 AI 的**思路展示与决策反馈**，而非人类点击-选择的图形渲染 I/O。
- **观察者**：用户作为旁观/协作者，逐回合查看 agent 的思考与事件。

---

## 1. 核心设计决策（已敲定，勿再更改）

| 主题 | 决策 |
|---|---|
| 玩家本体 | **无位置、全局视角**，纯资源经营，无移动 |
| 地图 | 10×10，地形由**种子固定生成**，生成可复现 |
| 迷雾 | 迷雾是**独立图层**；开局解锁左上 5×5 象限，其余 3 个象限需**开图道具**按「片(象限)」解锁 |
| 开图道具 | 仅解锁迷雾，**不改地形**；允许不同大小道具、随进度解锁更强道具（**后置不急**） |
| 地格类型 | 耕地/矿产/地基/水池/其他（数据驱动，可扩展） |
| 回合 | 4X 风格：一回合内完成全部动作 → 主动 `end_turn` → 回合末结算（生长/产量++） |
| 空转回合 | 需主动 `end_turn`，agent 可等待 |
| 作物成熟 | 成熟后留存 N 回合，不过度惩罚 |
| 随机性 | mulberry32，状态 `{seed, state}` **序列化进存档**，可精确复现 |
| 存档 | 单 JSON 文件 |
| 失败处理 | 宽松失败（不删档，只"卡住提示"） |
| 数值 | MVP 手动拍数写入 `content/*.json`，不硬编码 |
| Agent 容错 | 非法动作返回**结构化错误**，不崩溃；错误中轻量提示近似合法动作 |
| MVP 范围 | 农业地格全闭环 + 最小商人交易 + 迷雾开图道具 |

---

## 2. 架构分层（规避展示层迭代大改的关键）

**分层的铁律：`core/` 与 `protocol/` 内禁止任何界面/打印代码；`interfaces/` 只是可替换外壳。**

```
game_agent_grid/                  # 项目根（包名可自定义）
├─ core/                          # 领域核心：纯逻辑、确定性、无 I/O
│   ├─ __init__.py
│   ├─ rng.py                     # mulberry32 实现 + 状态序列化
│   ├─ terrain.py                 # 种子化地形生成（地格类型/初始资源）
│   ├─ map_.py                    # 网格、坐标、迷雾(已解锁片/格)
│   ├─ entities.py                # 作物、矿物、鱼、商人、玩家库存
│   ├─ farm.py                    # 农业地格逻辑：播种/生长/成熟/收获
│   ├─ turn.py                    # 回合引擎：动作分发、结算、end_turn
│   ├─ economy.py                 # 价格表、商人生成、交易结算
│   └─ game.py                    # GameState 组装与顶层流程（facade）
├─ content/                       # 数据驱动配置（零硬编码）
│   ├─ crops.json                 # 各作物：生长回合/季节/售价/留存量
│   ├─ terrain.json               # 地格类型及可承载动作
│   ├─ merchants.json             # 商人类型×收购/售出表
│   ├─ items.json                 # 通用物品（含开图道具定义）
│   └─ collectibles.json          # 藏品+剧情文本（后置 Phase2/3）
├─ protocol/                      # ★ AI 适配层（Phase1 核心交付物）
│   ├─ __init__.py
│   ├─ _design.md                 # 协议设计文档：决策帧/状态剥离/双层护栏
│   ├─ schema.py                  # 版本化观察 schema 常量
│   ├─ state.py                   # GameState serialization → JSON 观察
│   ├─ actions.py                 # 动作枚举 + 参数校验 + 结构化错误
│   └─ feedback.py                # 逐回合结构化事件日志 / 思考反馈载体
├─ interfaces/                    # 展示/接入层（可整体替换）
│   ├─ __init__.py
│   ├─ cli.py                     # Phase1 纯控制台（agent 输入输出）
│   ├─ agent_bridge.py            # Phase2 用户干预/引导接口
│   └─ gui.py                     # Phase3 贴图图形界面（占位）
├─ cli.py                         # 入口：python cli.py --seed <n>
├─ save-schema.md                 # 存档字段说明
└─ tests/                         # 确定性 & 协议单元测试
```

---

## 3. AI 协议设计（Phase 1 灵魂，先做对这个）

Agent 通过 CLI 每回合读写一次进程。交互模型：

```
[系统→Agent]  回合5 观测(JSON) + 状态快照
[Agent→系统]  决策帧(intent + plan + action + args)
[系统→Agent]  执行结果(事件日志 + 结构化错误或成功)
```

### 3.0 总原则：LLM 是"有界的外设"，不是"有记忆的大脑"

- 交互切成**单回合决策帧**，杜绝"一次吐一大坨长总结"。
- 游戏状态**完全独立于 LLM 对话上下文**，唯一真源是引擎 + 存档。
- 任何输入都经**双层护栏**，收敛为受控响应，进程绝不崩溃。

### 3.0.1 游玩方式铁律（Agent 守则，务必传达给扮演玩家的 agent）

> 详见独立文档 `AGENT_PLAY_GUIDE.md`。要点：
> 1. **不要在后台写脚本批量通关**——那会让玩家几十回合的决策被压成一个 summary，用户什么都看不到，背离"AI 思路展示"的核心目标。
> 2. **在对话内逐决策帧游玩**：每回合读观察快照 → 用自然语言把 `intent / rationale / plan/step` 讲给用户听 → 逐动作调用引擎 → `end_turn`。让用户像看直播一样跟随你的思考。
> 3. 脚本批量运行仅限**验收 / 回归 / 压力测试**等工程师视角场景，不属于玩家游玩方式。

### 3.0.2 观察快照已暴露"知情决策"所需信息

体验问题修复后，观察快照包含：
- `merchants`：在场商人**报价明细**（`buys`/`sells` 价格表），agent 可知情交易，不必瞎猜。
- `crops`：作物参考价（`grows_turns/seed_buy/sell`），agent 可理性选种。
- `action_points_left`：本次执行后剩余行动点，避免超限。
- `story_hints`：渐进式目标引导（攒钱→买开图道具→解锁新象限）。

详见 `protocol/state.py`。

### 3.0.3 已确认的体验问题清单与修复状态（来源：真实 playtest）

| 问题 | 修复状态 |
|---|---|
| 商人报价不可见，agent 无法知情交易 | ✅ `merchants` 明细已入快照 |
| 缺目标引导，`story_hints` 为空 | ✅ 已填充（攒钱→开图→解锁） |
| 动作响应不含剩余 AP，易超限 | ✅ `action_points_left` 已入响应 |
| 物价隐藏，无法理性选种 | ✅ `crops` 参考价已入快照 |
| 事件仅类型名、无语义摘要 | ⏳ 归入 Phase2 CUI「思维卡」渲染（不破坏 MVP core） |

详见独立的 `protocol/_design.md`（decision-frame / state-isolation / guardrails 三章）。

### 3.1 决策帧（decision frame）——观察→思考→决策的单回合单元

Agent 每回合必须按**一步一帧**提交。它把「为什么做、计划几步、当前第几步、依据哪些观察」等思维链信息**结构化暴露给用户界面**，逐帧实时渲染，避免一次性甩出长总结。

```json
{ "schema_v": 1,
  "action": "plant",
  "args": {"x": 3, "y": 4, "crop_kind": "wheat"},
  "intent": "侦查发现(3,4)是成熟耕地且背包有3麦种",
  "plan":   ["本回合播种2格", "与铁匠交易卖麦", "end_turn"],
  "step":   1,
  "rationale": "作物4回合成熟，现在种第1格，4回合后恰逢铁匠刷新可高价出货",
  "cost": {"tokens": 324, "usd": 0.0021}
}
```

| 字段 | 含义 | 用户界面呈现 |
|---|---|---|
| `action`/`args` | 本步动作与参数 | 动作节点卡片 |
| `intent` | 这一步要做什么、为什么 | 折叠卡的首行标题 |
| `plan` / `step` | 整回合的分步计划 / 当前进度 | 步骤树(进度 x/y) |
| `rationale` | 依据哪些观察做此决策 | 可点开看引用 |
| `cost` | 本帧 token / 成本估算 | 边栏成本统计 |

> 前端把每个决策帧渲染成「思维卡」节点，构成 agent 的增量轨迹。用户逐节点查看：意图→动作→执行结果→当时的 money/库存变化。这就是 Codex / Claude Code 类产品的"步骤树"体验。

### 3.2 观察 schema（版本化，前端不向后兼容时 bump `schema_v`）

```json
{
  "schema_v": 1,
  "turn": 5,
  "money": 320,
  "action_points_used": 2,
  "action_points_total": 4,
  "inventory": {"wheat_seed": 3, "wheat": 8, "fish": 3},
  "map": {
    "size": 10,
    "size_x": 10,
    "revealed": [[0,0],[0,1]],
    "tiles": [
      {"x": 0, "y": 0, "terrain": "farm", "revealed": true,
       "crop": {"kind": "wheat", "grown_at": 5, "matures_at": 9}}
    ]
  },
  "events": [
    {"t": 1, "type": "harvest", "tile": {"x":0,"y":0}, "gain": {"wheat": 3}},
    {"t": 2, "type": "trade", "merchant": "blacksmith", "delta": 120}
  ],
  "story_hints": ["铁匠低声提起一件失传的珍品，或许他还收购大量矿石……"],
  "legal_actions": ["plant", "harvest", "mine", "fish", "trade", "reveal", "end_turn"]
}
```

### 3.3 动作接口（统一签名，GUI 与 AI 复用同一套）

| 动作 | 参数 | 说明 |
|---|---|---|
| `plant` | `{x,y,crop_kind}` | 在耕地播种，占用行动点 |
| `harvest` | `{x,y}` | 收获成熟作物 |
| `mine` | `{x,y}` | 手动挖矿 / 或铺设矿机（后置） |
| `fish` | `{x,y}` | 垂钓 |
| `trade` | `{merchant_id, direction, item, qty}` | 与商人交易 |
| `reveal` | `{quadrant}` | 使用开图道具解锁象限迷雾 |
| `end_turn` | `{}` | 结束本回合，触发全境结算 |

**状态剥离**：动作只改引擎 `GameState` + 写盘，**不回写任何 LLM 对话上下文**；LLM 不记忆游戏历史，每回合从当回合快照重建认知。

**非法动作返回示例（结构化错误 + 近似提示，值得做成 teacher 模式）：**

```json
{
  "ok": false,
  "error": {
    "code": "INVALID_TARGET",
    "message": "该地格不是耕地，无法播种 (terrain=farm_required, got=mine)",
    "hint": ["可尝试 mine 于 (3,4)", "或 plant 于最近耕地 (1,2)"]
  }
}
```

### 3.4 回合结算（end_turn 时统一执行）

1. 所有耕地上的作物 `grown_at + 1`；到 `matures_at` 进入成熟态。
2. 已铺设的矿物设施产量 +1（如已实现）。
3. 商人本轮刷新：按 `content/merchants.json` 抽样（走 seeded RNG）。
4. 持久化存档（含 RNG 状态）。

### 3.5 双层护栏——任何指令都友好返回、绝不抛异常

**第一层：协议校验器（`protocol/actions.py`）**，一切解析与合法性检查，非法即返回结构化错误 JSON：

```json
{ "ok": false,
  "error": { "code": "INVALID_TARGET",
             "message": "该地格不是耕地，无法播种 (terrain=farm_required, got=mine)",
             "hint": ["可尝试 mine 于 (3,4)", "或 plant 于最近耕地 (1,2)"] } }
```

需覆盖的输入噪音：JSON 畸形、字段缺失、坐标越界、引用不存在的 crop/item/merchant、负数数量、动作名拼错……全部归入受控错误码。

**第二层：引擎兜底（`core/game.py` 唯一入口）**——回合级原子性：

```python
def execute(raw_instruction) -> dict:
    try:
        # 解析 + 校验 -> 若失败 return error_json
        # 执行 -> 更新 GameState
    except Exception as e:
        rollback_to_last_saved()          # 回合原子回滚，绝不坏档
        return {"ok": False, "error": {"code": "INTERNAL_ERROR",
                "message": str(e), "hint": ["已安全回滚"]}}
```

铁律：任何异常在最外层 `try/except` 接住，转为错误响应并回滚，**游戏进程永不崩溃、存档永不损坏**。

**验证手段**：配套**模糊测试(fuzz)**——随机注入畸形/恶意/边界指令，断言「永不抛异常、始终返回 ok 或结构化 error 且状态一致」，列为 Phase 1 验收项。

---

## 4. 数据驱动配置示例

### 4.1 `content/crops.json`（MVP 拍数先行）

```json
{
  "wheat": {
    "display": "小麦",
    "grows_turns": 4,
    "sell": 15,
    "seed_buy": 5,
    "retain_turns": 3,
    "season": "any"
  },
  "carrot": {
    "display": "胡萝卜",
    "grows_turns": 6,
    "sell": 30,
    "seed_buy": 12,
    "retain_turns": 4,
    "season": "spring"
  }
}
```

### 4.2 `content/terrain.json`

```json
{
  "farm":   {"actions": ["plant", "harvest"], "tile_icon": "田"},
  "mine":   {"actions": ["mine"],            "tile_icon": "矿"},
  "water":  {"actions": ["fish"],            "tile_icon": "水"},
  "foundation": {"actions": ["build"],       "tile_icon": "基", "build_unlocked": false},
  "void":   {"actions": [],                  "tile_icon": "?"}
}
```

### 4.3 `content/items.json`（含开图道具）

```json
{
  "reveal_quadrant": {
    "display": "象限开图道具",
    "effect": "reveal_quadrant",
    "visibility": 1,
    "price": 120,
    "unlock_gate": 0
  },
  "reveal_quadrant_plus": {
    "display": "高级开图道具",
    "effect": "reveal_quadrant_plus",
    "visibility": 4,
    "price": 400,
    "unlock_gate": 20,
    "note": "后置实现"
  }
}
```

### 4.4 `content/merchants.json`（最小示例）

```json
{
  "farmer_vesh": {
    "display": "农夫薇希",
    "buys":  {"wheat": 15, "carrot": 30},
    "sells": {"wheat_seed": 5, "carrot_seed": 12, "reveal_quadrant": 120},
    "rarity": "common",
    "story_id": null
  },
  "blacksmith": {
    "display": "老铁匠",
    "buys":  {"ore": 25},
    "sells": {"mining_pick": 60},
    "rarity": "rare",
    "story_id": "ore_tale_01"
  }
}
```

---

## 5. 存档格式（单 JSON，含可复现随机）

```json
{
  "version": 1,
  "seed": 20260818,
  "rng": {"algo": "mulberry32", "state": 123456789},
  "turn": 5,
  "money": 320,
  "inventory": {},
  "revealed_quadrants": ["top_left"],
  "tiles": [],            // 每个地格当前状态（作物/矿物进度等）
  "merchants_today": ["farmer_vesh"],
  "purchased_reveals": 0
}
```

`core/rng.py` 需保证：**同 `seed` + 同操作序列 → 完全一致的世界**（供测试与复现）。

### 5.1 状态剥离 / 上下文独立

状态如文档末尾所定义，**完全独立于 LLM 对话上下文**：

| 层次 | 载体 | 作用 |
|---|---|---|
| 持久状态 | `save.json`（含 mulberry32 `{seed,state}`） | 唯一真源，跨会话复原 |
| 观察快照 | 每回合 `protocol/state.py` 生成紧凑 JSON | 只给 LLM 看**当回合**状态，恒定大小 |
| AI 便签 | `agent-notes.json`（可选） | 允许 LLM **自写短期笔记**跨回合参考，不污染真源 |

关键接口：`reload_state(save)` → 吐当回合快照 → 收决策帧 → 执行 → 存盘 → 吐下一回合快照。**LLM 在任意会话中途接入，只要有存档即可无缝接续，与对话上下文无关。** 这样 token 窗口恒定、可断点续玩、可多 agent 并行试跑同一存档。

---

## 5A. 经济系统数值与运营设计（农业 MVP 先行）

> 农业闭环 = `播种 → 资金占用 → 生长(等待) → 收获 → 变现 → 再购种子`，本质是现金流循环。
> 核心抓手：(1) 价值跃迁（种子→成品的翻倍率）；(2) 资金占用的决策张力。
> 全部数值走 `content/*.json` 数据驱动，调数不动代码。

### 5A.1 初始作物数值（成本回收比 ~2.25~3x 为甜蜜点）

| 作物 | 生长回合 | 种子价 | 售价 | 每格净收益 | 回收比 | 定位 |
|---|---|---|---|---|---|---|
| 小麦 wheat | 3 | 5 | 15 | +10 | 3.0x | 新手周转款，快但单位收益低 |
| 胡萝卜 carrot | 5 | 12 | 30 | +18 | 2.5x | 中期款，单位收益更高 |
| 番茄 tomato | 7 | 20 | 55 | +35 | 2.75x | 后期款，高投入高回报 |
| 蓝莓 blueberry | 10 | 40 | 90 | +50 | 2.25x | 囤积爆款，长周期 |

数值设计守则：
1. **行动点 4~5 / 回合**：播种/收获/开图/交易都吃行动点。4 点 + 4~5 块初始耕地 → 玩家在"多种/多收/多交易"间取舍，产生张力。
2. **生长回合放"空转等待"**：种完一轮需等数回合，要靠混合周期作物或其他行为(开图/交易)填补。
3. **回收比 2.5~3x 为甜蜜点**：<2x 玩家无感，>3.5x 经济崩坏失去追求。
4. **小麦 3 回合 = 新手第一课**：让 agent 快速理解完整循环，不因首笔久等劝退。

### 5A.2 仓库系统取舍（核心结论：MVP 不做独立仓库，用一级背包）

**MVP 阶段引入独立仓库 = 成本 > 收益，明确不做：**
- MVP 目标是跑通"循环"而非"仓储管理"；加入仓库会引入"仓库位/满载处理"整套分支，把 agent 注意力从经济决策拖到杂务。
- 当前物品种类少，不会溢出，库存管理价值为 0，纯增开发成本与认知负担。
- 架构上 `inventory` 本就是 `{item→count}` 表，后置下沉零成本。

**落地**：`inventory` 单字典、无库存上限（或宽松大上限如 999），不引仓库位概念。
**后置触发**：当 `content/items.json` 品种 >20 时，再引入仓库容量/分类。改动集中、不伤筋动骨。

### 5A.3 经济平衡 4 大杠杆（全部数据驱动）

| 杠杆 | 载体 | 运营作用 |
|---|---|---|
| 成本回收比 | `crops.json` | 决定复投爽感与破产风险，2.25~3x 最优 |
| 行动点预算 | `turn.py`(常量) | 比金钱更稀缺；是比调价更灵敏的闸门，慎调 |
| 商人价差/存在时长 | `merchants.json` | 不同商人给不同价 + 每日换人 → "何时卖"成为决策 |
| 商人折扣收购 | `merchants.json` | 固定收购价 = 基础折扣 70~80%，攒到高价回合再出货，形成节奏 |

**防恶性循环护栏：**
- 种子买入价恒定，售价有波动，杜绝"低价买+高价卖同一种"无限套利。
- 高价作物收益高但贵 + 周期长，引导把利润投入"生产资料"(好种子/开图道具)而非囤积，形成向上螺旋。

### 5A.4 Agent 可玩性：让策略可被辨析

- **风险梯度分明**：T+3 小麦=稳健流，T+7 番茄=激进流，agent 能感知并尝试两条路线。
- **长期 vs 短期**：种作物牺牲当期现金流换 N 回合后收益，行动点长期化决策有空间。
- **反馈信号**：每回合结算明确告诉 agent 赚/亏多少、较上回合如何，让策略演进有信号而非随机。

---

## 6. 开发阶段路线

### Phase 1 — MVP（无 GUI，纯 CLI，供 agent 测试）
- [ ] `core/rng.py` mulberry32 + 序列化
- [ ] `core/terrain.py` 种子化生成 10×10
- [ ] `core/map_.py` 迷雾图层 + 象限解锁
- [ ] `core/farm.py` 农业闭环：播种→生长→成熟→收获
- [ ] `core/turn.py` 动作分发 + `end_turn` 结算
- [ ] `core/economy.py` 最小商人 + 价差交易
- [ ] `protocol/` 观察 schema + 决策帧 schema + 动作校验 + 结构化错误
- [ ] `protocol/_design.md` 协议设计文档落成
- [ ] `interfaces/cli.py` 最小 CLI 交互（含决策帧 CUI 渲染占位）
- [ ] `tests/` 确定性测试（同 seed 同输出）+ 护栏模糊测试(fuzz)
- **验收**：agent 能玩通「种→收→卖→买种子→开图」正向循环，非法/恶意/畸形指令永不抛异常、永远返回 ok 或结构化 error 且状态一致

### Phase 2 — 用户干预/引导接口
- [ ] `agent_bridge.py`：用户在回合间可注入指令/暗示
- [ ] 剧情文本挂接 `collectibles`（藏品图鉴提示）
- [ ] 决策帧「思维卡」逐步渲染：意图→动作→结果增量轨迹，用户逐节点查看
- [ ] 更丰富的决策反馈展示（agent 思考走向可视化文本）

### Phase 3 — 基础贴图 + 图形界面
- [ ] `interfaces/gui.py`（如 pygame/tkinter）复用同一 `core/` 引擎
- [ ] 地格贴图、作物生长动画、商人头像
- [ ] 开图道具升级线（`reveal_quadrant_plus` 等）

---

## 7. 扩展性预留

- **新地格/新作物/新物品/新商人 = 只加 JSON，不改代码**。
- 动作集以枚举+校验器为中心，新增动作只需加一个 `core` 模块 + 注册到 `actions.py`。
- 界面层完全隔离，引擎到各阶段零重写。
- 剧情/藏品通过 `story_id` 与物品、商人松散关联。

---

## 8. 未决待办（可后续 grill，不影响 MVP 启动）

1. 空地转回合是否要消耗行动点/或有无"跳过等待加速"机制。
2. 作物成熟后留存 N 回合到期后的处理（腐烂掉？减价？）。
3. 商人单向"低价买/高价卖"之外的深度（加工升级环节）。
4. 终局目标是集合藏品还是声望/等级，Phase2 再定。
5. `interfaces/gui.py` 最终选型（pygame 优先，备 tkinter）。