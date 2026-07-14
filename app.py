"""Small Flask app for fetching YouTube video metadata and creating download links.

Use this only for videos you own, videos with permission to download, or videos
where downloading is otherwise allowed by law and YouTube's terms.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlencode, urlparse

from flask import Flask, Response, jsonify, render_template, request, stream_with_context
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

app = Flask(__name__)

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._ -]+")


def is_youtube_url(url: str) -> bool:
    """Return whether *url* points to a supported YouTube host."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return False

    return parsed.scheme in {"http", "https"} and parsed.netloc.lower() in YOUTUBE_HOSTS


def clean_filename(value: str, fallback: str = "youtube-video") -> str:
    """Create a conservative filename that is safe for Content-Disposition."""
    cleaned = SAFE_FILENAME_RE.sub("", value).strip(" .")
    return cleaned or fallback


def extract_video_info(url: str) -> dict[str, Any]:
    """Fetch public metadata and a direct media URL for a YouTube video."""
    options = {
        "format": "best[ext=mp4]/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }

    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=False)

    if not info or info.get("_type") == "playlist":
        raise ValueError("Please provide a direct YouTube video URL, not a playlist.")

    return info


def video_payload(info: dict[str, Any], source_url: str) -> dict[str, Any]:
    """Build the JSON payload sent to the browser after a successful fetch."""
    title = info.get("title") or "YouTube video"
    duration = info.get("duration")
    duration_label = None
    if isinstance(duration, int):
        minutes, seconds = divmod(duration, 60)
        hours, minutes = divmod(minutes, 60)
        duration_label = f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes}:{seconds:02d}"

    return {
        "title": title,
        "author": info.get("uploader") or info.get("channel"),
        "thumbnail": info.get("thumbnail"),
        "duration": duration_label,
        "downloadUrl": f"/download?{urlencode({'url': source_url})}",
    }


@app.get("/")
def index() -> str:
    return render_template("index.html")


@app.post("/api/fetch")
def fetch_video() -> tuple[Response, int] | Response:
    data = request.get_json(silent=True) or {}
    url = str(data.get("url", "")).strip()

    if not url:
        return jsonify({"error": "Please enter a YouTube video URL."}), 400
    if not is_youtube_url(url):
        return jsonify({"error": "Only direct YouTube video URLs are supported."}), 400

    try:
        info = extract_video_info(url)
    except (DownloadError, ValueError) as exc:
        return jsonify({"error": f"Could not fetch that video: {exc}"}), 422

    return jsonify(video_payload(info, url))


@app.get("/download")
def download_video() -> tuple[Response, int] | Response:
    url = request.args.get("url", "").strip()

    if not url or not is_youtube_url(url):
        return jsonify({"error": "A valid YouTube video URL is required."}), 400

    try:
        info = extract_video_info(url)
    except (DownloadError, ValueError) as exc:
        return jsonify({"error": f"Could not prepare the download: {exc}"}), 422

    media_url = info.get("url")
    if not media_url:
        return jsonify({"error": "No downloadable media URL was found for this video."}), 422

    extension = info.get("ext") or "mp4"
    filename = f"{clean_filename(info.get('title') or 'youtube-video')}.{extension}"

    def stream_media():
        import requests

        with requests.get(media_url, stream=True, timeout=30) as response:
            response.raise_for_status()
            for chunk in response.iter_content(chunk_size=1024 * 256):
                if chunk:
                    yield chunk

    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Content-Type": info.get("http_headers", {}).get("Content-Type", "application/octet-stream"),
    }
    return Response(stream_with_context(stream_media()), headers=headers)


if __name__ == "__main__":
    app.run(debug=True)
