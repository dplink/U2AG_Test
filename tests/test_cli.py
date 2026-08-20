import io
import json
import os
import tempfile

from interfaces.cli import run_cli
from core.game import Game


def test_run_cli_e2e(seed):
    inp = io.StringIO(json.dumps({"schema_v": 1, "action": "end_turn", "args": {}}) + "\n")
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as d:
        g = Game.new(seed, save_path=os.path.join(d, "s.json"))
        run_cli(g, inp, out)
        lines = [json.loads(l) for l in out.getvalue().splitlines() if l.strip()]
        assert lines[0]["schema_v"] == 1
        result = next(l for l in lines[1:] if "ok" in l)
        assert result["ok"] is True and result["action"] == "end_turn"
        # 最后一行是新观察快照
        assert lines[-1]["schema_v"] == 1 and lines[-1]["turn"] == 2


def test_run_cli_bad_input_reports_error(seed):
    inp = io.StringIO("not json at all\n")
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as d:
        g = Game.new(seed, save_path=os.path.join(d, "s.json"))
        run_cli(g, inp, out)
        lines = [json.loads(l) for l in out.getvalue().splitlines() if l.strip()]
        assert lines[0]["schema_v"] == 1  # 初始观察
        assert lines[1]["ok"] is False
        assert lines[1]["error"]["code"] == "PARSE_ERROR"