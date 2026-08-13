"""Tests for AI Farming Game engine."""
import sys
import os
import json
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ai_farming_game import Mulberry32


class TestMulberry32:
    def test_same_seed_same_sequence(self):
        rng1 = Mulberry32(42)
        rng2 = Mulberry32(42)
        seq1 = [rng1.next() for _ in range(10)]
        seq2 = [rng2.next() for _ in range(10)]
        assert seq1 == seq2

    def test_different_seed_different_sequence(self):
        rng1 = Mulberry32(42)
        rng2 = Mulberry32(99)
        seq1 = [rng1.next() for _ in range(5)]
        seq2 = [rng2.next() for _ in range(5)]
        assert seq1 != seq2

    def test_output_range(self):
        rng = Mulberry32(123456789)
        for _ in range(1000):
            val = rng.next()
            assert 0.0 <= val < 1.0

    def test_deterministic_after_state_restore(self):
        rng1 = Mulberry32(42)
        [rng1.next() for _ in range(5)]
        saved_state = rng1.get_state()
        rng2 = Mulberry32(42)
        rng2.set_state(saved_state)
        assert rng1.next() == rng2.next()
        assert rng1.next() == rng2.next()

    def test_get_state_is_int(self):
        rng = Mulberry32(42)
        rng.next()
        assert isinstance(rng.get_state(), int)
        assert 0 <= rng.get_state() <= 0xFFFFFFFF

    def test_int_method(self):
        rng = Mulberry32(42)
        for _ in range(100):
            val = rng.int(10)
            assert isinstance(val, int)
            assert 0 <= val < 10

    def test_choice_method(self):
        rng = Mulberry32(42)
        seq = ["a", "b", "c"]
        for _ in range(50):
            val = rng.choice(seq)
            assert val in seq

    def test_shuffle_method(self):
        rng = Mulberry32(42)
        original = [1, 2, 3, 4, 5]
        shuffled = rng.shuffle(original)
        assert sorted(shuffled) == original
        assert original == [1, 2, 3, 4, 5]


class TestGameState:
    def test_new_game_state_defaults(self):
        from ai_farming_game import new_game_state, seed_to_int
        state = new_game_state(seed_to_int("test"))
        assert state["gold"] == 100
        assert state["fields"] == 3
        assert state["day"] == 1
        assert state["period"] == "morning"
        assert state["harvested_today"] == 0
        assert state["fertilizer_charges"] == 0
        assert isinstance(state["inventory"], dict)
        assert isinstance(state["furniture"], list)
        assert isinstance(state["achievements"], list)
        assert "rng_state" in state

    def test_state_roundtrip_json(self):
        from ai_farming_game import new_game_state, seed_to_int
        state = new_game_state(seed_to_int("test"))
        state["gold"] = 150
        state["day"] = 3
        json_str = json.dumps(state, ensure_ascii=False)
        restored = json.loads(json_str)
        assert restored["gold"] == 150
        assert restored["day"] == 3
        assert restored["rng_state"] == state["rng_state"]

    def test_save_and_load_atomic(self):
        from ai_farming_game import new_game_state, seed_to_int, save_game, load_game
        state = new_game_state(seed_to_int("test"))
        state["gold"] = 200
        tmp_path = tempfile.mktemp(suffix=".json")
        try:
            save_game(state, tmp_path)
            loaded = load_game(tmp_path)
            assert loaded["gold"] == 200
            assert loaded["rng_state"] == state["rng_state"]
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)


class TestCommandParser:
    def test_parse_single_command(self):
        from ai_farming_game import parse_commands
        cmds = parse_commands("harvest")
        assert cmds == ["harvest"]

    def test_parse_semicolon_separated(self):
        from ai_farming_game import parse_commands
        cmds = parse_commands("harvest; fertilize; shop")
        assert cmds == ["harvest", "fertilize", "shop"]

    def test_parse_with_stop(self):
        from ai_farming_game import parse_commands
        cmds = parse_commands("harvest; stop; fertilize")
        assert cmds == ["harvest", "stop"]
        assert "fertilize" not in cmds

    def test_parse_chinese_stop(self):
        from ai_farming_game import parse_commands
        cmds = parse_commands("收获; 停止; 施肥")
        assert cmds == ["harvest", "stop"]

    def test_parse_strip_whitespace(self):
        from ai_farming_game import parse_commands
        cmds = parse_commands("  harvest ;  fertilize  ")
        assert cmds == ["harvest", "fertilize"]

    def test_parse_empty_input(self):
        from ai_farming_game import parse_commands
        assert parse_commands("") == []
        assert parse_commands("   ") == []
        assert parse_commands(";") == []

    def test_parse_alias_normalization(self):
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


