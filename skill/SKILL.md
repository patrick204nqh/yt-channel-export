---
name: yt-channel-export
description: Export any YouTube channel's playlists and videos into a formatted .xlsx spreadsheet using yt-dlp. Triggers when the user asks to export a YouTube channel, fetch channel metadata, or build a spreadsheet from a channel URL.
triggers:
  - export youtube channel
  - channel export
  - fetch channel videos
  - download channel metadata
  - build channel spreadsheet
---

# yt-channel-export skill

Export a YouTube channel's playlists and videos to a formatted `.xlsx` spreadsheet.

## Prerequisites

```bash
pip install -r requirements.txt
```

## Usage

```bash
python3 export.py <channel_url> [--output-dir <dir>] [--channel-name <name>] [--dry-run]
```

## What it produces

A `channel_export.xlsx` file with three sheets:

| Sheet | Contents |
|---|---|
| Overview | Channel name, URL, export date, total playlists/videos/duration |
| Videos | All videos with playlist, title, duration, upload date, URL |
| Playlists | All playlists with title, video count, URL |

## Scripts (composable)

```bash
# Step 1 — collect metadata into TSV files
python3 scripts/collect.py <channel_url> channel_meta.tsv playlists.tsv videos.tsv

# Step 2 — build the spreadsheet from TSV files
python3 scripts/build_xlsx.py channel_meta.tsv playlists.tsv videos.tsv channel_export.xlsx
```

## Flags

| Flag | Effect |
|---|---|
| `--output-dir <dir>` | Save output to a specific directory (default: `./<channel_id>_export/`) |
| `--channel-name <name>` | Override channel name when yt-dlp cannot resolve it |
| `--dry-run` | Collect metadata only, print counts, skip xlsx write |
| `--version` | Print version and exit |

## Troubleshooting

**SSL certificate errors**
Already handled — `--no-check-certificates` is on by default.

**No Playlists sheet populated**
Some channels don't have a `/playlists` tab. The script falls back to `/videos` automatically and creates a synthetic "All Videos" playlist.

**yt-dlp not found**
The script uses `python3 -m yt_dlp` so the binary doesn't need to be on PATH. Make sure `pip install yt-dlp` has been run.

**403 / Private video**
yt-dlp will skip private videos and continue. They appear as missing entries.

**`upload_date` or `uploader` shows NA**
Some channels don't expose this metadata in flat-playlist mode. Stored as-is.
