import os
import sys
import json
import ctypes
from ctypes import wintypes
from urllib.parse import urlparse, parse_qs

from cover_generator import replace_video_cover, video_to_cover_path
from core.paths import video_to_html_name


def move_to_recycle_bin(file_path):
    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("wFunc", wintypes.UINT),
            ("pFrom", wintypes.LPCWSTR),
            ("pTo", wintypes.LPCWSTR),
            ("fFlags", wintypes.WORD),
            ("fAnyOperationsAborted", wintypes.BOOL),
            ("hNameMappings", ctypes.c_void_p),
            ("lpszProgressTitle", wintypes.LPCWSTR),
        ]

    operation = SHFILEOPSTRUCTW(
        None,
        3,  # FO_DELETE
        file_path + "\0\0",
        None,
        0x40 | 0x10 | 0x04 | 0x400,
        False,
        None,
        None,
    )

    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))

    if result != 0 or operation.fAnyOperationsAborted:
        raise OSError(f"無法將檔案移至資源回收筒：{file_path}")


def handle_command(uri):
    parsed = urlparse(uri)

    if parsed.scheme != "videoviewer":
        raise ValueError("不支援的指令")

    if parsed.netloc == "delete-video":
        params = parse_qs(parsed.query)

        video_path = params["video"][0]
        request_id = params["request_id"][0]
        source_root = params["root"][0]

        try:
            move_to_recycle_bin(video_path)

        except Exception as error:
            status = {
                "request_id": request_id,
                "status": "error",
                "message": str(error),
            }

            print(f"影片刪除失敗：{error}")

        else:
            app_dir = os.path.dirname(os.path.abspath(__file__))
            video_folder_name = os.path.basename(os.path.normpath(source_root))

            viewer_folder = os.path.join(
                app_dir,
                "_preview_image_editor_output",
                video_folder_name,
            )

            html_folder = os.path.join(viewer_folder, "html")
            cover_folder = os.path.join(viewer_folder, "covers")

            relative_folder = os.path.relpath(
                os.path.dirname(video_path),
                source_root,
            )

            video_name = os.path.basename(video_path)

            html_path = os.path.join(
                html_folder,
                relative_folder,
                video_to_html_name(video_name),
            )

            cover_path = video_to_cover_path(
                video_path,
                cover_folder,
                source_root,
            )

            try:
                if os.path.exists(html_path):
                    os.remove(html_path)

                if os.path.exists(cover_path):
                    os.remove(cover_path)

            except Exception as error:
                print(f"附屬檔案清理失敗：{error}")

            status = {
                "request_id": request_id,
                "status": "success",
            }

            print(f"影片已移至資源回收筒：{video_path}")

        app_dir = os.path.dirname(os.path.abspath(__file__))
        status_path = os.path.join(app_dir, "_cover_edit_status.json")
        temp_status_path = f"{status_path}.tmp"

        with open(temp_status_path, "w", encoding="utf-8") as f:
            json.dump(status, f, ensure_ascii=False)

        os.replace(temp_status_path, status_path)
        return

    if parsed.netloc != "change-cover":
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
