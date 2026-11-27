"""Console entry points for scheduled and interactive runs."""

import argparse
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path

from trendpost.collectors.run import gather
from trendpost.config import load
from trendpost.package import generate
from trendpost.publishing import publish
from trendpost.ranking.topics import rank


def main() -> None:
    parser = argparse.ArgumentParser(prog="trendpost")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ui")
    run = commands.add_parser("run")
    run.add_argument("--region", choices=["IN", "US", "global"])
    run.add_argument("--niche", action="append")
    run.add_argument("--pick", choices=["auto", "1", "2", "3", "4", "5"], default="auto")
    run.add_argument("--mode", choices=["assisted", "api"])
    args = parser.parse_args()
    if args.command == "ui":
        from streamlit.web import cli

        sys.argv = ["streamlit", "run", str(Path(__file__).parent / "ui" / "app.py")]
        raise SystemExit(cli.main())
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        s = load()
        if args.region:
            s.region = args.region
        if args.niche:
            s.niches = args.niche
        if args.mode:
            s.mode = args.mode
        items, _ = gather(s)
        topics = rank(items, s, datetime.now(UTC))
        for i, t in enumerate(topics, 1):
            print(f"{i}. {t.score:.2f} {t.items[0].title}", file=sys.stderr)
            for entry in t.items:
                print(f"   {entry.source} {entry.url}", file=sys.stderr)
        idx = 0 if args.pick == "auto" else int(args.pick) - 1
        if idx >= len(topics):
            raise ValueError(
                "No eligible trend at the requested rank. Check sources or pick again."
            )
        folder, pkg = generate(topics[idx], s)
        print(pkg.model_dump_json(indent=2))
        print(f"Saved to {folder}", file=sys.stderr)
        if s.mode == "api":
            print("Published " + publish(folder, pkg, pkg.text, pkg.alt_text), file=sys.stderr)
    except (ValueError, OSError, KeyError, IndexError) as exc:
        parser.exit(1, f"TrendPost: {exc}\n")
