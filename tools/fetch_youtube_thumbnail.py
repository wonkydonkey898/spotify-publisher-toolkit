#!/usr/bin/env python3
"""Download the highest available 16:9 YouTube thumbnail for authorized media."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen


VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
QUALITIES = ("maxresdefault", "hq720", "sddefault", "hqdefault", "mqdefault", "default")


def video_id(value: str) -> str:
    value = value.strip()
    if VIDEO_ID.fullmatch(value):
        return value
    parsed = urlparse(value)
    if parsed.netloc in {"youtu.be", "www.youtu.be"}:
        candidate = parsed.path.strip("/").split("/")[0]
    elif parsed.netloc.endswith("youtube.com"):
        candidate = parse_qs(parsed.query).get("v", [""])[0]
    else:
        candidate = ""
    if not VIDEO_ID.fullmatch(candidate):
        raise ValueError("Provide a YouTube watch URL, shortened URL, or 11-character video ID.")
    return candidate


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    if not data.startswith(b"\xff\xd8"):
        raise ValueError("Response is not a JPEG image")
    marker_offset = 2
    while marker_offset + 9 < len(data):
        if data[marker_offset] != 0xFF:
            marker_offset += 1
            continue
        marker = data[marker_offset + 1]
        marker_offset += 2
        if marker in {0xD8, 0xD9, 0xDA}:
            continue
        length = int.from_bytes(data[marker_offset:marker_offset + 2], "big")
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            return (int.from_bytes(data[marker_offset + 5:marker_offset + 7], "big"), int.from_bytes(data[marker_offset + 3:marker_offset + 5], "big"))
        marker_offset += length
    raise ValueError("Could not determine JPEG dimensions")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("youtube_source")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source_id = video_id(args.youtube_source)
    candidates: list[tuple[int, bytes, str, int, int]] = []
    for quality in QUALITIES:
        url = f"https://i.ytimg.com/vi/{source_id}/{quality}.jpg"
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as response:
                data = response.read()
            width, height = jpeg_dimensions(data)
            if height and abs(width / height - 16 / 9) < 0.03:
                candidates.append((width * height, data, url, width, height))
        except Exception:
            continue
    if not candidates:
        raise SystemExit("No usable 16:9 thumbnail was found.")
    _, data, source_url, width, height = max(candidates)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    print(json.dumps({"source_url": source_url, "width": width, "height": height, "sha256": hashlib.sha256(data).hexdigest()}, indent=2))


if __name__ == "__main__":
    main()
