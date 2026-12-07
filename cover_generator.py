import os
import subprocess

COVER_CAPTURE_TIME = 80
COVER_WIDTH = 320
COVER_HEIGHT = 180


def get_video_duration(video_path, ffmpeg_exe):
    ffprobe_exe = os.path.join(
        os.path.dirname(ffmpeg_exe),
        "ffprobe.exe",
    )

    if not os.path.exists(ffprobe_exe):
        ffprobe_exe = "ffprobe"

    result = subprocess.run(
        [
            ffprobe_exe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            video_path,
        ],
        capture_output=True,
        text=True,
        check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )

    return float(result.stdout.strip())


# --------------------
# 掃描是否有封面圖
# --------------------
def scan_missing_covers(videos, cover_folder, source_root=None):
    """
    掃描所有影片，回傳缺少封面圖的影片路徑清單
    """
    missing = []

    for video_path in videos:
        cover_path = video_to_cover_path(
            video_path,
            cover_folder,
            source_root,
        )

        if not os.path.exists(cover_path):
            missing.append(video_path)

    return missing


# --------------------
# 封面圖生成
# --------------------
def generate_video_cover(
    video_path,
    cover_path,
    ffmpeg_exe,
    cancel_state,
):
    if cancel_state["requested"]:
        return

    if os.path.exists(cover_path):
        return

    os.makedirs(os.path.dirname(cover_path), exist_ok=True)

    # 自動判斷 ffmpeg 路徑
    if os.path.exists(ffmpeg_exe):
        ffmpeg_cmd = ffmpeg_exe
    else:
        ffmpeg_cmd = "ffmpeg"

    duration = get_video_duration(video_path, ffmpeg_exe)
    timestamp = min(duration * 0.2, COVER_CAPTURE_TIME)

    subprocess.run(
        [
            ffmpeg_cmd,
            "-ss",
            str(timestamp),
            "-i",
            video_path,
            "-frames:v",
            "1",
            "-vf",
            f"scale={COVER_WIDTH}:{COVER_HEIGHT}:force_original_aspect_ratio=decrease,"
            f"pad={COVER_WIDTH}:{COVER_HEIGHT}:(ow-iw)/2:(oh-ih)/2:black",
            cover_path,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=True,
    )


def replace_video_cover(video_path, cover_path, timestamp, ffmpeg_exe):
    if os.path.exists(ffmpeg_exe):
        ffmpeg_cmd = ffmpeg_exe
    else:
        ffmpeg_cmd = "ffmpeg"

    temp_cover_path = f"{cover_path}.tmp.jpg"

    subprocess.run(
        [
            ffmpeg_cmd,
            "-y",
            "-ss",
            str(timestamp),
            "-i",
            video_path,
            "-frames:v",
            "1",
            "-vf",
            f"scale={COVER_WIDTH}:{COVER_HEIGHT}:force_original_aspect_ratio=decrease,"
            f"pad={COVER_WIDTH}:{COVER_HEIGHT}:(ow-iw)/2:(oh-ih)/2:black",
            temp_cover_path,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=True,
    )

    os.replace(temp_cover_path, cover_path)


def video_to_cover_path(video_path, cover_folder, source_root=None):
    video_name = os.path.basename(video_path)

    if source_root:
        relative_folder = os.path.relpath(
            os.path.dirname(video_path),
            source_root,
        )
        cover_folder = os.path.join(cover_folder, relative_folder)

    return os.path.join(cover_folder, f"{video_name}.jpg")


def ensure_default_cover(cover_folder):
    # 預設封面（黑底）
    default_cover = os.path.join(cover_folder, "default.jpg")

    if not os.path.exists(default_cover):
        from PIL import Image

        img = Image.new("RGB", (COVER_WIDTH, COVER_HEIGHT), color=(0, 0, 0))
        img.save(default_cover)

    return default_cover
