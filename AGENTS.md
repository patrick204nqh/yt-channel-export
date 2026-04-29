# yt-channel-export

Export any YouTube channel's playlists and videos into a formatted `.xlsx` spreadsheet using yt-dlp.

## Project overview

Two composable scripts wired together by a thin orchestrator:

- `scripts/collect.py` — wraps `python3 -m yt_dlp`, probes `/playlists` then falls back to `/videos`, writes three TSV files atomically
- `scripts/build_xlsx.py` — reads TSVs and produces `channel_export.xlsx` (Overview / Videos / Playlists sheets)
- `export.py` — orchestrates collect → build, handles temp file cleanup in `finally`

## Dev environment

```bash
pip install -r requirements.txt   # yt-dlp==2026.3.17, openpyxl==3.1.5
python3 export.py --version        # sanity check
```

No API keys needed. yt-dlp is invoked as `python3 -m yt_dlp` so the binary doesn't need to be on PATH.

## Running an export

```bash
python3 export.py https://www.youtube.com/@ChannelName
python3 export.py https://www.youtube.com/@ChannelName --dry-run   # collect only, no xlsx
python3 export.py https://www.youtube.com/@ChannelName --output-dir ./out
```

Output lands in `./<channel_id>_export/channel_export.xlsx` by default.

## Running scripts independently

```bash
# collect only
python3 scripts/collect.py <channel_url> channel_meta.tsv playlists.tsv videos.tsv

# build xlsx from existing TSVs
python3 scripts/build_xlsx.py channel_meta.tsv playlists.tsv videos.tsv channel_export.xlsx
```

## Testing

No automated test suite yet. Manual verification steps:

1. `python3 export.py --version` — prints `yt-channel-export 0.1.0`
2. `python3 export.py --dry-run <url>` — prints playlist/video counts, no file written
3. `python3 export.py <url>` — produces a valid `.xlsx` with three sheets
4. Interrupt mid-run with ctrl-C — confirm no `.tmp` files left in system temp dir

## Code style

- Standard library only outside `requirements.txt` — no extra deps
- All subprocess failures must print to stderr and `sys.exit(1)` — never silently continue
- TSV writes use `.tmp` → `os.replace()` atomically — never write partial files
- No comments unless the WHY is non-obvious

## Known constraints

- `upload_date` and `uploader` return `NA` for some channels — stored as-is, not an error
- `playlist_count` from yt-dlp is unreliable — totals are derived from TSV line counts instead
- SSL cert errors common in some environments — `--no-check-certificates` is always passed
- Scope: YouTube channels and single playlists; other yt-dlp-supported URLs may work but are untested

## Claude Code skill

The `skill/SKILL.md` file is a drop-in Claude Code skill. Install it globally:

```bash
mkdir -p ~/.claude/skills/yt-channel-export
cp skill/SKILL.md ~/.claude/skills/yt-channel-export/SKILL.md
```
