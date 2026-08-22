# Spotify Publisher Toolkit

A small, rights-aware Python toolkit for preparing a safe publishing plan for video podcast episodes. It is designed for creators and teams who already have permission to publish their own media and use Spotify for Creators through their own accounts.

It does **not** log in to services, store passwords, copy browser cookies, bypass two-factor authentication, generate plays, or publish automatically. Instead, it builds an auditable plan, detects duplicate sources, records media hashes, and helps a human use the official creator interface correctly.

## What it does

- Validates an episode manifest for the media you are authorized to publish.
- Blocks duplicate source IDs, normalized titles, canonical URLs, and identical media files.
- Produces a reviewable JSON publishing plan.
- Creates a small local registry after a successful human-verified publication.
- Provides a thumbnail utility that selects the highest available 16:9 YouTube thumbnail for a video you are authorized to use.

## What it deliberately does not do

- Upload copyrighted media you do not own or have permission to publish.
- Access, export, or persist passwords, cookies, browser sessions, tokens, or two-factor codes.
- Control advertising, sponsorship, or monetization settings.
- Artificially increase plays, self-stream, purchase traffic, or manipulate listeners.
- Automatically reschedule, unpublish, reupload, or delete episodes.

## Quick start

Create and activate a virtual environment, then install the package in editable mode:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

Copy `examples/episode.example.json` to a private location, replace the placeholders, and run:

```powershell
spotify-publisher-plan check path\to\your-episode.json --registry path\to\private-registry.json
```

If the check is clean, it writes a reviewable plan beside your manifest. After you have published the episode manually in Spotify for Creators and verified the result, record it locally:

```powershell
spotify-publisher-plan record path\to\your-episode.json --registry path\to\private-registry.json --episode-id YOUR_SPOTIFY_EPISODE_ID
```

## Required permissions

Use this tool only when you hold the rights or explicit authorization to publish the source video, thumbnail, title, description, and linked material. Each Spotify account and client should have a separate private configuration and a separate registry where appropriate.

Never commit real show IDs, client names, episode IDs, account records, browser data, downloaded media, or analytics exports to a public repository.

## Manifest format

See [`examples/episode.example.json`](examples/episode.example.json). The public example contains no client, account, or source data.

The media path is checked locally and hashed with SHA-256. The registry remains local by default, so it can prevent accidental re-use without exposing private publishing history.

## Thumbnail helper

`tools/fetch_youtube_thumbnail.py` can download the best available 16:9 thumbnail for an authorized YouTube video:

```powershell
python tools\fetch_youtube_thumbnail.py YOUR_VIDEO_ID --output thumbnails\YOUR_VIDEO_ID-HD.jpg
```

This is a convenience utility, not proof that you have rights to use the image or video.

## Analytics and scheduling

Treat organic plays per day as the primary metric. A healthy review process compares the last seven complete reporting days with the preceding seven days and a 30-day baseline, then considers impressions, conversion, retention, discovery sources, and episode spacing. Avoid reacting to a single low day, and keep a human approval step before any calendar change.

## License

MIT. See [`LICENSE`](LICENSE).
