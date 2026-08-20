#!/usr/bin/env python3
"""Entry point: python cli.py --seed <n>  (loads save.json if exists)."""
import argparse
import pathlib
import sys

from core.game import Game, load_content


def main(argv=None):
    ap = argparse.ArgumentParser(description="AI-native grid game CLI")
    ap.add_argument("--seed", type=int, default=20260818, help="seed for a NEW game")
    ap.add_argument("--save", default="save.json", help="path to save file")
    ap.add_argument("--force-new", action="store_true", help="start fresh, overwrite save")
    args = ap.parse_args(argv)
    save_path = pathlib.Path(args.save)
    content = load_content()
    if save_path.exists() and not args.force_new:
        game = Game.load(save_path, content=content)
    else:
        game = Game.new(args.seed, save_path=save_path, content=content)
    from interfaces.cli import run_cli
    run_cli(game, sys.stdin, sys.stdout)


if __name__ == "__main__":
    main()