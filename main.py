# main.py — пайплайн: поиск Shorts → скачивание → анализ Gemini → Google Sheets
import argparse
import logging
import time
from pathlib import Path

from config import settings
from download import download_video
from sheets_export import build_row, clear_daily, write_results
from video_analysis import analyze_video_file
from youtube_search import get_top_shorts_by_views

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def run_pipeline(query: str, top_n: int | None = None) -> None:
    top_n = top_n or settings.top_n
    logger.info("Поиск Shorts по запросу: %s, топ %s по просмотрам", query, top_n)

    videos = get_top_shorts_by_views(query, top_n=top_n)
    if not videos:
        logger.warning("По запросу ничего не найдено")
        return

    logger.info("Найдено %s роликов, начинаю скачивание и анализ", len(videos))
    rows = []

    for i, meta in enumerate(videos, 1):
        if i > 1:
            time.sleep(10)  # пауза между роликами, чтобы не упираться в лимит Gemini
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


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Поиск YouTube Shorts по запросу, анализ через Gemini, выгрузка в Google Sheets"
    )
    parser.add_argument(
        "query",
        nargs="?",
        default="",
        help="Поисковый запрос (ключевые слова)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=None,
        metavar="N",
        help="Сколько роликов взять в топ по просмотрам (по умолчанию из config)",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Только очистить таблицу (оставить заголовки), затем выйти",
    )
    args = parser.parse_args()

    if args.clear:
        clear_daily()
        return

    if not args.query.strip():
        parser.error("Укажи поисковый запрос или --clear для очистки таблицы")
        return

    if not (settings.youtube_api_key and settings.youtube_api_key.strip()):
        logger.error("YOUTUBE_API_KEY не задан в .env. Создай API Key в Google Cloud (Credentials) и добавь в .env.")
        return
    if not (settings.kie_api_key and settings.kie_api_key.strip()) and not (settings.gemini_api_key and settings.gemini_api_key.strip()):
        logger.error("Нужен KIE_API_KEY (Kie.ai) или GEMINI_API_KEY (Google) в .env для анализа видео.")
        return
    if not (settings.google_sheet_id and settings.google_sheet_id.strip()):
        logger.error("GOOGLE_SHEET_ID не задан в .env. Укажи ID таблицы из URL.")
        return

    settings.downloads_dir.mkdir(parents=True, exist_ok=True)
    run_pipeline(args.query.strip(), top_n=args.top)


if __name__ == "__main__":
    main()
