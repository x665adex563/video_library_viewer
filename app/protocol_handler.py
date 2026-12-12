import os
import sys
import json
import ctypes
import shutil

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_DIR)

import tkinter as tk
from tkinter import filedialog
from ctypes import wintypes
from urllib.parse import urlparse, parse_qs
from app.video_viewer import get_all_videos, generate_index_html
from app.core.library_pages import (
    update_chapter_html,
    update_index_and_search_html,
    update_search_html,
)
from app.cover_generator import replace_video_cover, video_to_cover_path
from app.core.paths import (
    OUTPUT_DIR,
    FFMPEG_EXE,
    LAST_MOVE_DESTINATION_PATH,
    COVER_EDIT_STATUS_PATH,
    video_to_html_name,
    folder_to_html_name,
)

sys.stdout = open(os.devnull, "w", encoding="utf-8")
sys.stderr = open(os.devnull, "w", encoding="utf-8")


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


def get_last_move_destination(source_root):
    settings_path = LAST_MOVE_DESTINATION_PATH

    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            settings = json.load(f)

        key = os.path.normcase(os.path.abspath(source_root))
        destination = settings.get(key)

        if destination and os.path.isdir(destination):
            if os.path.commonpath(
                [
                    os.path.normcase(os.path.abspath(source_root)),
                    os.path.normcase(os.path.abspath(destination)),
                ]
            ) == os.path.normcase(os.path.abspath(source_root)):
                return destination

    except (OSError, json.JSONDecodeError, ValueError):
        pass

    return source_root


def save_last_move_destination(source_root, destination):
    settings_path = LAST_MOVE_DESTINATION_PATH
    os.makedirs(os.path.dirname(settings_path), exist_ok=True)

    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            settings = json.load(f)
    except (OSError, json.JSONDecodeError):
        settings = {}

    key = os.path.normcase(os.path.abspath(source_root))
    settings[key] = os.path.abspath(destination)

    temp_path = f"{settings_path}.tmp"

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)

    os.replace(temp_path, settings_path)


def select_move_destination(source_root):
    root = tk.Tk()
    root.withdraw()

    destination = filedialog.askdirectory(
        title="選擇影片移動目的地",
        initialdir=get_last_move_destination(source_root),
    )

    root.destroy()

    return destination


def validate_move_destination(source_root, video_path, destination):
    source_root = os.path.normcase(os.path.abspath(source_root))
    video_path = os.path.abspath(video_path)
    destination = os.path.normcase(os.path.abspath(destination))

    # 確認目的地位於影片庫根目錄內
    try:
        common_path = os.path.commonpath([source_root, destination])
    except ValueError:
        raise ValueError("目的地不在目前影片庫根目錄內")

    if common_path != source_root:
        raise ValueError("目的地不在目前影片庫根目錄內")

    # 不允許原地移動
    source_folder = os.path.normcase(os.path.dirname(video_path))

    if destination == source_folder:
        raise ValueError("影片已經位於這個資料夾")

    # 不允許覆蓋同名影片
    target_path = os.path.join(destination, os.path.basename(video_path))

    if os.path.exists(target_path):
        raise FileExistsError(f"目的地已存在同名影片：{target_path}")

    return target_path


def rebuild_video_library(source_root):
    video_folder_name = os.path.basename(os.path.normpath(source_root))

    viewer_folder = os.path.join(
        OUTPUT_DIR,
        video_folder_name,
    )

    html_folder = os.path.join(viewer_folder, "html")
    cover_folder = os.path.join(viewer_folder, "covers")

    videos = get_all_videos(source_root)
    total_videos = len(videos)

    ffmpeg_exe = str(FFMPEG_EXE)

    generate_index_html(
        source_root,
        source_root,
        videos,
        cover_folder,
        html_folder,
        f"{video_folder_name}.html",
        total_videos,
        0,
        ffmpeg_exe,
        {"requested": True},
        lambda processed, total: None,
    )


def move_video_file(video_path, source_root, destination):
    target_path = validate_move_destination(
        source_root,
        video_path,
        destination,
    )

    video_name = os.path.basename(video_path)

    video_folder_name = os.path.basename(os.path.normpath(source_root))

    cover_folder = os.path.join(
        OUTPUT_DIR,
        video_folder_name,
        "covers",
    )

    old_cover_path = video_to_cover_path(
        video_path,
        cover_folder,
        source_root,
    )

    new_cover_path = video_to_cover_path(
        target_path,
        cover_folder,
        source_root,
    )

    # 避免覆蓋目的地已存在的封面
    if os.path.exists(new_cover_path):
        raise FileExistsError(f"目的地已存在同名封面：{new_cover_path}")

    cover_exists = os.path.exists(old_cover_path)

    # 先移動影片，再移動封面
    shutil.move(video_path, target_path)

    try:
        if cover_exists:
            os.makedirs(
                os.path.dirname(new_cover_path),
                exist_ok=True,
            )
            shutil.move(old_cover_path, new_cover_path)

    except Exception:
        # 封面移動失敗，將影片移回原位置
        shutil.move(target_path, video_path)
        raise

    return target_path


