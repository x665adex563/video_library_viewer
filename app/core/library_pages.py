import os
import re
from pathlib import Path
from html import escape
from app.core.video_pages import (
    generate_video_page,
    build_video_list,
    build_video_page_html,
)

from app.core.paths import (
    relative_path,
    folder_to_html_name,
    video_to_html_name,
)
from app.cover_generator import video_to_cover_path

from app.core.search_pages import (
    build_index_page_html,
    build_video_search_data,
    build_search_page_html,
)

VIDEO_EXTENSIONS = (".mp4", ".mkv", ".webm", ".avi", ".mov")


# --------------------
# 影片播放頁
# --------------------
def build_video_list_item(
    html_file,
    page,
    cover_path,
    video_name,
    video_path,
    source_root,
):
    return f"""<li class="video-card relative w-[240px] bg-[#111] rounded-lg overflow-hidden text-center"
                    data-video-path="{escape(os.path.abspath(video_path), quote=True)}"
                    data-source-root="{escape(os.path.abspath(source_root), quote=True)}">
  <button class="card-menu-button absolute top-[6px] right-[6px] z-10 w-8 h-8 border-0 rounded-md bg-black/35 text-white text-[22px] cursor-pointer" type="button">⋮</button>
    <div class="card-menu hidden absolute top-[42px] right-[6px] z-10 bg-[#222] border border-[#444] rounded-md p-1">
      <button class="change-cover-button px-3 py-2 border-0 bg-transparent text-white cursor-pointer whitespace-nowrap text-base hover:bg-[#444]" type="button">更改封面圖</button>
      <button class="move-video-button block w-full px-3 py-2 text-left font-[inherit] text-white bg-transparent border-0 cursor-pointer hover:bg-[#444]" type="button">移動</button>
      <button class="delete-video-button block w-full px-3 py-2 text-left font-[inherit] text-[#ff4d4f] bg-transparent border-0 cursor-pointer hover:bg-transparent hover:text-[#ff7875]" type="button">刪除影片</button>
    </div>
  <a href="{relative_path(html_file, page)}">
    <img class="video-thumb w-full aspect-video object-cover bg-black" src="{relative_path(html_file, cover_path)}">
    <div class="item-name my-[6px] text-sm text-white">{video_name}</div>
  </a>
</li>
"""


def build_folder_list_item(child_html, folder_name):
    return f"""<li class="w-[240px] bg-[#111] rounded-lg overflow-hidden text-center">
  <a href="{child_html}">
    <div class="folder-thumb w-full aspect-video flex items-center justify-center text-[36px] bg-[#111] text-white">📁</div>
    <div class="item-name my-[6px] text-sm text-white">{folder_name}</div>
  </a>
</li>
"""


def build_chapter_page_html(
    folder_name,
    content,
    video_search_data,
    back_link,
    search_link,
    css_link,
):
    template_path = (
        Path(__file__).parent.parent / "html_templates" / "chapter_page.html"
    )

    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()

    partial_path = (
        Path(__file__).parent.parent
        / "html_templates"
        / "partials"
        / "common_controls.html"
    )

    with open(partial_path, "r", encoding="utf-8") as f:
        common_controls = f.read()

    html = html.replace("{{COMMON_CONTROLS}}", common_controls)
    search_partial_path = (
        Path(__file__).parent.parent
        / "html_templates"
        / "partials"
        / "common_search.html"
    )

    with open(search_partial_path, "r", encoding="utf-8") as f:
        common_search = f.read()

    html = html.replace("{{COMMON_SEARCH}}", common_search)

    html = html.replace("{{TITLE}}", folder_name)
    html = html.replace("{{CONTENT}}", content)
    html = html.replace("{{ALL_VIDEOS}}", video_search_data)
    html = html.replace("{{BACK_LINK}}", back_link)
    html = html.replace("{{SEARCH_LINK}}", search_link)
    html = html.replace("{{CSS_LINK}}", css_link)

    return html


