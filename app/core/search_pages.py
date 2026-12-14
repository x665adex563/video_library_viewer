import json
import os
from pathlib import Path

from app.cover_generator import video_to_cover_path
from app.core.paths import relative_path, video_to_html_name


def build_index_page_html(folder_name, video_search_data, css_link):
    template_path = Path(__file__).parent.parent / "html_templates" / "index_page.html"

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

    html = html.replace("{folder_name}", folder_name)
    html = html.replace("{{ALL_VIDEOS}}", video_search_data)
    html = html.replace("{{CSS_LINK}}", css_link)

    return html


def build_video_search_data(
    videos,
    html_folder,
    cover_folder,
    search_file,
    SOURCE_ROOT,
):
    search_data = []

    for video_path in videos:
        video_name = os.path.basename(video_path)
        relative_folder = os.path.relpath(
            os.path.dirname(video_path),
            SOURCE_ROOT,
        )
        video_page = os.path.join(
            html_folder,
            relative_folder,
            video_to_html_name(video_name),
        )
        cover_path = video_to_cover_path(
            video_path,
            cover_folder,
            SOURCE_ROOT,
        )

        search_data.append(
            {
                "name": os.path.splitext(video_name)[0],
                "link": relative_path(search_file, video_page),
                "thumb": relative_path(search_file, cover_path),
            }
        )

    return json.dumps(search_data, ensure_ascii=False)


def build_search_page_html(
    title,
    home_page,
    all_videos,
    results,
    css_link,
):
    template_path = Path(__file__).parent.parent / "html_templates" / "search_page.html"

    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()

    search_partial_path = (
        Path(__file__).parent.parent
        / "html_templates"
        / "partials"
        / "common_search.html"
    )

    with open(search_partial_path, "r", encoding="utf-8") as f:
        common_search = f.read()

    html = html.replace("{{COMMON_SEARCH}}", common_search)

    html = html.replace("{{CSS_LINK}}", css_link)
    html = html.replace("{{TITLE}}", title)
    html = html.replace("{{HOME_PAGE}}", home_page)
    html = html.replace("{{ALL_VIDEOS}}", all_videos)
    html = html.replace("{{RESULTS}}", results)

    return html
