import os
import sys
from pathlib import Path
from urllib.parse import quote

if getattr(sys, "frozen", False):
    PROJECT_DIR = Path(sys.executable).resolve().parent
else:
    PROJECT_DIR = Path(__file__).resolve().parents[2]

APP_DIR = PROJECT_DIR / "app"

USER_DATA_DIR = PROJECT_DIR / "UserData"
OUTPUT_DIR = USER_DATA_DIR / "Output"
SETTINGS_DIR = USER_DATA_DIR / "Settings"
STATUS_DIR = USER_DATA_DIR / "Status"

FFMPEG_EXE = PROJECT_DIR / "ffmpeg" / "bin" / "ffmpeg.exe"

LAST_MOVE_DESTINATION_PATH = SETTINGS_DIR / "_last_move_destination.json"
COVER_EDIT_STATUS_PATH = STATUS_DIR / "_cover_edit_status.json"


def relative_path(from_path, to_path):
    from_path_abs = os.path.abspath(from_path)
    to_path_abs = os.path.abspath(to_path)
    from_drive = os.path.splitdrive(from_path_abs)[0].lower()
    to_drive = os.path.splitdrive(to_path_abs)[0].lower()

    if from_drive == to_drive:
        rel = os.path.relpath(
            to_path_abs, start=os.path.dirname(from_path_abs)
        ).replace("\\", "/")
        return quote(rel)
    else:
        return Path(to_path_abs).as_uri()


def folder_to_html_name(SOURCE_ROOT, folder_path):
    rel = os.path.relpath(folder_path, SOURCE_ROOT)
    return os.path.join(rel, "index.html")


def video_to_html_name(video_name):
    return f"{video_name}.html"
