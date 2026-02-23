# main.py — CLI: поиск Shorts → скачивание → анализ Gemini → Google Sheets
import argparse
import logging
import sys

from core.pipeline import run_search
from sheets_export import clear_daily

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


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
        help="Очистить таблицу перед поиском (или только очистить, если запрос не указан)",
    )
    args = parser.parse_args()

    if args.clear and not (args.query or "").strip():
        clear_daily()
        logger.info("Таблица очищена. Укажи запрос для поиска.")
        return

    if not (args.query or "").strip():
        parser.error("Укажи поисковый запрос или --clear для очистки таблицы")
        return

    result = run_search(args.query.strip(), top_n=args.top, clear_first=args.clear)
    if not result["success"]:
        logger.error(result["message"])
        sys.exit(1)
    logger.info(result["message"])


if __name__ == "__main__":
    main()
