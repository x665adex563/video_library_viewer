import os
import sys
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

    replace_video_cover(
        video_path,
        cover_path,
        timestamp,
        ffmpeg_exe,
    )

    print(f"封面替換成功：{cover_path}")


if __name__ == "__main__":
    handle_command(sys.argv[1])
