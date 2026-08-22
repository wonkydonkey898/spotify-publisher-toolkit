from pathlib import Path

import pytest

from spotify_publisher_toolkit.planner import DuplicateError, EpisodeManifest, build_plan, normalize_title


def manifest(tmp_path: Path) -> EpisodeManifest:
    media = tmp_path / "episode.mp4"
    thumbnail = tmp_path / "thumbnail.jpg"
    media.write_bytes(b"authorized test media")
    thumbnail.write_bytes(b"authorized test thumbnail")
    return EpisodeManifest(
        show_alias="Example show",
        episode_title="A Sample Episode!",
        canonical_url="https://www.youtube.com/watch?v=abcDEF12345",
        video_id="abcDEF12345",
        channel="Example creator",
        media_path=media,
        thumbnail_path=thumbnail,
        description="A description.",
        authorization_confirmed=True,
        authorization_note="Rights confirmed.",
    )


def test_normalizes_title() -> None:
    assert normalize_title("A Sample Episode!") == "a sample episode"


def test_builds_clean_plan(tmp_path: Path) -> None:
    plan = build_plan(manifest(tmp_path), [])
    assert plan["checks"]["duplicate_guard"] == "passed"
    assert plan["checks"]["automatic_publish"] == "disabled"


def test_blocks_source_duplicate(tmp_path: Path) -> None:
    item = manifest(tmp_path)
    with pytest.raises(DuplicateError, match="video_id"):
        build_plan(item, [{"show_alias": item.show_alias, "video_id": item.video_id}])
