# U2AG_Test

User-to-Agent Game Test - 面向 AI 交互的游戏测试项目。

## 项目说明

这是一个面向 AI 交互的文字游戏集合，目前包含「种田养家」AI 迷你游戏。

## 游戏列表

- [ai_farming_game](./ai_farming_game/README.md) - 种田养家：通过种田获取金币，在市场购买家具/摆件，触发各类剧情。

## 设计理念

- **单文件、零依赖**：每个游戏引擎为单个 Python 文件，仅依赖标准库
- **`new_game(seed)` + `cmd(line)` 双接口**：便于 AI 通过函数调用交互
- **确定性 PRNG**：相同种子产生完全相同的游戏序列，便于调试和复现
- **数据驱动**：游戏内容（作物、物品、剧情）与逻辑分离，易于扩展
- **异常安全**：所有输入都返回友好文本，绝不崩溃

## 交互模式

### 批量模式（合着输出）
```python
import ai_farming_game
ai_farming_game.new_game("my_seed")
result = ai_farming_game.cmd("harvest; shop; buy basic_fert")
```

### 逐条模式（每次行动单独反馈，可见AI思考过程）
```python
import ai_farming_game
ai_farming_game.new_game("my_seed")
print(ai_farming_game.cmd("harvest"))   # 每步单独输出
print(ai_farming_game.cmd("shop"))      # 每步单独输出
print(ai_farming_game.cmd("buy basic_fert"))  # 每步单独输出
```

逐条模式更适合展示 AI 的决策过程，让用户看到每一步的思考和反馈。
