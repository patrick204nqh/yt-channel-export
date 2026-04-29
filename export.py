#!/usr/bin/env python3
"""yt-channel-export — export any YouTube channel to a formatted .xlsx spreadsheet."""
import argparse
import os
import subprocess
import sys
import tempfile

VERSION = "0.1.0"


def run(cmd, description):
    result = subprocess.run(cmd, text=True)
    if result.returncode != 0:
        print(f"[export] ERROR: {description} failed (exit {result.returncode})", file=sys.stderr)
        sys.exit(1)


def count_tsv_lines(path):
    try:
        with open(path, encoding="utf-8") as f:
            return sum(1 for line in f if line.strip())
    except FileNotFoundError:
        return 0


def main():
    parser = argparse.ArgumentParser(
        description="Export a YouTube channel's playlists and videos to .xlsx",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("channel_url", nargs="?", help="YouTube channel URL")
    parser.add_argument("--output-dir", default=None, help="Output directory (default: ./<channel_id>_export/)")
    parser.add_argument("--channel-name", default=None, help="Override channel name when yt-dlp cannot resolve it")
    parser.add_argument("--dry-run", action="store_true", help="Collect metadata only, skip xlsx write")
    parser.add_argument("--version", action="store_true", help="Print version and exit")
    args = parser.parse_args()

    if args.version:
        print(f"yt-channel-export {VERSION}")
        sys.exit(0)

    if not args.channel_url:
        parser.print_help()
        sys.exit(1)

    # Validate / normalise URL
    url = args.channel_url
    if not url.startswith("http"):
        if url.startswith("youtube.com") or url.startswith("www.youtube.com"):
            url = "https://" + url
        else:
            print(f"[export] ERROR: Invalid URL '{url}'. Provide a full URL starting with https://", file=sys.stderr)
            sys.exit(1)

    scripts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts")
    collect_script = os.path.join(scripts_dir, "collect.py")
    build_script = os.path.join(scripts_dir, "build_xlsx.py")

    # Use a temp dir for TSVs; clean up regardless of outcome
    tmp_dir = tempfile.mkdtemp(prefix="yt_export_")
    meta_tsv = os.path.join(tmp_dir, "channel_meta.tsv")
    playlists_tsv = os.path.join(tmp_dir, "playlists.tsv")
    videos_tsv = os.path.join(tmp_dir, "videos.tsv")

    try:
        collect_cmd = [sys.executable, collect_script, url, meta_tsv, playlists_tsv, videos_tsv]
        if args.channel_name:
            collect_cmd += ["--channel-name", args.channel_name]
        run(collect_cmd, "collect.py")

        # Derive output dir from channel meta if not specified
        channel_id = "export"
        if os.path.exists(meta_tsv):
            with open(meta_tsv, encoding="utf-8") as f:
                line = f.readline().strip()
                parts = line.split("\t")
                if len(parts) >= 3:
                    channel_id = parts[2] or "export"

        output_dir = args.output_dir or os.path.join("exports", f"{channel_id}_export")
        os.makedirs(output_dir, exist_ok=True)

        n_playlists = count_tsv_lines(playlists_tsv)
        n_videos = count_tsv_lines(videos_tsv)

        if args.dry_run:
            print(f"[export] Dry run complete.")
            print(f"  Playlists : {n_playlists}")
            print(f"  Videos    : {n_videos}")
            print(f"  (xlsx write skipped)")
            return

        output_xlsx = os.path.join(output_dir, "channel_export.xlsx")
        build_cmd = [sys.executable, build_script, meta_tsv, playlists_tsv, videos_tsv, output_xlsx]
        run(build_cmd, "build_xlsx.py")

        print(f"\n[export] Done!")
        print(f"  Playlists : {n_playlists}")
        print(f"  Videos    : {n_videos}")
        print(f"  Output    : {os.path.abspath(output_xlsx)}")

    finally:
        # Always clean up temp TSVs
        for path in [meta_tsv, playlists_tsv, videos_tsv]:
            try:
                os.remove(path)
            except FileNotFoundError:
                pass
        try:
            os.rmdir(tmp_dir)
        except OSError:
            pass


if __name__ == "__main__":
    main()
