# 網頁看影片v2(預覽圖)

import os
import webbrowser
import re
import subprocess
from tkinter import Label, Button
from tkinter import Toplevel
from pathlib import Path
from cover_generator import video_to_cover_path

from core.paths import (
    relative_path,
    folder_to_html_name,
    video_to_html_name,
)

from core.video_pages import (
    build_video_list,
    build_video_page_html,
    generate_video_page,
)

from core.search_pages import (
    build_index_page_html,
    build_video_search_data,
    build_search_page_html,
)

from core.library_pages import (
    VIDEO_EXTENSIONS,
    natural_sort_key,
    get_videos,
    get_subdirectories,
    build_video_list_item,
    build_folder_list_item,
    build_chapter_page_html,
    generate_chapter_html,
    generate_index_html,
)


# --------------------
# 設定 / 常數
# --------------------
def get_all_videos(SOURCE_ROOT):
    videos = []

    for root, _, files in os.walk(SOURCE_ROOT):
        for f in files:
            if f.lower().endswith(VIDEO_EXTENSIONS):
                videos.append(os.path.join(root, f))

    return videos


# --------------------
# 首頁函式
# --------------------
def open_index(html_folder, index_file_name):
    index_path = Path(html_folder) / index_file_name

    if not index_path.exists():
        return

    url = index_path.as_uri()
    chrome = find_chrome_path()

    if chrome:
        subprocess.Popen([chrome, url])
    else:
        webbrowser.open(url)


# --------------------
# 生成封面圖時的進度提示窗
# --------------------
def create_progress_window(root, total, cancel_state):
    win = Toplevel(root)
    win.title("生成中")
    win.geometry("320x120")
    win.resizable(False, False)

    label = Label(win, text=f"已處理 0 / {total}", font=("Segoe UI", 12))
    label.pack(pady=10)

    def cancel():
        cancel_state["requested"] = True

    btn = Button(win, text="取消並開啟網頁", command=cancel)
    btn.pack(pady=5)

    return win, label


# --------------------
# 確保用Chrome開啟
# --------------------
def find_chrome_path():
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None
