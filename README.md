# yt-channel-export

Export any YouTube channel's playlists and videos into a formatted `.xlsx` spreadsheet.
Works in your terminal, a GitHub Codespace, or any Python 3 environment. No YouTube API key needed.

---

## What it does

Runs `yt-dlp` against a channel URL, collects all playlists and videos, and writes a
`channel_export.xlsx` file with three sheets:

| Sheet | Contents |
|---|---|
| **Overview** | Channel name, URL, export date, total playlists / videos / duration |
| **Videos** | Every video — playlist, title, duration, upload date, uploader, URL |
| **Playlists** | Every playlist — title, video count, URL |

Formatting: Arial 10pt, blue headers, frozen header row, auto column widths.

---

## Quick start (terminal)

```bash
git clone https://github.com/your-username/yt-channel-export.git
cd yt-channel-export
pip install -r requirements.txt
python3 export.py https://www.youtube.com/@ChannelName
```

The spreadsheet is saved to `./<channel_id>_export/channel_export.xlsx`.

---

## Quick start (GitHub Codespace)

1. Click **Code → Codespaces → Create codespace on main**
2. Wait ~30 seconds for the environment to set up
3. In the terminal that opens:

```bash
python3 export.py https://www.youtube.com/@ChannelName
```

---

## Options

```
python3 export.py <channel_url> [options]

Options:
  --output-dir <dir>      Save to a specific directory (default: ./<channel_id>_export/)
  --channel-name <name>   Override channel name when yt-dlp can't resolve it
  --dry-run               Collect metadata only, print counts, skip xlsx write
  --version               Print version and exit
```

---

## Output format

### Overview sheet

| Field | Example |
|---|---|
| Channel Name | Fireship |
| Channel URL | https://www.youtube.com/@Fireship |
| Export Date | 2026-04-29 |
| Total Playlists | 12 |
| Total Videos | 847 |
| Total Duration | 141:22:09 |

### Videos sheet

| Column | Notes |
|---|---|
| playlist_title | Dropdown — filterable |
| playlist_id | YouTube playlist ID |
| video_title | Video title |
| video_id | YouTube video ID |
| duration_hms | H:MM:SS format |
| upload_date | YYYYMMDD or NA |
| uploader | Channel name or NA |
| video_url | Plain-text URL |

### Playlists sheet

| Column | Notes |
|---|---|
| playlist_id | YouTube playlist ID |
| playlist_title | Playlist title |
| video_count | Count at time of export |
| playlist_url | Plain-text URL |

---

## Composable scripts

The two scripts can be used independently:

```bash
# Collect only
python3 scripts/collect.py <channel_url> channel_meta.tsv playlists.tsv videos.tsv

# Build xlsx from existing TSVs
python3 scripts/build_xlsx.py channel_meta.tsv playlists.tsv videos.tsv channel_export.xlsx
```

---

## Claude Code skill

Drop the skill into your Claude Code skills directory to run exports conversationally:

```bash
mkdir -p ~/.claude/skills/yt-channel-export
cp skill/SKILL.md ~/.claude/skills/yt-channel-export/SKILL.md
```

Then ask Claude: *"Export the Fireship YouTube channel"*

---

## Troubleshooting

**SSL certificate errors**
Handled automatically — `--no-check-certificates` is on by default.

**No playlists in the output**
Some channels don't have a public playlists tab. The script falls back to the `/videos`
page automatically and creates a synthetic "All Videos" playlist row.

**yt-dlp binary not found**
The script calls `python3 -m yt_dlp` so yt-dlp doesn't need to be on PATH.
Make sure you ran `pip install -r requirements.txt`.

**403 errors / private videos**
yt-dlp skips private or unavailable videos and continues. They won't appear in the output.

**`upload_date` or `uploader` shows NA**
Some channels don't expose this metadata in flat-playlist mode. Values are stored as-is.

---

## Requirements

- Python 3.8+
- `yt-dlp==2026.3.17`
- `openpyxl==3.1.5`
