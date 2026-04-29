#!/usr/bin/env python3
"""Collect channel metadata, playlists, and videos from a yt-dlp-supported URL into TSV files."""
import json
import os
import subprocess
import sys


def run_ytdlp(args):
    cmd = [sys.executable, "-m", "yt_dlp"] + args
    return subprocess.run(cmd, capture_output=True, text=True)


def is_playlist_id(id_str):
    """YouTube playlist IDs start with PL, RD, UU, FL, OL, LL, etc. Video IDs are 11 chars."""
    if not id_str:
        return False
    playlist_prefixes = ("PL", "RD", "UU", "FL", "OL", "LL", "WL")
    return any(id_str.startswith(p) for p in playlist_prefixes)


def resolve_channel_meta(channel_url):
    result = run_ytdlp([
        "--flat-playlist", "--no-check-certificates",
        "--playlist-items", "0", "--dump-single-json", channel_url,
    ])
    if result.returncode != 0:
        result = run_ytdlp([
            "--flat-playlist", "--no-check-certificates",
            "--dump-single-json", "--playlist-end", "1", channel_url,
        ])
    if result.returncode != 0:
        print("[collect] ERROR: Could not resolve channel metadata", file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        sys.exit(1)

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        print("[collect] ERROR: Could not parse yt-dlp output as JSON", file=sys.stderr)
        sys.exit(1)

    channel_name = data.get("channel") or data.get("uploader") or data.get("title") or "Unknown"
    channel_id = data.get("channel_id") or data.get("uploader_id") or data.get("id") or "unknown"
    return channel_name, channel_id


def collect_playlists(channel_url):
    """Returns (playlists, direct_videos, channel_id) where direct_videos are video entries, not playlists."""
    playlists_url = channel_url.rstrip("/") + "/playlists"
    result = run_ytdlp([
        "--flat-playlist", "--no-check-certificates",
        "--dump-single-json", playlists_url,
    ])
    if result.returncode != 0:
        return [], [], None

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return [], [], None

    channel_id = data.get("channel_id") or data.get("uploader_id") or data.get("id") or "all_videos"
    entries = data.get("entries", [])
    playlists = []
    direct_videos = []

    for entry in entries:
        if entry is None:
            continue
        entry_id = entry.get("id", "")
        title = entry.get("title", "Untitled")
        ie_key = entry.get("ie_key", "") or ""

        if is_playlist_id(entry_id) or ie_key.lower() in ("youtubeplaylist", "playlist"):
            video_count = entry.get("playlist_count") or entry.get("n_entries") or 0
            playlists.append((entry_id, title, video_count))
        else:
            # Video entry on the playlists tab (single-video "playlists")
            duration = entry.get("duration") or 0
            upload_date = entry.get("upload_date") or "NA"
            uploader = entry.get("uploader") or entry.get("channel") or "NA"
            direct_videos.append(("All Videos", channel_id, title, entry_id, duration, upload_date, uploader))

    return playlists, direct_videos, channel_id


def collect_videos_for_playlist(playlist_id, playlist_title, index, total):
    url = f"https://www.youtube.com/playlist?list={playlist_id}"
    result = run_ytdlp([
        "--flat-playlist", "--no-check-certificates",
        "--dump-single-json", url,
    ])
    if result.returncode != 0:
        print(f"[collect] WARNING: Could not fetch playlist {playlist_id}", file=sys.stderr)
        return []

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return []

    videos = []
    for entry in (data.get("entries", []) or []):
        if entry is None:
            continue
        video_id = entry.get("id", "")
        video_title = entry.get("title", "Untitled")
        duration = entry.get("duration") or 0
        upload_date = entry.get("upload_date") or "NA"
        uploader = entry.get("uploader") or entry.get("channel") or "NA"
        videos.append((playlist_title, playlist_id, video_title, video_id, duration, upload_date, uploader))
    return videos


def collect_all_videos(channel_url):
    for url in [channel_url.rstrip("/") + "/videos", channel_url]:
        result = run_ytdlp([
            "--flat-playlist", "--no-check-certificates",
            "--dump-single-json", url,
        ])
        if result.returncode == 0:
            break
    else:
        print("[collect] WARNING: Could not fetch videos from channel", file=sys.stderr)
        return []

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return []

    playlist_id = data.get("id", "all_videos")
    videos = []
    for entry in (data.get("entries", []) or []):
        if entry is None:
            continue
        video_id = entry.get("id", "")
        video_title = entry.get("title", "Untitled")
        duration = entry.get("duration") or 0
        upload_date = entry.get("upload_date") or "NA"
        uploader = entry.get("uploader") or entry.get("channel") or "NA"
        videos.append(("All Videos", playlist_id, video_title, video_id, duration, upload_date, uploader))
    return videos


def write_tsv(path, rows):
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write("\t".join(str(c) for c in row) + "\n")
    os.replace(tmp_path, path)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("channel_url")
    parser.add_argument("channel_meta_tsv")
    parser.add_argument("playlists_tsv")
    parser.add_argument("videos_tsv")
    parser.add_argument("--channel-name", default=None)
    args = parser.parse_args()

    channel_url = args.channel_url
    meta_tsv = args.channel_meta_tsv
    playlists_tsv = args.playlists_tsv
    videos_tsv = args.videos_tsv

    print("[collect] Resolving channel metadata...", file=sys.stderr)
    channel_name, channel_id = resolve_channel_meta(channel_url)
    if args.channel_name:
        channel_name = args.channel_name
    print(f"[collect] Channel: {channel_name} ({channel_id})", file=sys.stderr)
    write_tsv(meta_tsv, [(channel_name, channel_url, channel_id)])

    print("[collect] Probing playlists...", file=sys.stderr)
    playlists, direct_videos, pl_channel_id = collect_playlists(channel_url)

    if not playlists and not direct_videos:
        # No playlists tab at all — fall back to /videos
        print("[collect] No playlists found — falling back to all videos", file=sys.stderr)
        write_tsv(playlists_tsv, [(channel_id, "All Videos", 0)])
        print("[collect] Fetching all videos...", file=sys.stderr)
        all_videos = collect_all_videos(channel_url)
        write_tsv(videos_tsv, all_videos)
        print(f"[collect] Done: 1 playlist (synthetic), {len(all_videos)} videos", file=sys.stderr)

    elif direct_videos and not playlists:
        # Channel /playlists tab returned videos directly (single-video playlists)
        print(f"[collect] Found {len(direct_videos)} video entries under playlists tab", file=sys.stderr)
        write_tsv(playlists_tsv, [(channel_id, "All Videos", len(direct_videos))])
        write_tsv(videos_tsv, direct_videos)
        print(f"[collect] Done: 1 playlist (synthetic), {len(direct_videos)} videos", file=sys.stderr)

    else:
        # Mix or pure playlists — write playlists, fetch videos per playlist
        all_playlist_rows = list(playlists)
        if direct_videos:
            all_playlist_rows.append((channel_id, "Singles", len(direct_videos)))
        write_tsv(playlists_tsv, all_playlist_rows)

        print(f"[collect] Found {len(playlists)} playlist(s). Fetching videos...", file=sys.stderr)
        all_videos = list(direct_videos)
        for i, (playlist_id, playlist_title, _) in enumerate(playlists, 1):
            print(f"[collect] Fetching playlist {i}/{len(playlists)}: {playlist_title}", file=sys.stderr)
            videos = collect_videos_for_playlist(playlist_id, playlist_title, i, len(playlists))
            all_videos.extend(videos)

        write_tsv(videos_tsv, all_videos)
        print(f"[collect] Done: {len(all_playlist_rows)} playlists, {len(all_videos)} videos", file=sys.stderr)


if __name__ == "__main__":
    main()
