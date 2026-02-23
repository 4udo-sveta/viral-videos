# video_analysis.py — анализ видео через Gemini (Kie.ai или Google)
import json
import logging
import time
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types
from google.genai.errors import ClientError

from config import settings

logger = logging.getLogger(__name__)

RETRY_DELAY_429 = 35
MAX_RETRIES_429 = 2

# Тот же промпт, что и в kie_client (ТЗ п.4)
PROMPT_RU = """Проанализируй этот YouTube Shorts. Верни ТОЛЬКО валидный JSON без обёртки в ```json```. Структура:

{
  "хук": "Что именно происходит в первые 1-3 секунды, почему это цепляет (конкретно: визуал + текст + аудио в эти секунды)",
  "боль_триггер": "Какую боль/желание/страх аудитории эксплуатирует ролик. Что заставляет досмотреть",
  "cta": "Призыв к действию: что именно просят сделать и в какой момент ролика. Если CTA нет — написать 'отсутствует'",
  "озвучка": "Полная дословная транскрипция всей речи в видео (голос за кадром + речь персонажей). Если речи нет — написать 'без озвучки'",
  "сценарий_по_секундам": [
    {
      "таймкод": "0:00-0:03",
      "тип_блока": "hook | problem | solution | proof | cta | transition | другое",
      "визуал": "Что показано в кадре",
      "аудио": "Что звучит: речь, музыка, эффекты",
      "текст_на_экране": "Текст субтитров/надписей. Если нет — пустая строка"
    }
  ],
  "персонажи": "Для каждого человека в кадре: пол, возраст, стиль, роль. Если людей нет — что в кадре",
  "локация": "Тип помещения/место, освещение, детали фона",
  "формат_съёмки": "Ровно одно из: talking_head | интервью_диалог | скринкаст | распаковка | обзор_товара | лайфстайл | AI_генерация | мемы_нарезка | закадровый_голос_с_broll | другое",
  "стиль_субтитров": "Как оформлены субтитры. Если нет — 'без субтитров'",
  "ключевые_акценты_на_экране": "Слова/фразы/цифры, выделенные крупнее или ярче. Через запятую. Если нет — пустая строка",
  "темп_и_ритм": "Частота смены кадров, скорость речи, темп монтажа",
  "музыка_и_звук": "Фоновая музыка и настроение, звуковые эффекты. Если нет — 'без музыки'"
}

ВАЖНО: Заполни все поля без исключения. Для каждого поля укажи конкретику по видео; если чего-то нет — явно напиши «нет», «без озвучки», «отсутствует», но не оставляй пустым."""


def _format_scenario_blocks(blocks: list[dict[str, Any]]) -> str:
    """Преобразует массив блоков сценария в читаемый текст."""
    if not blocks:
        return ""
    parts = []
    for block in blocks:
        if not isinstance(block, dict):
            continue
        parts.append(
            f"{block.get('таймкод', '')} [{block.get('тип_блока', '')}]\n"
            f"Визуал: {block.get('визуал', '')}\n"
            f"Аудио: {block.get('аудио', '')}\n"
            f"Текст на экране: {block.get('текст_на_экране', '')}"
        )
    return "\n\n".join(parts)


def _parse_google_response(text: str) -> dict[str, Any] | None:
    """Парсит ответ Gemini и возвращает dict с ключами для build_row."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        logger.warning("Gemini response not valid JSON: %s\nRaw: %s", e, text[:500])
        return None
    def _str(v: Any) -> str:
        if v is None:
            return ""
        s = str(v).strip()
        return s if s else ""

    blocks = data.get("сценарий_по_секундам") or []
    scenario_text = _format_scenario_blocks(blocks)
    return {
        "хук": _str(data.get("хук")),
        "боль_триггер": _str(data.get("боль_триггер")),
        "cta": _str(data.get("cta")),
        "озвучка": _str(data.get("озвучка")),
        "сценарий_по_секундам": scenario_text,
        "персонажи": _str(data.get("персонажи")),
        "локация": _str(data.get("локация")),
        "формат_съёмки": _str(data.get("формат_съёмки")),
        "стиль_субтитров": _str(data.get("стиль_субтитров")),
        "ключевые_акценты_на_экране": _str(data.get("ключевые_акценты_на_экране")),
        "темп_и_ритм": _str(data.get("темп_и_ритм")),
        "музыка_и_звук": _str(data.get("музыка_и_звук")),
    }


ANALYSIS_KEYS = (
    "хук", "боль_триггер", "cta", "озвучка", "сценарий_по_секундам",
    "персонажи", "локация", "формат_съёмки", "стиль_субтитров",
    "ключевые_акценты_на_экране", "темп_и_ритм", "музыка_и_звук",
)


def _is_mostly_empty(analysis: dict[str, Any]) -> bool:
    """True, если больше половины полей пустые (Kie отдал пустышку или упал)."""
    if not analysis:
        return True
    filled = sum(1 for k in ANALYSIS_KEYS if analysis.get(k) and str(analysis.get(k)).strip())
    return filled < 6


def _analyze_via_gemini(file_path: Path) -> dict[str, Any] | None:
    """Анализ видео через Google Gemini (загрузка файла + generate_content)."""
    if not (settings.gemini_api_key and settings.gemini_api_key.strip()):
        logger.warning("GEMINI_API_KEY не задан, анализ через Gemini невозможен")
        return None
    client = genai.Client(api_key=settings.gemini_api_key)
    try:
        uploaded = client.files.upload(file=str(file_path))
    except Exception as e:
        logger.exception("Gemini file upload error: %s", e)
        return None

    for attempt in range(MAX_RETRIES_429 + 1):
        try:
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=[uploaded, PROMPT_RU],
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    response_mime_type="application/json",
                ),
            )
            break
        except ClientError as e:
            if getattr(e, "args", ()) and e.args[0] == 429:
                if attempt < MAX_RETRIES_429:
                    logger.warning("Gemini 429 (лимит), ждём %s сек, попытка %s/%s", RETRY_DELAY_429, attempt + 1, MAX_RETRIES_429 + 1)
                    time.sleep(RETRY_DELAY_429)
                    continue
            logger.exception("Gemini generate_content error: %s", e)
            return None
        except Exception as e:
            logger.exception("Gemini generate_content error: %s", e)
            return None
    else:
        return None

    text = response.text
    if not text:
        logger.warning("Empty Gemini response for %s", file_path)
        return None
    return _parse_google_response(text)


def analyze_video_file(file_path: Path) -> dict[str, Any] | None:
    """
    Анализ видео: при наличии KIE_API_KEY — через Kie.ai, иначе через Google Gemini.
    Если Kie не ответил или вернул почти пустой результат — автоматически fallback на Google Gemini (если задан GEMINI_API_KEY).
    """
    use_kie = settings.kie_api_key and settings.kie_api_key.strip()
    use_gemini = settings.gemini_api_key and settings.gemini_api_key.strip()

    if use_kie:
        from kie_client import analyze_video_via_kie
        result = analyze_video_via_kie(file_path)
        if result is None or _is_mostly_empty(result):
            if use_gemini:
                logger.info("Kie не вернул результат или почти пустой — пробуем Google Gemini")
                return _analyze_via_gemini(file_path)
            return result
        return result

    return _analyze_via_gemini(file_path)