class TestGameLogic:
    def test_harvest_gives_gold(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        old_gold = state["gold"]
        rng = Mulberry32(state["rng_state"])
        state, output = run_action(state, "harvest", rng)
        assert state["gold"] > old_gold
        assert state["harvested_today"] == 1
        assert "金币" in output

    def test_harvest_twice_blocked(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        rng = Mulberry32(state["rng_state"])
        state, out1 = run_action(state, "harvest", rng)
        state, out2 = run_action(state, "harvest", rng)
        assert "没有肥料" in out2 or "只能收一次" in out2
        
    def test_harvest_with_fertilizer_charges(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        state["fertilizer_charges"] = 3
        state["current_fert_buff"] = 1.3
        rng = Mulberry32(state["rng_state"])
        state, out1 = run_action(state, "harvest", rng)
        assert state["fertilizer_charges"] == 2
        assert state["harvested_today"] == 1
        state, out2 = run_action(state, "harvest", rng)
        assert state["fertilizer_charges"] == 1
        assert state["harvested_today"] == 2
        state, out3 = run_action(state, "harvest", rng)
        assert state["fertilizer_charges"] == 0
        assert state["harvested_today"] == 3
        state, out4 = run_action(state, "harvest", rng)
        assert "三次" in out4 or "休息" in out4

    def test_fertilize_with_no_fertilizer(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        state["inventory"]["basic_fert"] = 0
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "fertilize", rng)
        assert "没有" in out or "不足" in out

    def test_fertilize_with_fertilizer(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        state["inventory"]["basic_fert"] = 3
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "fertilize", rng)
        assert state["fertilizer_charges"] == 3
        assert state["inventory"]["basic_fert"] == 2
        assert "3 次" in out or "充能" in out

    def test_shop_returns_items(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "shop", rng)
        assert "商品" in out or "shop" in out.lower() or "商店" in out

    def test_buy_without_specifying_item(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "buy", rng)
        assert "什么" in out or "哪个" in out or "请" in out

    def test_buy_item_not_in_shop(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "buy nonexistent_item", rng)
        assert "没有" in out or "不存在" in out or "找不到" in out

    def test_buy_successful(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        state["gold"] = 500
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "buy basic_fert", rng)
        assert state["inventory"]["basic_fert"] >= 1
        assert state["gold"] < 500

    def test_buy_insufficient_gold(self):
        from ai_farming_game import new_game_state, seed_to_int, run_action, Mulberry32
        state = new_game_state(seed_to_int("test"))
        state["gold"] = 10
        state["period"] = "evening"
        rng = Mulberry32(state["rng_state"])
        state, out = run_action(state, "buy painting", rng)
        assert "不足" in out or "不够" in out or "没钱" in out

    def test_next_period_advances_time(self):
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
        assert state["harvested_today"] == 0


class TestPublicInterface:
    """公开接口测试"""

    def test_new_game_returns_status_bar(self):
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)
        result = ai_farming_game.new_game("my_seed")
        assert "📊" in result
        assert "金币" in result
        assert "田地" in result

    def test_new_game_deterministic(self):
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)
        r1 = ai_farming_game.new_game("deterministic_test")
        importlib.reload(ai_farming_game)
        r2 = ai_farming_game.new_game("deterministic_test")
        assert r1 == r2

    def test_cmd_harvest_returns_output(self):
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)
        ai_farming_game.new_game("test")
        result = ai_farming_game.cmd("harvest")
        assert len(result) > 0
        assert "金币" in result or "gold" in result.lower()

    def test_cmd_semicolon_chain(self):
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)
        ai_farming_game.new_game("test")
        result = ai_farming_game.cmd("harvest; status")
        assert "📊" in result
        assert "收获" in result or "harvest" in result.lower()

    def test_cmd_stop_truncates(self):
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)
        ai_farming_game.new_game("test")
        result = ai_farming_game.cmd("harvest; stop; fertilize")
        assert "暂停" in result or "stop" in result.lower()
        assert "已暂停" in result

    def test_cmd_invalid_input_no_exception(self):
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)
        ai_farming_game.new_game("test")
        import pytest
        for bad_input in ["", "   ", ";;;", "!@#$%", "x" * 1000]:
            try:
                result = ai_farming_game.cmd(bad_input)
                assert isinstance(result, str)
            except Exception as e:
                pytest.fail(f"cmd('{bad_input[:50]}') raised {type(e).__name__}: {e}")

    def test_cmd_empty_input_returns_friendly(self):
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)
        ai_farming_game.new_game("test")
        result = ai_farming_game.cmd("")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_no_game_initialized(self):
        import ai_farming_game
        import importlib
        importlib.reload(ai_farming_game)
        # 清理存档
        save_path = ai_farming_game._SAVE_PATH
        if os.path.exists(save_path):
            os.unlink(save_path)
        result = ai_farming_game.cmd("harvest")
        assert "初始化" in result or "开始" in result or "新游戏" in result