# --------------------
# 章節頁（使用封面圖）
# --------------------
def generate_chapter_html(
    SOURCE_ROOT,
    folder,
    parent_html,
    all_videos,
    html_folder,
    cover_folder,
    total_videos,
    processed_videos,
    ffmpeg_exe,
    cancel_state,
    update_progress,
):
    subdirs = get_subdirectories(folder)

    videos = get_videos(folder)

    folder_name = os.path.basename(folder)
    html_name = folder_to_html_name(SOURCE_ROOT, folder)
    html_file = os.path.join(html_folder, html_name)

    os.makedirs(os.path.dirname(html_file), exist_ok=True)

    video_search_data = build_video_search_data(
        all_videos,
        html_folder,
        cover_folder,
        html_file,
        SOURCE_ROOT,
    )

    content = ""

    # 子資料夾
    for d in subdirs:
        d_path = os.path.join(folder, d)
        child_html = os.path.join(
            html_folder,
            folder_to_html_name(SOURCE_ROOT, d_path),
        )

        processed_videos = generate_chapter_html(
            SOURCE_ROOT,
            d_path,
            html_file,
            all_videos,
            html_folder,
            cover_folder,
            total_videos,
            processed_videos,
            ffmpeg_exe,
            cancel_state,
            update_progress,
        )

        content += build_folder_list_item(
            relative_path(html_file, child_html),
            d,
        )

    # 影片
    for vid in videos:
        vid_path = os.path.join(folder, vid)

        video_page, cover_path, processed_videos = generate_video_page(
            vid_path,
            SOURCE_ROOT,
            videos,
            html_file,
            html_folder,
            cover_folder,
            total_videos,
            processed_videos,
            ffmpeg_exe,
            cancel_state,
            update_progress,
        )

        content += build_video_list_item(
            html_file,
            video_page,
            cover_path,
            vid,
            vid_path,
            SOURCE_ROOT,
        )

    css_path = Path(__file__).parent.parent / "css" / "output.css"

    html = build_chapter_page_html(
        folder_name,
        content,
        video_search_data,
        relative_path(html_file, parent_html),
        relative_path(
            html_file,
            os.path.join(html_folder, "search.html"),
        ),
        relative_path(html_file, css_path),
    )

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)

    return processed_videos


def update_chapter_html(
    SOURCE_ROOT,
    folder,
    parent_html,
    all_videos,
    html_folder,
    cover_folder,
):
    subdirs = get_subdirectories(folder)
    videos = get_videos(folder)

    folder_name = os.path.basename(folder)
    html_name = folder_to_html_name(SOURCE_ROOT, folder)
    html_file = os.path.join(html_folder, html_name)

    os.makedirs(os.path.dirname(html_file), exist_ok=True)

    video_search_data = build_video_search_data(
        all_videos,
        html_folder,
        cover_folder,
        html_file,
        SOURCE_ROOT,
    )

    content = ""

    # 子資料夾
    for d in subdirs:
        d_path = os.path.join(folder, d)
        child_html = os.path.join(
            html_folder,
            folder_to_html_name(SOURCE_ROOT, d_path),
        )

        content += build_folder_list_item(
            relative_path(html_file, child_html),
            d,
        )

    # 影片：重新寫入播放頁，但沿用既有封面
    for vid in videos:
        vid_path = os.path.join(folder, vid)

        video_page = os.path.join(
            os.path.dirname(html_file),
            video_to_html_name(vid),
        )

        cover_path = video_to_cover_path(
            vid_path,
            cover_folder,
            SOURCE_ROOT,
        )

        os.makedirs(os.path.dirname(video_page), exist_ok=True)

        css_path = Path(__file__).parent.parent / "css" / "output.css"

        video_list_json = build_video_list(
            videos,
            html_folder,
            video_page,
            folder,
            cover_folder,
            SOURCE_ROOT,
        )

        video_html = build_video_page_html(
            os.path.basename(vid),
            os.path.splitext(vid)[0],
            relative_path(video_page, vid_path),
            video_list_json,
            relative_path(video_page, html_file),
            vid_path,
            SOURCE_ROOT,
            relative_path(video_page, css_path),
        )

        with open(video_page, "w", encoding="utf-8") as f:
            f.write(video_html)

        content += build_video_list_item(
            html_file,
            video_page,
            cover_path,
            vid,
            vid_path,
            SOURCE_ROOT,
        )

    css_path = Path(__file__).parent.parent / "css" / "output.css"

    html = build_chapter_page_html(
        folder_name,
        content,
        video_search_data,
        relative_path(html_file, parent_html),
        relative_path(
            html_file,
            os.path.join(html_folder, "search.html"),
        ),
        relative_path(html_file, css_path),
    )

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)


