"""python -m scout score --input deals.json --config config.yaml --out results/"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from . import digest
from .schema import load_deals
from .scoring import score_deal


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="scout")
    commands = parser.add_subparsers(dest="command", required=True)
    score = commands.add_parser("score", help="score deals and write a digest")
    score.add_argument("--input", required=True)
    score.add_argument("--config", default="config.yaml")
    score.add_argument("--out", default="results/")
    args = parser.parse_args(argv)

    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    results = [score_deal(d, config) for d in load_deals(args.input)]

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    (out / "digest.md").write_text(digest.render(results), encoding="utf-8")
    print(f"Scored {len(results)} deals into {out}")
    return 0
