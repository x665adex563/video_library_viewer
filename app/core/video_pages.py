import json
import os
from pathlib import Path

from app.cover_generator import (
    ensure_default_cover,
    generate_video_cover,
    video_to_cover_path,
)
from app.core.paths import (
    PROJECT_DIR,
    relative_path,
    video_to_html_name,
)


def build_video_list(
    videos,
    html_folder,
    html_file,
    video_folder,
    cover_folder,
    source_root,
):
    video_list = []
    for vid in videos:
        vid_base = os.path.splitext(vid)[0]
        vid_html = os.path.join(
            os.path.dirname(html_file),
            video_to_html_name(vid),
        )
        video_cover = video_to_cover_path(
            os.path.join(video_folder, vid),
            cover_folder,
            source_root,
        )

        video_list.append(
            {
                "name": vid_base,
                "html": relative_path(html_file, vid_html),
                "cover": relative_path(html_file, video_cover),
            }
        )

    return json.dumps(video_list, ensure_ascii=False)


def build_video_page_html(
    video_name,
    video_base,
    rel_video_path,
    video_list_json,
    back_link,
    video_path,
    source_root,
    css_link,
):
    template_path = Path(__file__).parent.parent / "html_templates" / "video_page.html"

    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()

    html = html.replace("{video_name}", video_name)
    html = html.replace("{video_base}", video_base)
    html = html.replace("{rel_video_path}", rel_video_path)
    html = html.replace("__VIDEO_LIST_JSON__", video_list_json)
    html = html.replace("{back_link}", back_link)
    html = html.replace("__VIDEO_PATH_JSON__", json.dumps(video_path))
    html = html.replace("__SOURCE_ROOT_JSON__", json.dumps(source_root))
    html = html.replace("{{CSS_LINK}}", css_link)
    html = html.replace(
        "__PROJECT_PICKER_ID__",
        json.dumps(PROJECT_DIR.name),
    )

    return html


def generate_video_page(
    video_path,
    SOURCE_ROOT,
    videos,
    parent_html,
    html_folder,
    cover_folder,
    total_videos,
    processed_videos,
    ffmpeg_exe,
    cancel_state,
    update_progress,
):
    video_name = os.path.basename(video_path)
    video_base = os.path.splitext(video_name)[0]

    relative_folder = os.path.relpath(
        os.path.dirname(video_path),
        SOURCE_ROOT,
    )
    html_file = os.path.join(
        html_folder,
        relative_folder,
        video_to_html_name(video_name),
    )
    os.makedirs(os.path.dirname(html_file), exist_ok=True)

    default_cover = ensure_default_cover(cover_folder)

    # 封面路徑
    cover_path = video_to_cover_path(
        video_path,
        cover_folder,
        SOURCE_ROOT,
    )

    if cancel_state["requested"] and not os.path.exists(cover_path):
        # 不生成缺少的封面，改用預設封面
        cover_path = default_cover
    elif not cancel_state["requested"]:
        # 生成封面
        try:
            generate_video_cover(
                video_path,
                cover_path,
                ffmpeg_exe,
                cancel_state,
            )
        except Exception:
            if os.path.exists(cover_path):
                os.remove(cover_path)

            cover_path = default_cover

    css_path = Path(__file__).parent.parent / "css" / "output.css"
    css_link = relative_path(html_file, css_path)
    rel_video_path = relative_path(html_file, video_path)

    video_list_json = build_video_list(
        videos,
        html_folder,
        html_file,
        os.path.dirname(video_path),
        cover_folder,
        SOURCE_ROOT,
    )

    # ---------- 寫入 HTML ----------
    html = build_video_page_html(
        video_name,
        video_base,
        rel_video_path,
        video_list_json,
        relative_path(html_file, parent_html),
        video_path,
        SOURCE_ROOT,
        css_link,
    )

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)

    processed_videos += 1

    update_progress(processed_videos, total_videos)

    return html_file, cover_path, processed_videos
