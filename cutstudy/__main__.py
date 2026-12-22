"""Batch use. Pass a directory to learn directly without temporary browser copies."""

import argparse
import json
from pathlib import Path

from .media import VIDEOS
from .render import CHOICES, DEFAULT, render
from .style import learn, save_json


def expand(sources):
    result = []
    for source in sources:
        p = Path(source)
        if p.is_dir():
            result.extend(
                sorted(
                    f
                    for f in p.rglob("*")
                    if f.suffix.lower() in VIDEOS and f.is_file()
                )
            )
        elif p.is_file() and p.suffix.lower() in VIDEOS:
            result.append(p)
        else:
            raise ValueError(f"Expected a video or folder at {p}.")
    if not result:
        raise ValueError("No videos found.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    a = cmds.add_parser("learn")
    b = cmds.add_parser("render")
    for cmd in [a, b]:
        cmd.add_argument("profile", type=Path, help="Path to the style JSON")
        cmd.add_argument("inputs", nargs="+", help="Video files or folders")
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--song", type=Path)
    b.add_argument("--srt", type=Path)
    for k, v in DEFAULT.items():
        if isinstance(v, bool):
            b.add_argument("--" + k, default=v, action=argparse.BooleanOptionalAction)
        else:
            b.add_argument("--" + k, type=type(v), default=v, choices=CHOICES.get(k))
    args = parser.parse_args()
    files = expand(args.inputs)
    if args.cmd == "learn":
        if args.profile.exists() or args.profile.suffix.lower() != ".json":
            parser.error("Choose a new profile .json path.")
        p = learn(files, Path(__file__).resolve().parents[1] / "data" / "cache")
        save_json(args.profile, p)
        print(
            f"Learned from {p['sources']} different videos with {p['cuts']} cuts. Saved {args.profile}"
        )
    else:
        style = json.loads(args.profile.read_text(encoding="utf8"))
        opts = {k: getattr(args, k) for k in DEFAULT}
        if args.srt:
            opts["captions"] = "srt"
        result = render(style, files, args.out, opts, args.song, args.srt)
        print(*result["notes"], sep="\n")
        print(f"Saved {args.out}")


if __name__ == "__main__":
    main()
