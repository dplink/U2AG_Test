# save.json 存档格式 (version 1)

- `version`: 存档版本（=1）
- `seed` / `rng`: 建局种子与 mulberry32 状态 `{algo, seed, state}`，`state` 是关键，存盘即精确复现
- `turn` / `money` / `inventory` / `purchased_reveals`: 玩家经济与进度
- `action_points_used`: 本回合已用 AP（end_turn 重置为 0，无需持久 total）
- `merchants_today`: 今日在场商人 id 列表
- `map`: `{size, revealed_quadrants, tiles}`；tiles 仅存已揭示格，crop 记 `{kind, planted_turn, grown_at, matures_at}`
- `events`: 有界事件日志（cap 200）

约束：`python cli.py --save <path>` 无缝续跑，存档即唯一真源，与 LLM 上下文无关。