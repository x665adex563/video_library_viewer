import os
from pathlib import Path
from urllib.parse import quote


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
