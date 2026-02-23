# kie_client.py — загрузка файла в Kie.ai и вызов Gemini 2.5 Pro (chat completions)
import json
import logging
from pathlib import Path
from typing import Any

import requests

from config import settings

logger = logging.getLogger(__name__)

KIE_UPLOAD_URL = "https://kieai.redpandaai.co/api/file-stream-upload"
KIE_CHAT_URL = "https://api.kie.ai/gemini-2.5-pro/v1/chat/completions"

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
      "визуал": "Что показано в кадре: действия, объекты, движение камеры",
      "аудио": "Что звучит: речь (точный текст), музыка, звуковые эффекты",
      "текст_на_экране": "Точный текст субтитров/надписей на экране. Если нет — пустая строка"
    }
  ],

  "персонажи": "Для каждого человека в кадре указать: пол, примерный возраст, стиль внешности/одежды, роль в кадре (показывает товар / говорит в камеру / распаковывает / использует продукт / модель и т.д.). Если людей нет — описать что в кадре вместо них",

  "локация": "Тип помещения или место, стиль интерьера/обстановки, тип освещения (естественное/студийное/кольцевое), ключевые визуальные детали фона",

  "формат_съёмки": "Ровно одно из: talking_head | интервью_диалог | скринкаст | распаковка | обзор_товара | лайфстайл | AI_генерация | мемы_нарезка | закадровый_голос_с_broll | другое",

  "стиль_субтитров": "Как оформлены субтитры/текст на экране: размер, положение, анимация (пословная/построчная/статичная), цвет, есть ли выделение ключевых слов. Если субтитров нет — 'без субтитров'",

  "ключевые_акценты_на_экране": "Только те слова, фразы или цифры, которые визуально выделены крупнее или ярче остальных (заголовки, цены, цифры, шок-фразы). Через запятую. Если нет — пустая строка",

  "темп_и_ритм": "Примерная частота смены кадров (каждые N секунд), скорость речи (медленная/средняя/быстрая), общий темп монтажа (спокойный/средний/динамичный)",

  "музыка_и_звук": "Есть ли фоновая музыка и её настроение (энергичная/спокойная/тревожная/мотивационная), есть ли звуковые эффекты (swoosh, ding, bass drop и т.д.). Если нет музыки — 'без музыки'"
}