def move_video_and_rebuild(video_path, source_root, destination):
    video_name = os.path.basename(video_path)
    video_folder_name = os.path.basename(os.path.normpath(source_root))

    viewer_folder = os.path.join(
        OUTPUT_DIR,
        video_folder_name,
    )

    html_folder = os.path.join(viewer_folder, "html")
    cover_folder = os.path.join(viewer_folder, "covers")
    index_name = f"{video_folder_name}.html"
    index_file = os.path.join(html_folder, index_name)

    old_folder = os.path.dirname(video_path)

    old_html_path = os.path.join(
        html_folder,
        os.path.relpath(old_folder, source_root),
        video_to_html_name(video_name),
    )

    old_cover_path = video_to_cover_path(
        video_path,
        cover_folder,
        source_root,
    )

    new_video_path = move_video_file(
        video_path,
        source_root,
        destination,
    )

    new_cover_path = video_to_cover_path(
        new_video_path,
        cover_folder,
        source_root,
    )

    def update_folder(folder, all_videos):
        folder = os.path.abspath(folder)
        root = os.path.abspath(source_root)

        if os.path.normcase(folder) == os.path.normcase(root):
            update_index_and_search_html(
                source_root,
                all_videos,
                cover_folder,
                html_folder,
                index_name,
            )
            return

        parent_folder = os.path.dirname(folder)

        if os.path.normcase(parent_folder) == os.path.normcase(root):
            parent_html = index_file
        else:
            parent_html = os.path.join(
                html_folder,
                folder_to_html_name(source_root, parent_folder),
            )

        update_chapter_html(
            source_root,
            folder,
            parent_html,
            all_videos,
            html_folder,
            cover_folder,
        )

    try:
        if os.path.exists(old_html_path):
            os.remove(old_html_path)

        all_videos = get_all_videos(source_root)

        folders_to_update = {
            os.path.normcase(os.path.abspath(old_folder)): old_folder,
            os.path.normcase(os.path.abspath(destination)): destination,
        }

        root_key = os.path.normcase(os.path.abspath(source_root))

        if root_key in folders_to_update:
            update_index_and_search_html(
                source_root,
                all_videos,
                cover_folder,
                html_folder,
                index_name,
            )
        else:
            update_search_html(
                source_root,
                all_videos,
                cover_folder,
                html_folder,
                index_name,
            )

        for folder in folders_to_update.values():
            if os.path.normcase(os.path.abspath(folder)) == root_key:
                continue

            update_folder(folder, all_videos)

    except Exception as error:
        # 嘗試將影片與封面移回原位置
        try:
            if os.path.exists(new_cover_path):
                os.makedirs(
                    os.path.dirname(old_cover_path),
                    exist_ok=True,
                )
                shutil.move(new_cover_path, old_cover_path)

            if os.path.exists(new_video_path):
                shutil.move(new_video_path, video_path)

            # 恢復原本的 HTML
            rebuild_video_library(source_root)

        except Exception as rollback_error:
            raise RuntimeError(
                f"移動或重建失敗：{error}\n" f"回復原狀也失敗：{rollback_error}"
            ) from error

        raise RuntimeError(f"移動後重建失敗，已嘗試恢復原狀：{error}") from error

    return new_video_path


def handle_command(uri):
    parsed = urlparse(uri)

    if parsed.scheme != "videoviewer":
        raise ValueError("不支援的指令")

    if parsed.netloc == "move-video":
        params = parse_qs(parsed.query)

        video_path = params["video"][0]
        source_root = params["root"][0]
        request_id = params["request_id"][0]

        status_path = COVER_EDIT_STATUS_PATH

        try:
            destination = select_move_destination(source_root)

            if not destination:
                status = {
                    "request_id": request_id,
                    "status": "cancelled",
                }

                print("使用者取消移動影片")

            else:
                new_video_path = move_video_and_rebuild(
                    video_path,
                    source_root,
                    destination,
                )

                save_last_move_destination(source_root, destination)

                status = {
                    "request_id": request_id,
                    "status": "success",
                }

                print(f"影片移動成功：{new_video_path}")

        except Exception as error:
            status = {
                "request_id": request_id,
                "status": "error",
                "message": str(error),
            }

            print(f"影片移動失敗：{error}")

        temp_status_path = f"{status_path}.tmp"
        os.makedirs(os.path.dirname(status_path), exist_ok=True)

        with open(temp_status_path, "w", encoding="utf-8") as f:
            json.dump(status, f, ensure_ascii=False)

        os.replace(temp_status_path, status_path)
        return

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
            try:
                # 重新生成影片庫 HTML
                rebuild_video_library(source_root)

                video_folder_name = os.path.basename(os.path.normpath(source_root))

                viewer_folder = os.path.join(
                    OUTPUT_DIR,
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

                # 清除已刪除影片的 HTML 與封面
                if os.path.exists(html_path):
                    os.remove(html_path)

                if os.path.exists(cover_path):
                    os.remove(cover_path)

                status = {
                    "request_id": request_id,
                    "status": "success",
                }

                print(f"影片已移至資源回收筒：{video_path}")

            except Exception as error:
                status = {
                    "request_id": request_id,
                    "status": "error",
                    "message": str(error),
                }

                print(f"影片刪除後重建失敗：{error}")

        status_path = COVER_EDIT_STATUS_PATH
        temp_status_path = f"{status_path}.tmp"
        os.makedirs(os.path.dirname(status_path), exist_ok=True)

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

    video_folder_name = os.path.basename(os.path.normpath(source_root))

    cover_folder = os.path.join(
        OUTPUT_DIR,
        video_folder_name,
        "covers",
    )

    cover_path = video_to_cover_path(
        video_path,
        cover_folder,
        source_root,
    )

    ffmpeg_exe = str(FFMPEG_EXE)

    status_path = COVER_EDIT_STATUS_PATH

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
    os.makedirs(os.path.dirname(status_path), exist_ok=True)

    with open(temp_status_path, "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False)

    os.replace(temp_status_path, status_path)


if __name__ == "__main__":
    handle_command(sys.argv[1])
