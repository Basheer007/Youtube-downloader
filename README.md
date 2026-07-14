# Youtube-downloader

A small Flask web app that lets you paste a direct YouTube video URL, fetches video metadata with `yt-dlp`, and exposes a download button for videos you own or have permission to download.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>, paste a YouTube video URL, click **Fetch**, then click **Download video**.

## Responsible use

Only download videos you own, videos where the rightsholder grants permission, or videos that you are otherwise legally allowed to save. You are responsible for following YouTube's terms and local law.
