# core/synthesizer.py — Этап 1: аналитическая сводка паттернов
import logging
from pathlib import Path

import requests

from config import settings
from sheets_export import HEADERS, get_sheet

logger = logging.getLogger(__name__)

# Индексы колонок (A=0 .. Y=24)
_IDX = {
    "хук": 11, "боль_триггер": 12, "cta": 13, "озвучка": 14,
    "сценарий_по_секундам": 15, "персонажи": 16, "локация": 17,
    "формат_съёмки": 18, "стиль_субтитров": 19,
    "ключевые_акценты_на_экране": 20, "темп_и_ритм": 21,
    "музыка_и_звук": 22, "просмотры": 4, "views_per_day": 7,
    "engagement_rate": 8, "длительность_сек": 9,
}


def _read_sheet_data(sheet) -> list[dict]:
    """Читает все строки (кроме заголовка), возвращает список словарей по HEADERS."""
    rows = sheet.get_all_values()
    if not rows or len(rows) < 2:
        return []
    header = rows[0]
    out = []
    for row in rows[1:]:
        if not row:
            continue
        d = {}
        for i, key in enumerate(HEADERS):
            d[key] = row[i] if i < len(row) else ""
        out.append(d)
    return out


def _row_to_block(row: dict, idx: int) -> str:
    """Форматирует одну строку таблицы в текст для промпта."""
    parts = [f"--- Ролик {idx} ---"]
    for key in ["хук", "боль_триггер", "cta", "озвучка", "сценарий_по_секундам",
                "персонажи", "локация", "формат_съёмки", "стиль_субтитров",
                "ключевые_акценты_на_экране", "темп_и_ритм", "музыка_и_звук",
                "просмотры", "views_per_day", "engagement_rate", "длительность_сек"]:
        val = row.get(key, "")
        if val:
            parts.append(f"{key}: {val}")
    return "\n".join(parts)


def _call_gemini(prompt: str) -> str:
    """Вызов Gemini через Kie.ai (если ключ есть) или Google."""
    if settings.kie_api_key and settings.kie_api_key.strip():
        url = "https://api.kie.ai/gemini-2.5-pro/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.kie_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        }
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=300)
            r.raise_for_status()
            data = r.json()
            content = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
            return content.strip()
        except Exception as e:
            logger.exception("Kie Gemini error: %s", e)
            return ""
    # Fallback: Google Gemini (нужен google-genai)
    try:
        from google import genai
        client = genai.Client(api_key=settings.gemini_api_key)
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
        )
        return (response.text or "").strip()
    except Exception as e:
        logger.exception("Google Gemini error: %s", e)
        return ""


def generate_synthesis(
    spreadsheet_id: str | None = None,
    sheet_name: str | None = None,
    ключевые_слова: str = "",
) -> str:
    """
    Читает данные из Google Sheets, формирует промпт и возвращает аналитическую сводку.
    spreadsheet_id/sheet_name не используются — берётся лист из config (GOOGLE_SHEET_ID).
    """
    sheet = get_sheet()
    rows_data = _read_sheet_data(sheet)
    if not rows_data:
        return "В таблице нет данных. Сначала запустите поиск и анализ Shorts."

    prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "synthesize_patterns.txt"
    prompt_template = prompt_path.read_text(encoding="utf-8")

    data_blocks = "\n\n".join(_row_to_block(row, i + 1) for i, row in enumerate(rows_data))
    n = len(rows_data)
    keywords = ключевые_слова or "товарная тематика"

    prompt = prompt_template.format(
        n=n,
        ключевые_слова=keywords,
        данные_всех_роликов=data_blocks,
    )
    return _call_gemini(prompt)


EXTRACT_FORMATS_PROMPT = """Из следующей аналитической сводки извлеки список рекомендованных форматов (раздел "Рекомендуемые форматы" / "6. РЕКОМЕНДУЕМЫЕ ФОРМАТЫ").
Верни ТОЛЬКО JSON-массив строк — названия форматов, по одному элементу на формат. Без пояснений и без обёртки в markdown.
Пример: ["товар в действии", "распаковка", "до/после"]

Сводка:
{synthesis}
"""


def extract_formats_from_synthesis(synthesis_text: str) -> list[str]:
    """Извлекает список названий форматов из раздела «Рекомендуемые форматы» сводки."""
    if not (synthesis_text or "").strip():
        return ["товар в действии", "распаковка", "до/после", "ASMR-обзор", "лайфстайл-сцена"]
    import json
    import re
    prompt = EXTRACT_FORMATS_PROMPT.format(synthesis=synthesis_text)
    response = _call_gemini(prompt)
    if not response:
        return ["товар в действии", "распаковка", "до/после"]
    response = response.strip()
    # Убрать обёртку ```json ... ```
    m = re.search(r"\[[\s\S]*?\]", response)
    if m:
        try:
            arr = json.loads(m.group(0))
            if isinstance(arr, list) and all(isinstance(x, str) for x in arr):
                return [x.strip() for x in arr if x.strip()]
        except json.JSONDecodeError:
            pass
    return ["товар в действии", "распаковка", "до/после"]