ВАЖНО: Заполни все поля без исключения. Для каждого поля укажи конкретику по видео; если чего-то нет — явно напиши «нет», «без озвучки», «отсутствует» и т.п., но не оставляй пустым."""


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


def _upload_file(file_path: Path) -> str | None:
    """Загружает файл в Kie.ai, возвращает URL файла или None."""
    headers = {"Authorization": f"Bearer {settings.kie_api_key}"}
    with open(file_path, "rb") as f:
        files = {"file": (file_path.name, f)}
        data = {"uploadPath": "videos", "fileName": file_path.name}
        try:
            r = requests.post(
                KIE_UPLOAD_URL,
                headers=headers,
                files=files,
                data=data,
                timeout=120,
            )
            r.raise_for_status()
            out = r.json()
            data = out.get("data") or {}
            file_url = data.get("fileUrl") or data.get("downloadUrl")
            if not out.get("success") or not file_url:
                logger.warning("Kie upload response: %s", out)
                return None
            return file_url
        except requests.RequestException as e:
            logger.exception("Kie file upload error: %s", e)
            return None


def analyze_video_via_kie(file_path: Path) -> dict[str, Any] | None:
    """
    Загружает видео в Kie.ai и вызывает Gemini 2.5 Pro.
    Возвращает dict с ключами для build_row (русские названия полей).
    """
    file_url = _upload_file(file_path)
    if not file_url:
        return None

    headers = {
        "Authorization": f"Bearer {settings.kie_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": file_url}},
                    {"type": "text", "text": PROMPT_RU},
                ],
            }
        ],
        "stream": False,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "video_analysis",
                "strict": False,
                "schema": {
                    "type": "object",
                    "properties": {
                        "хук": {"type": "string"},
                        "боль_триггер": {"type": "string"},
                        "cta": {"type": "string"},
                        "озвучка": {"type": "string"},
                        "сценарий_по_секундам": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "таймкод": {"type": "string"},
                                    "тип_блока": {"type": "string"},
                                    "визуал": {"type": "string"},
                                    "аудио": {"type": "string"},
                                    "текст_на_экране": {"type": "string"},
                                },
                                "required": ["таймкод", "тип_блока", "визуал", "аудио", "текст_на_экране"],
                                "additionalProperties": False,
                            },
                        },
                        "персонажи": {"type": "string"},
                        "локация": {"type": "string"},
                        "формат_съёмки": {"type": "string"},
                        "стиль_субтитров": {"type": "string"},
                        "ключевые_акценты_на_экране": {"type": "string"},
                        "темп_и_ритм": {"type": "string"},
                        "музыка_и_звук": {"type": "string"},
                    },
                    "required": [
                        "хук", "боль_триггер", "cta", "озвучка", "сценарий_по_секундам",
                        "персонажи", "локация", "формат_съёмки", "стиль_субтитров",
                        "ключевые_акценты_на_экране", "темп_и_ритм", "музыка_и_звук",
                    ],
                    "additionalProperties": False,
                },
            },
        },
    }

    try:
        r = requests.post(KIE_CHAT_URL, headers=headers, json=payload, timeout=180)
        r.raise_for_status()
        data = r.json()
    except requests.RequestException as e:
        logger.exception("Kie chat completions error: %s", e)
        return None

    choices = data.get("choices") or []
    if not choices:
        logger.warning("Kie response has no choices: %s", data)
        return None
    raw_content = (choices[0].get("message") or {}).get("content")
    # API может вернуть content как строку или как массив частей [{ "type": "text", "text": "..." }]
    if isinstance(raw_content, list):
        content = ""
        for part in raw_content:
            if isinstance(part, dict) and part.get("type") == "text" and "text" in part:
                content = part["text"] or ""
                break
    else:
        content = raw_content or ""

    if not content:
        logger.warning("Kie response: пустой content. message=%s", choices[0].get("message"))
        return _empty_analysis()

    try:
        parsed = json.loads(content) if isinstance(content, str) else content
        if not isinstance(parsed, dict):
            logger.warning("Kie response: content не объект, тип %s", type(parsed))
            return _empty_analysis()

        blocks = parsed.get("сценарий_по_секундам") or []
        scenario_text = _format_scenario_blocks(blocks)
        out = {
            "хук": _str(parsed.get("хук")),
            "боль_триггер": _str(parsed.get("боль_триггер")),
            "cta": _str(parsed.get("cta")),
            "озвучка": _str(parsed.get("озвучка")),
            "сценарий_по_секундам": scenario_text,
            "персонажи": _str(parsed.get("персонажи")),
            "локация": _str(parsed.get("локация")),
            "формат_съёмки": _str(parsed.get("формат_съёмки")),
            "стиль_субтитров": _str(parsed.get("стиль_субтитров")),
            "ключевые_акценты_на_экране": _str(parsed.get("ключевые_акценты_на_экране")),
            "темп_и_ритм": _str(parsed.get("темп_и_ритм")),
            "музыка_и_звук": _str(parsed.get("музыка_и_звук")),
        }
        empty_count = sum(1 for v in out.values() if not (v and str(v).strip()))
        if empty_count > 5:
            logger.warning("Kie вернул много пустых полей (%s из 11). Проверь промпт и поддержку видео. content_len=%s", empty_count, len(content))
        return out
    except json.JSONDecodeError as e:
        logger.warning("Kie response not valid JSON: %s\nRaw: %s", e, content[:500])
        return _empty_analysis()


def _str(v: Any) -> str:
    """Приводит значение к строке, None и пустое — в ''."""
    if v is None:
        return ""
    s = str(v).strip()
    return s if s else ""


def _empty_analysis() -> dict[str, Any]:
    return {
        "хук": "",
        "боль_триггер": "",
        "cta": "",
        "озвучка": "",
        "сценарий_по_секундам": "",
        "персонажи": "",
        "локация": "",
        "формат_съёмки": "",
        "стиль_субтитров": "",
        "ключевые_акценты_на_экране": "",
        "темп_и_ритм": "",
        "музыка_и_звук": "",
    }
