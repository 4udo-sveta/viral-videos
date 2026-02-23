# core/pipeline.py — поиск Shorts → скачивание → анализ → запись в таблицу (для CLI и веб-интерфейса)
import logging
import time

from config import settings
from download import download_video
from sheets_export import build_row, clear_daily, write_results
from video_analysis import analyze_video_file
from youtube_search import get_top_shorts_by_views

logger = logging.getLogger(__name__)


def run_search(
    query: str,
    top_n: int | None = None,
    clear_first: bool = False,
) -> dict:
    """
    Запускает пайплайн: поиск Shorts → скачивание → анализ → запись в Google Таблицу.

    Возвращает: {"success": bool, "message": str, "rows_count": int | None}
    """
    query = (query or "").strip()
    if not query:
        return {"success": False, "message": "Укажи поисковый запрос.", "rows_count": None}

    if not (settings.youtube_api_key and settings.youtube_api_key.strip()):
        return {
            "success": False,
            "message": "YOUTUBE_API_KEY не задан в .env. Создай API Key в Google Cloud.",
            "rows_count": None,
        }
    if not (settings.kie_api_key or settings.kie_api_key.strip()) and not (
        settings.gemini_api_key and settings.gemini_api_key.strip()
    ):
        return {
            "success": False,
            "message": "Нужен KIE_API_KEY (Kie.ai) или GEMINI_API_KEY в .env для анализа видео.",
            "rows_count": None,
        }
    if not (settings.google_sheet_id and settings.google_sheet_id.strip()):
        return {"success": False, "message": "GOOGLE_SHEET_ID не задан в .env.", "rows_count": None}

    top_n = top_n or settings.top_n
    settings.downloads_dir.mkdir(parents=True, exist_ok=True)

    try:
        if clear_first:
            clear_daily()

        logger.info("Поиск Shorts по запросу: %s, топ %s по просмотрам", query, top_n)
        videos = get_top_shorts_by_views(query, top_n=top_n)
        if not videos:
            return {"success": True, "message": "По запросу ничего не найдено.", "rows_count": 0}

        logger.info("Найдено %s роликов, начинаю скачивание и анализ", len(videos))
        rows = []

        for i, meta in enumerate(videos, 1):
            if i > 1:
                time.sleep(10)
            video_id = meta["video_id"]
            logger.info("[%s/%s] %s", i, len(videos), video_id)

            path = download_video(video_id)
            if not path:
                rows.append(build_row(meta, None))
                continue

            try:
                analysis = analyze_video_file(path)
                rows.append(build_row(meta, analysis))
            finally:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass

        write_results(rows)
        logger.info("Готово. Записано %s строк в таблицу.", len(rows))
        return {"success": True, "message": f"Записано {len(rows)} строк в таблицу.", "rows_count": len(rows)}

    except Exception as e:
        logger.exception("Ошибка пайплайна: %s", e)
        return {"success": False, "message": str(e), "rows_count": None}
