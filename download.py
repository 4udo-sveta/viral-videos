# download.py — скачивание видео через yt-dlp для последующего анализа
import logging
from pathlib import Path

import yt_dlp

from config import settings

logger = logging.getLogger(__name__)


def download_video(video_id: str) -> Path | None:
    """
    Скачивает Short по video_id в downloads_dir.
    Возвращает путь к файлу .mp4 или None при ошибке.
    """
    url = f"https://www.youtube.com/shorts/{video_id}"
    out_dir = settings.downloads_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_template = str(out_dir / f"{video_id}.%(ext)s")

    ydl_opts = {
        "format": "best[ext=mp4][height<=720]/best[ext=mp4]/best[height<=720]/best",
        "outtmpl": out_template,
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        # Ищем скачанный файл
        for p in out_dir.glob(f"{video_id}.*"):
            if p.suffix in (".mp4", ".webm", ".mkv"):
                return p
        logger.warning("Download completed but no video file found for %s", video_id)
        return None
    except Exception as e:
        logger.exception("yt-dlp error for %s: %s", video_id, e)
        return None
