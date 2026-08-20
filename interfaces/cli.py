"""Minimal agent-facing console shell. Read decision-frame lines, emit JSON lines.
The CUI/GUI layer replaces this file entirely; core/protocol untouched."""
import json


def run_cli(game, in_stream, out_stream):
    def emit(obj):
        out_stream.write(json.dumps(obj, ensure_ascii=False) + "\n")

    emit(game.observe())
    while True:
        line = in_stream.readline()
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        result = game.execute(line)
        emit(result)
        if result.get("ok"):
            emit(game.observe())