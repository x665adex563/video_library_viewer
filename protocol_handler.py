import os
import sys
import json
from urllib.parse import urlparse, parse_qs

from cover_generator import replace_video_cover, video_to_cover_path


def handle_command(uri):
    parsed = urlparse(uri)

    if parsed.scheme != "videoviewer" or parsed.netloc != "change-cover":
        raise ValueError("不支援的指令")

    params = parse_qs(parsed.query)

    video_path = params["video"][0]
    source_root = params["root"][0]
    timestamp = float(params["timestamp"][0])
    request_id = params["request_id"][0]

    app_dir = os.path.dirname(os.path.abspath(__file__))
    video_folder_name = os.path.basename(os.path.normpath(source_root))

    cover_folder = os.path.join(
        app_dir,
        "_preview_image_editor_output",
        video_folder_name,
        "covers",
    )

    cover_path = video_to_cover_path(
        video_path,
        cover_folder,
        source_root,
    )

    ffmpeg_exe = os.path.join(app_dir, "ffmpeg", "bin", "ffmpeg.exe")

    status_path = os.path.join(app_dir, "_cover_edit_status.json")

    try:
        replace_video_cover(
            video_path,
            cover_path,
            timestamp,
            ffmpeg_exe,
        )

        status = {
            "request_id": request_id,
            "status": "success",
        }

        print(f"封面替換成功：{cover_path}")

    except Exception as error:
        status = {
            "request_id": request_id,
            "status": "error",
            "message": str(error),
        }

        print(f"封面替換失敗：{error}")

    temp_status_path = f"{status_path}.tmp"

    with open(temp_status_path, "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False)

    os.replace(temp_status_path, status_path)


if __name__ == "__main__":
    handle_command(sys.argv[1])
