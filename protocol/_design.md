# protocol/_design.md — AI 原生回合制协议的体验与护栏设计

> 本文档回答三个架构级问题：
> 1. 如何让 AI 的逐回合思考在思维链与用户界面上**逐步呈现**（而非一坨长总结）。
> 2. 如何让游戏状态**完全独立于 LLM 对话上下文**。
> 3. 如何保证任何输入都**友好返回、绝不抛异常**卡死游戏。
>
> 一句话总纲：**LLM 是"有界的外设"，不是"有记忆的大脑"；交互切成单回合决策帧，错误全部收敛成受控响应。**

---

## 第 1 章 决策帧（decision frame）——逐回合思考的可观测化

### 1.1 问题

如果让 LLM 一口气玩几十个回合再总结，用户只看到抽象的总览，完全失去"看着它一步步决策"的参与感。Codex / Claude Code / Trae 等 agent 产品之所以带来参与感，靠的是**逐 token streaming + 每步 tool_call 的实时卡片**，而非结尾总结。

### 1.2 方案：把「意图/理由」变成协议一等字段

将"观察→思考→决策"切成**单回合 · 单步的决策帧**，强制 LLM 每做一个动作都附上结构化思维链。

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

### 1.3 前端渲染：增量轨迹

每个决策帧渲染为一个「思维卡」节点，构成 agent 的步骤树：

```
回合5
├─ [step1/3] 🌱 plant(3,4) wheat
│    intent: 侦查发现成熟耕地且有3麦种
│    rationale: 4回合成熟，恰逢铁匠刷新可高价出货
│    结果: +AP已用, 库存变化
├─ [step2/3] 💰 trade blacksmith 卖小麦 x8 → +120
└─ [step3/3] ⏳ end_turn  → 回合末结算: 作物生长+1
```

| 字段 | 用户界面呈现 |
|---|---|
| `action`/`args` | 动作节点图标 + 参数 |
| `intent` | 折叠卡首行标题 |
| `plan` / `step` | 步骤树进度「第 x / 共 y 步」 |
| `rationale` | 可点开查看引用的观察 |
| `cost` | 边栏 token / 成本统计，控制预算焦虑 |

### 1.4 配套约定

- **强制单回合粒度**：LLM 一次只处理一个回合；回合被 `end_turn` 切段。对话因此天然是短的、回合制的，从机制上杜绝"一次吐完长总结"。
- **动作即节点**：协议收到决策帧即视为一个可观测单位，无论通过 CLI 的 JSON 行、还是后续 CUI 的流式渲染。

---

## 第 2 章 状态剥离（state isolation）——上下文独立

### 2.1 问题

若把全量游戏状态塞进 LLM 上下文，画面越玩越大，几十回合必然爆 token 窗口或降智。

### 2.2 方案：单回合快照 + 外部真源

| 层次 | 载体 | 作用 |
|---|---|---|
| 持久状态 | `save.json`（含 mulberry32 `{seed,state}`） | **唯一真源**，跨会话复原 |
| 观察快照 | 每回合 `protocol/state.py` 生成紧凑 JSON | 只给 LLM 看**当回合**状态，恒定大小 |
| AI 便签 | `agent-notes.json`（可选） | LLM **自写短期笔记**跨回合参考，不污染真源 |

### 2.3 关键接口

```
reload_state(save)  → 构造 GameState
        └─→ 吐当回合观察快照(JSON)
收决策帧(JSON)        → 解析 + 校验 + 执行
        └─→ 更新 GameState → 写盘 save.json + agent-notes.json
        └─→ 吐下一回合观察快照
```

### 2.4 收益

- **token 窗口恒定**：上下文只装一个回合的紧凑快照，长度不随游玩时长增长。
- **断点续玩**：任何会话中途接入，只要有存档即可无缝接续，与对话历史无关。
- **防幻觉覆盖**：LLM 不把"我记得的旧状态"当内存，每次从快照重建认知，幻想动作无从产生。
- **可并行**：多 agent 可各自 fork 同一存档试跑不同策略。
- **AI 便签**：当回合太长（如玉米 12 回合成熟）记不住时，允许 LLM 写短期笔记，解决「回合制记忆有限」问题，又不污染唯一真源。

---

## 第 3 章 双层护栏（guardrails）——永不抛异常

### 3.1 原则

靠 LLM "别乱发指令"无效，必须在引擎里把输入风险打死。核心是「**双层护栏 + 回合级原子性**」。

### 3.2 第一层：协议校验器（`protocol/actions.py`）

一切解析与合法性检查，非法即返回结构化错误 JSON，进程不因此抛异常。

```json
{ "ok": false,
  "error": { "code": "INVALID_TARGET",
             "message": "该地格不是耕地，无法播种 (terrain=farm_required, got=mine)",
             "hint": ["可尝试 mine 于 (3,4)", "或 plant 于最近耕地 (1,2)"] } }
```

需覆盖的输入噪音（全部归入受控错误码）：

- JSON 畸形 / 非 JSON 文本
- 字段缺失 / 类型错误
- 坐标越界、非法象限
- 引用不存在的 crop / item / merchant
- 负数或极端数量
- 动作名拼错
- 对未解锁迷雾区域发动作
- 行动点不足

结构化错误字段契约：`ok` + `error.code` + `error.message` + `error.hint`（近似合法动作提示，teacher 友好）。

### 3.3 第二层：引擎兜底（`core/game.py` 唯一入口）

任何校验器遗漏的内部异常，都由唯一执行入口接住：

```python
def execute(raw_instruction) -> dict:
    try:
        parsed = parse(raw_instruction)            # 失败 → return error_json
        validated = validate(parsed)               # 失败 → return error_json
        result = apply(validated, GameState)       # 执行
        persist(GameState)                          # 写盘
        return result
    except Exception as e:
        rollback_to_last_saved()                    # 回合原子回滚
        return {"ok": False,
                "error": {"code": "INTERNAL_ERROR",
                          "message": str(e),
                          "hint": ["已安全回滚到上一回合存档"]}}
```

- **回合级原子性**：整回合可原子提交；任一步失败整体回滚到上一回合存档，世界状态永远一致、存档永不损坏。
- **进程永不崩溃**：最外层 try/except 保证一切异常都转成受控响应。

### 3.4 验证手段（Phase 1 验收项之一）

配套**模糊测试(fuzz)**：随机/变异注入畸形、恶意、边界指令（乱码、空串、极长、错误类型、递归嵌套 JSON……），断言：

- 永不抛异常（进程不崩）
- 永远返回 `ok:true` 或结构化 `error`
- 状态在错误后保持一致（校验失败不产生副作用）

---

## 附：与用户产品体验的映射

| agent 产品能力 | 本项目对应 |
|---|---|
| 每步 tool_call 实时卡片 | 每回合决策帧 = 思维卡节点 |
| 步骤树 / 折叠日志 | 决策帧的 `plan/step/rationale` 渲染 |
| 状态留存在工作区而非上下文 | 状态剥离：`save.json` + 快照 |
| 失败不崩、可回滚 | 双层护栏 + 回合原子回滚 |
| token / 花费透明 | 决策帧 `cost` 字段 + 边栏统计 |