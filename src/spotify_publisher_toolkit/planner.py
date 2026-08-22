"""Local validation, duplicate detection, and auditable plan generation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any


class DuplicateError(ValueError):
    """Raised when an approved source already appears in the local registry."""


def normalize_title(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class EpisodeManifest:
    show_alias: str
    episode_title: str
    canonical_url: str
    video_id: str
    channel: str
    media_path: Path
    thumbnail_path: Path
    description: str
    authorization_confirmed: bool
    authorization_note: str

    @classmethod
    def from_json(cls, path: Path) -> "EpisodeManifest":
        raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        source = raw["source"]
        authorization = raw["authorization"]
        return cls(
            show_alias=raw["show_alias"].strip(),
            episode_title=raw["episode_title"].strip(),
            canonical_url=source["canonical_url"].strip(),
            video_id=source["video_id"].strip(),
            channel=source["channel"].strip(),
            media_path=Path(raw["media_path"]),
            thumbnail_path=Path(raw["thumbnail_path"]),
            description=raw["description"].strip(),
            authorization_confirmed=bool(authorization["confirmed"]),
            authorization_note=authorization.get("note", "").strip(),
        )


def load_registry(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def validate(manifest: EpisodeManifest) -> None:
    problems: list[str] = []
    if not manifest.authorization_confirmed:
        problems.append("authorization.confirmed must be true")
    if not manifest.authorization_note:
        problems.append("authorization.note is required")
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", manifest.video_id):
        problems.append("source.video_id must be an 11-character YouTube video ID")
    if manifest.video_id not in manifest.canonical_url:
        problems.append("source.canonical_url must contain source.video_id")
    if not manifest.media_path.is_file():
        problems.append(f"media file not found: {manifest.media_path}")
    if not manifest.thumbnail_path.is_file():
        problems.append(f"thumbnail file not found: {manifest.thumbnail_path}")
    if not manifest.episode_title or not manifest.description:
        problems.append("episode title and description are required")
    if problems:
        raise ValueError("Manifest validation failed:\n- " + "\n- ".join(problems))


def build_plan(manifest: EpisodeManifest, registry: list[dict[str, Any]]) -> dict[str, Any]:
    validate(manifest)
    media_hash = file_sha256(manifest.media_path)
    title = normalize_title(manifest.episode_title)
    matches: list[str] = []
    for entry in registry:
        if entry.get("show_alias") != manifest.show_alias:
            continue
        if entry.get("video_id") == manifest.video_id:
            matches.append("video_id")
        if entry.get("canonical_url") == manifest.canonical_url:
            matches.append("canonical_url")
        if entry.get("normalized_title") == title:
            matches.append("normalized_title")
        if entry.get("media_sha256") == media_hash:
            matches.append("media_sha256")
    if matches:
        raise DuplicateError("Duplicate guard blocked this episode: " + ", ".join(sorted(set(matches))))
    return {
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "ready_for_human_review",
        "show_alias": manifest.show_alias,
        "title": manifest.episode_title,
        "source": {
            "canonical_url": manifest.canonical_url,
            "video_id": manifest.video_id,
            "channel": manifest.channel,
        },
        "media_sha256": media_hash,
        "thumbnail_path": str(manifest.thumbnail_path),
        "checks": {
            "authorization_confirmed": manifest.authorization_confirmed,
            "duplicate_guard": "passed",
            "automatic_upload": "disabled",
            "automatic_publish": "disabled",
        },
    }


def record_publication(manifest: EpisodeManifest, registry_path: Path, episode_id: str) -> dict[str, Any]:
    plan = build_plan(manifest, load_registry(registry_path))
    entry = {
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "show_alias": manifest.show_alias,
        "episode_id": episode_id,
        "video_id": manifest.video_id,
        "canonical_url": manifest.canonical_url,
        "channel": manifest.channel,
        "normalized_title": normalize_title(manifest.episode_title),
        "media_sha256": plan["media_sha256"],
    }
    registry = load_registry(registry_path)
    registry.append(entry)
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    return entry