# --------------------
# 首頁
# --------------------
def generate_index_html(
    SOURCE_ROOT,
    folder,
    all_videos,
    cover_folder,
    html_folder,
    index_name,
    total_videos,
    processed_videos,
    ffmpeg_exe,
    cancel_state,
    update_progress,
):

    html_file = os.path.join(html_folder, index_name)
    folder_name = os.path.basename(folder)

    subdirs = get_subdirectories(folder)

    videos = get_videos(folder)

    search_file = os.path.join(html_folder, "search.html")

    video_search_data = build_video_search_data(
        all_videos,
        html_folder,
        cover_folder,
        search_file,
        SOURCE_ROOT,
    )

    css_path = Path(__file__).parent.parent / "css" / "output.css"

    search_html = build_search_page_html(
        "搜尋結果",
        index_name,
        video_search_data,
        "",
        relative_path(search_file, css_path),
    )

    with open(search_file, "w", encoding="utf-8") as f:
        f.write(search_html)

    html = build_index_page_html(
        folder_name,
        video_search_data,
        relative_path(html_file, css_path),
    )

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)

        # 子資料夾
        for d in subdirs:
            d_path = os.path.join(folder, d)
            child_html = os.path.join(
                html_folder,
                folder_to_html_name(SOURCE_ROOT, d_path),
            )

            f.write(
                build_folder_list_item(
                    relative_path(html_file, child_html),
                    d,
                )
            )

            # 生成章節 HTML
            processed_videos = generate_chapter_html(
                SOURCE_ROOT,
                d_path,
                html_file,
                all_videos,
                html_folder,
                cover_folder,
                total_videos,
                processed_videos,
                ffmpeg_exe,
                cancel_state,
                update_progress,
            )

        # 影片
        for v in videos:
            v_path = os.path.join(folder, v)
            page, cover_path, processed_videos = generate_video_page(
                v_path,
                SOURCE_ROOT,
                videos,
                html_file,
                html_folder,
                cover_folder,
                total_videos,
                processed_videos,
                ffmpeg_exe,
                cancel_state,
                update_progress,
            )

            f.write(
                build_video_list_item(
                    html_file,
                    page,
                    cover_path,
                    v,
                    v_path,
                    SOURCE_ROOT,
                )
            )

        f.write("</ul></body></html>")

    return processed_videos


def update_search_html(
    SOURCE_ROOT,
    all_videos,
    cover_folder,
    html_folder,
    index_name,
):
    search_file = os.path.join(html_folder, "search.html")

    video_search_data = build_video_search_data(
        all_videos,
        html_folder,
        cover_folder,
        search_file,
        SOURCE_ROOT,
    )

    css_path = Path(__file__).parent.parent / "css" / "output.css"

    search_html = build_search_page_html(
        "搜尋結果",
        index_name,
        video_search_data,
        "",
        relative_path(search_file, css_path),
    )

    with open(search_file, "w", encoding="utf-8") as f:
        f.write(search_html)

    return video_search_data


def update_index_and_search_html(
    SOURCE_ROOT,
    all_videos,
    cover_folder,
    html_folder,
    index_name,
):
    html_file = os.path.join(html_folder, index_name)

    folder_name = os.path.basename(SOURCE_ROOT)
    subdirs = get_subdirectories(SOURCE_ROOT)
    videos = get_videos(SOURCE_ROOT)

    video_search_data = update_search_html(
        SOURCE_ROOT,
        all_videos,
        cover_folder,
        html_folder,
        index_name,
    )

    css_path = Path(__file__).parent.parent / "css" / "output.css"

    html = build_index_page_html(
        folder_name,
        video_search_data,
        relative_path(html_file, css_path),
    )

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)

        for d in subdirs:
            d_path = os.path.join(SOURCE_ROOT, d)
            child_html = os.path.join(
                html_folder,
                folder_to_html_name(SOURCE_ROOT, d_path),
            )

            f.write(
                build_folder_list_item(
                    relative_path(html_file, child_html),
                    d,
                )
            )

        for video in videos:
            video_path = os.path.join(SOURCE_ROOT, video)
            video_page = os.path.join(
                html_folder,
                video_to_html_name(video),
            )
            cover_path = video_to_cover_path(
                video_path,
                cover_folder,
                SOURCE_ROOT,
            )

            os.makedirs(os.path.dirname(video_page), exist_ok=True)

            video_list_json = build_video_list(
                videos,
                html_folder,
                video_page,
                SOURCE_ROOT,
                cover_folder,
                SOURCE_ROOT,
            )

            video_html = build_video_page_html(
                video,
                os.path.splitext(video)[0],
                relative_path(video_page, video_path),
                video_list_json,
                relative_path(video_page, html_file),
                video_path,
                SOURCE_ROOT,
                relative_path(video_page, css_path),
            )

            with open(video_page, "w", encoding="utf-8") as video_file:
                video_file.write(video_html)

            f.write(
                build_video_list_item(
                    html_file,
                    video_page,
                    cover_path,
                    video,
                    video_path,
                    SOURCE_ROOT,
                )
            )

        f.write("</ul></body></html>")


# --------------------
# 工具
# --------------------
def natural_sort_key(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def get_videos(folder):
    return sorted(
        [f for f in os.listdir(folder) if f.lower().endswith(VIDEO_EXTENSIONS)],
        key=natural_sort_key,
    )


def get_subdirectories(folder):
    return sorted(
        [d for d in os.listdir(folder) if os.path.isdir(os.path.join(folder, d))],
        key=natural_sort_key,
    )
