# sheets_export.py — запись в Google Sheets и очистка таблицы
import logging
from typing import Any

import gspread
from google.oauth2.service_account import Credentials

from config import settings

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.readonly",
]

# Заголовки таблицы (первая строка) — порядок A–Y
HEADERS = [
    "video_id", "ссылка", "название", "канал", "просмотры",
    "likes", "comments_count", "views_per_day", "engagement_rate",
    "длительность_сек", "опубликовано", "хук", "боль_триггер",
    "cta", "озвучка", "сценарий_по_секундам", "персонажи",
    "локация", "формат_съёмки", "стиль_субтитров",
    "ключевые_акценты_на_экране", "темп_и_ритм",
    "музыка_и_звук", "описание", "теги",
]


def _get_client() -> gspread.Client:
    creds = Credentials.from_service_account_file(
        settings.google_sheets_credentials_path,
        scopes=SCOPES,
    )
    return gspread.authorize(creds)


def get_sheet():
    """Открывает первый лист таблицы по ID."""
    gc = _get_client()
    sh = gc.open_by_key(settings.google_sheet_id)
    return sh.sheet1


def append_row(sheet: gspread.Worksheet, row: list[Any]) -> None:
    """Добавляет одну строку в конец."""
    sheet.append_row(row, value_input_option="USER_ENTERED")


def ensure_headers(sheet: gspread.Worksheet) -> None:
    """Проверяет, что первая строка — полный список заголовков; дополняет при необходимости."""
    try:
        first = sheet.row_values(1)
    except Exception:
        first = []
    if not first or first[0] != HEADERS[0]:
        sheet.insert_row(HEADERS, 1)
        return
    # Уже есть заголовки — если колонок меньше чем нужно, дописываем названия
    if len(first) < len(HEADERS):
        n = len(HEADERS)
        col_end = "Y" if n >= 25 else chr(ord("A") + n - 1)
        sheet.update(f"A1:{col_end}1", [HEADERS], value_input_option="USER_ENTERED")
        logger.info("Дополнены заголовки столбцов до %s", len(HEADERS))


def _cell(s: str, limit: int = 50000) -> str:
    return (s or "")[:limit]


def build_row(meta: dict[str, Any], analysis: dict[str, Any] | None) -> list[Any]:
    """Собирает строку для таблицы в порядке колонок A–Y."""
    link = f"https://www.youtube.com/shorts/{meta.get('video_id', '')}"
    tags_str = ", ".join(meta.get("tags") or [])
    a = analysis or {}
    return [
        meta.get("video_id", ""),                           # A
        link,                                               # B
        meta.get("title", ""),                              # C
        meta.get("channel_title", ""),                      # D
        meta.get("view_count", 0),                          # E
        meta.get("like_count", 0),                          # F
        meta.get("comments_count", 0),                       # G
        meta.get("views_per_day", 0),                       # H
        meta.get("engagement_rate", 0),                     # I
        meta.get("duration_seconds", 0),                    # J
        meta.get("published_at", ""),                        # K
        _cell(a.get("хук", "")),                             # L
        _cell(a.get("боль_триггер", "")),                   # M
        _cell(a.get("cta", "")),                             # N
        _cell(a.get("озвучка", "")),                         # O
        _cell(a.get("сценарий_по_секундам", "")),           # P (форматированный текст)
        _cell(a.get("персонажи", "")),                       # Q
        _cell(a.get("локация", "")),                         # R
        _cell(a.get("формат_съёмки", "")),                  # S
        _cell(a.get("стиль_субтитров", "")),                # T
        _cell(a.get("ключевые_акценты_на_экране", "")),     # U
        _cell(a.get("темп_и_ритм", "")),                    # V
        _cell(a.get("музыка_и_звук", "")),                  # W
        _cell(meta.get("description", "")),                 # X
        _cell(tags_str),                                     # Y
    ]


def clear_sheet(sheet: gspread.Worksheet, keep_headers: bool = True) -> None:
    """Очищает все данные. Если keep_headers=True, первая строка остаётся (заголовки)."""
    try:
        all_rows = sheet.get_all_values()
    except Exception as e:
        logger.warning("clear_sheet get_all_values: %s", e)
        return
    if not all_rows:
        return
    if keep_headers and len(all_rows) > 1:
        sheet.delete_rows(2, len(all_rows))
    elif not keep_headers:
        sheet.clear()


def write_results(rows: list[list[Any]]) -> None:
    """
    Записывает строки в таблицу: создаёт заголовки при необходимости, добавляет данные.
    rows — список строк (каждая строка = список значений по колонкам HEADERS).
    """
    sheet = get_sheet()
    ensure_headers(sheet)
    for row in rows:
        append_row(sheet, row)
    logger.info("Записано %s строк в Google Sheets", len(rows))


def clear_daily() -> None:
    """Очищает таблицу, оставляя только строку заголовков."""
    sheet = get_sheet()
    clear_sheet(sheet, keep_headers=True)
    logger.info("Таблица очищена (заголовки сохранены)")
