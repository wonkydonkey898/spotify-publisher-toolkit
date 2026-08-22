"""Command-line interface for planning and recording authorized publications."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .planner import DuplicateError, EpisodeManifest, build_plan, load_registry, record_publication


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare safe, human-reviewed podcast publishing plans.")
    subcommands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "record"):
        command = subcommands.add_parser(name)
        command.add_argument("manifest", type=Path)
        command.add_argument("--registry", type=Path, required=True)
    subcommands.choices["record"].add_argument("--episode-id", required=True)
    args = parser.parse_args()
    manifest = EpisodeManifest.from_json(args.manifest)
    try:
        if args.command == "check":
            plan = build_plan(manifest, load_registry(args.registry))
            output = args.manifest.with_suffix(".plan.json")
            output.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
            print(f"Plan ready for human review: {output}")
        else:
            entry = record_publication(manifest, args.registry, args.episode_id)
            print(json.dumps(entry, indent=2))
    except (ValueError, DuplicateError) as error:
        raise SystemExit(str(error))


if __name__ == "__main__":
    main()
