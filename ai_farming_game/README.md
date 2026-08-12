# 🌾 AI Farming Game - 种田养家

> 面向 AI 交互的文字种田游戏引擎。通过种田获取金币，在市场购买家具/摆件，触发各类剧情。

## 特性

- 🎮 **核心循环**：种田 → 赚钱 → 买家具 → 触发剧情
- 🎲 **确定性随机**：Mulberry32 PRNG，相同种子产生完全相同序列
- 📦 **零依赖**：单文件，仅使用 Python 标准库
- 🌏 **中文友好**：支持中文指令别名、无空格参数解析
- 🔗 **指令串联**：分号 `;` 串联多条指令，`stop` 暂停
- 💾 **原子持久化**：JSON 原子写入，永不损坏存档
- 🛡️ **异常安全**：任何输入都返回友好文本

## 快速开始

```python
import ai_farming_game

# 开始新游戏
print(ai_farming_game.new_game("我的农场"))

# 收获
print(ai_farming_game.cmd("收获"))

# 查看商店
print(ai_farming_game.cmd("商店"))

# 购买物品
print(ai_farming_game.cmd("购买 basic_fert"))

# 施肥
print(ai_farming_game.cmd("施肥"))

# 查看状态
print(ai_farming_game.cmd("状态"))
```

## 指令列表

| 指令 | 别名 | 说明 |
|------|------|------|
| `harvest` | 收获、收菜、收割、采集 | 收获田地，每天一次 |
| `fertilize` | 施肥、肥料、上肥 | 使用肥料，下次收获有加成 |
| `shop` | 商店、购物、市场、买东西 | 查看当前时段商店商品 |
| `buy <物品>` | 购买、买 | 购买指定物品 |
| `inventory` | 背包、物品、仓库、我的东西 | 查看背包和家具 |
| `status` | 状态、情况、看看、info、信息 | 查看当前状态 |
| `next` | 继续、下一个、跳过 | 进入下一个时段 |
| `help` | 帮助、说明、怎么玩 | 显示帮助 |
| `stop` | 停止、停、暂停 | 暂停等待用户 |

### 指令串联

```python
# 分号串联多条指令，一次性执行
result = ai_farming_game.cmd("收获; 商店; 购买 basic_fert; 施肥; 状态")
```

### 逐条模式（展示 AI 思考过程）

```python
# 每次调用一条指令，每步单独输出
print(ai_farming_game.cmd("收获"))        # AI 决策：先收获
print(ai_farming_game.cmd("商店"))        # AI 决策：看看商店有啥
print(ai_farming_game.cmd("购买 basic_fert"))  # AI 决策：买个肥料
print(ai_farming_game.cmd("施肥"))        # AI 决策：施肥加buff
```

逐条模式下，用户可以清晰看到 AI 每一步的决策依据和游戏反馈。

## 游戏内容

### 作物

| 作物 | 基础金币 | 波动范围 |
|------|---------|----------|
| 小麦 | 30 | 20 |
| 水稻 | 35 | 15 |
| 蔬菜 | 40 | 25 |
| 水果 | 50 | 30 |

### 肥料

| 肥料 | 价格 | 效果 |
|------|------|------|
| 基础肥料 | 20 金币 | 收获 +50% |
| 高级肥料 | 50 金币 | 收获 +100% |
| 奇迹肥料 | 120 金币 | 收获 +200% |

### 家具（8件，各带独立剧情）

木椅、花瓶、书架、油画、地毯、老钟、镜子、壁炉

每件家具购买后都会触发专属剧情事件，为 AI 提供叙事展开的素材。

## 数据结构

### 状态栏格式

每次 `status` 或 `new_game` 返回的内容以 📊 开头，紧跟 JSON 状态：

```json
{
  "day": 1,
  "period": "morning",
  "gold": 100,
  "fields": 3,
  "harvested": false,
  "fertilized": false,
  "furniture_count": 0
}
```

### 存档结构

游戏自动保存为 JSON 文件，包含完整的游戏状态和 RNG 状态，支持断点续玩。

## 测试

```bash
python3 -m pytest tests/test_ai_farming_game.py -v
```

36 个单元测试覆盖：PRNG、游戏状态、指令解析、核心逻辑、公开接口。

## 扩展指南

所有游戏内容均为数据表，修改或追加条目即可扩展：

- `CROPS` - 新增作物
- `FERTILIZERS` - 新增肥料
- `SHOP_ITEMS` - 调整商店商品
- `FURNITURE` - 新增家具和剧情触发
- `EVENTS` - 新增剧情事件
- `COMMAND_ALIASES` - 新增指令别名

无需修改任何逻辑代码。

## 版本

v0.1.0 - Phase 1 MVP
