#!/usr/bin/env python3
"""Build a formatted .xlsx spreadsheet from channel TSV data."""
import csv
import datetime
import os
import sys

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:
    print("[build_xlsx] ERROR: openpyxl not installed. Run: pip install openpyxl", file=sys.stderr)
    sys.exit(1)

HEADER_FILL = PatternFill("solid", fgColor="4472C4")
HEADER_FONT = Font(name="Arial", size=10, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Arial", size=10)
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)


def read_tsv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        return list(reader)


def seconds_to_hms(seconds):
    try:
        s = int(float(seconds))
    except (ValueError, TypeError):
        return "0:00:00"
    h = s // 3600
    m = (s % 3600) // 60
    sec = s % 60
    return f"{h}:{m:02d}:{sec:02d}"


def apply_header(ws, columns):
    ws.freeze_panes = "A2"
    for col_idx, col_name in enumerate(columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGNMENT


def auto_width(ws, min_width=10, max_width=60):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_len + 2, max_width))


def style_body(ws, start_row=2):
    for row in ws.iter_rows(min_row=start_row):
        for cell in row:
            cell.font = BODY_FONT


def build_xlsx(meta_tsv, playlists_tsv, videos_tsv, output_path):
    meta_rows = read_tsv(meta_tsv)
    playlist_rows = read_tsv(playlists_tsv)
    video_rows = read_tsv(videos_tsv)

    channel_name = meta_rows[0][0] if meta_rows else "Unknown"
    channel_url = meta_rows[0][1] if meta_rows else ""

    wb = openpyxl.Workbook()

    # --- Overview sheet ---
    ws_overview = wb.active
    ws_overview.title = "Overview"
    apply_header(ws_overview, ["Field", "Value"])

    export_date = datetime.date.today().isoformat()
    n_playlists = len(playlist_rows)
    n_videos = len(video_rows)
    total_seconds = sum(
        int(float(r[4])) for r in video_rows if len(r) > 4 and r[4] not in ("", "NA")
    )

    overview_data = [
        ("Channel Name", channel_name),
        ("Channel URL", channel_url),
        ("Export Date", export_date),
        ("Total Playlists", n_playlists),
        ("Total Videos", n_videos),
        ("Total Duration", seconds_to_hms(total_seconds)),
    ]
    for row_data in overview_data:
        ws_overview.append(row_data)

    style_body(ws_overview)
    auto_width(ws_overview)

    # --- Videos sheet ---
    ws_videos = wb.create_sheet("Videos")
    video_columns = [
        "playlist_title", "playlist_id", "video_title", "video_id",
        "duration_hms", "upload_date", "uploader", "video_url",
    ]
    apply_header(ws_videos, video_columns)

    playlist_titles = sorted({r[0] for r in video_rows if r}) if video_rows else []
    dv_formula = '"%s"' % ",".join(playlist_titles) if playlist_titles else '""'
    dv = DataValidation(type="list", formula1=dv_formula, allow_blank=True)
    ws_videos.add_data_validation(dv)

    for r in video_rows:
        if len(r) < 7:
            continue
        playlist_title, playlist_id, video_title, video_id, duration_sec, upload_date, uploader = r[:7]
        video_url = f"https://www.youtube.com/watch?v={video_id}" if video_id else ""
        duration_hms = seconds_to_hms(duration_sec)
        row_vals = [playlist_title, playlist_id, video_title, video_id, duration_hms, upload_date, uploader, video_url]
        ws_videos.append(row_vals)

    # Apply dropdown to playlist_title column (A)
    if len(video_rows) > 0:
        dv.sqref = f"A2:A{len(video_rows) + 1}"

    style_body(ws_videos)
    auto_width(ws_videos)

    # --- Playlists sheet ---
    ws_playlists = wb.create_sheet("Playlists")
    playlist_columns = ["playlist_id", "playlist_title", "video_count", "playlist_url"]
    apply_header(ws_playlists, playlist_columns)

    for r in playlist_rows:
        if len(r) < 3:
            continue
        playlist_id, playlist_title, video_count = r[:3]
        playlist_url = f"https://www.youtube.com/playlist?list={playlist_id}" if playlist_id else ""
        ws_playlists.append([playlist_id, playlist_title, video_count, playlist_url])

    style_body(ws_playlists)
    auto_width(ws_playlists)

    wb.save(output_path)
    print(f"[build_xlsx] Saved: {output_path}", file=sys.stderr)


def main():
    if len(sys.argv) != 5:
        print(
            f"Usage: {sys.argv[0]} <channel_meta_tsv> <playlists_tsv> <videos_tsv> <output_xlsx>",
            file=sys.stderr,
        )
        sys.exit(1)

    meta_tsv, playlists_tsv, videos_tsv, output_path = sys.argv[1:]
    build_xlsx(meta_tsv, playlists_tsv, videos_tsv, output_path)


if __name__ == "__main__":
    main()
