# core/script_generator.py — Этап 3: генерация сценария (3 блока + озвучка из промпта)
import logging
import re
from pathlib import Path

import requests

from config import settings

logger = logging.getLogger(__name__)


def _call_gemini(prompt: str) -> str:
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


def build_brief_text(brief: dict) -> str:
    """Собирает текст брифа для подстановки в промпт генерации сценария."""
    lines = [
        f"Тема / продукт / идея: {brief.get('topic', '')}",
        f"Формат: {brief.get('format', '')}",
        f"Тональность: {brief.get('tone', '')}",
    ]
    if brief.get("key_message"):
        lines.append(f"Ключевой месседж / УТП: {brief['key_message']}")
    else:
        lines.append(
            "Ключевой месседж: не указан — определи "
            "самостоятельно на основе темы и паттернов из сводки"
        )
    if brief.get("target_audience"):
        lines.append(f"Целевая аудитория: {brief['target_audience']}")
    else:
        lines.append(
            "Целевая аудитория: не указана — определи "
            "самостоятельно исходя из темы и паттернов из сводки"
        )
    if brief.get("additional_context"):
        lines.append(f"Дополнительный контекст: {brief['additional_context']}")
    return "\n".join(lines)


def extract_voiceover_from_sora_prompt(sora_prompt: str) -> str:
    """
    Извлекает текст из секции Dialogue / Voiceover промпта Sora.
    Ищет блок между 'Dialogue / Voiceover:' (или 'Dialogue:',
    'Voiceover:') и следующей секцией ('Background Sound:').
    Из найденного блока извлекает только текст в кавычках.
    """
    pattern = r"(?:Dialogue\s*/?\s*Voiceover|Dialogue|Voiceover)\s*:\s*\n(.*?)(?=\n(?:Background Sound|$))"
    match = re.search(pattern, sora_prompt, re.DOTALL | re.IGNORECASE)
    if not match:
        return ""
    block = match.group(1)
    quotes = re.findall(r'"([^"]+)"', block)
    return " ".join(quotes).strip()


def parse_script_response(response_text: str) -> dict:
    """Разделяет ответ LLM на 3 блока по маркерам, озвучку извлекает из промпта Sora."""
    sections = {}
    markers = ["===СЦЕНАРИЙ===", "===ПРОМПТ_ДЛЯ_SORA===", "===СУБТИТРЫ==="]
    keys = ["scenario", "sora_prompt", "subtitles"]

    for i, marker in enumerate(markers):
        start = response_text.find(marker)
        if start == -1:
            sections[keys[i]] = ""
            continue
        start += len(marker)
        end = len(response_text)
        for next_marker in markers[i + 1 :]:
            next_start = response_text.find(next_marker)
            if next_start != -1:
                end = next_start
                break
        sections[keys[i]] = response_text[start:end].strip()

    sections["voiceover"] = extract_voiceover_from_sora_prompt(sections.get("sora_prompt", ""))
    return sections


def generate_script(synthesis: str, brief: dict) -> dict:
    """
    Генерирует сценарий по сводке и брифу. Возвращает словарь:
    scenario, sora_prompt, voiceover, subtitles (озвучка извлекается из промпта Sora).
    """
    prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "generate_script.txt"
    template = prompt_path.read_text(encoding="utf-8")
    brief_text = build_brief_text(brief)
    format_name = brief.get("format", "")
    prompt = template.format(synthesis=synthesis, brief_text=brief_text, format=format_name)
    response = _call_gemini(prompt)
    if not response:
        return {
            "scenario": "",
            "sora_prompt": "",
            "voiceover": "",
            "subtitles": "",
        }
    return parse_script_response(response)


def update_prompt_and_subtitles_from_edits(scenario: str, voiceover: str) -> dict:
    """
    По отредактированным сценарию и озвучке перегенерирует промпт Sora и субтитры.
    Возвращает словарь: sora_prompt, subtitles. Озвучку не перегенерируем — используем переданную.
    """
    prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "update_prompt_from_edits.txt"
    template = prompt_path.read_text(encoding="utf-8")
    prompt = template.format(scenario=scenario, voiceover=voiceover)
    response = _call_gemini(prompt)
    if not response:
        return {"sora_prompt": "", "subtitles": ""}
    markers = ["===ПРОМПТ_ДЛЯ_SORA===", "===СУБТИТРЫ==="]
    keys = ["sora_prompt", "subtitles"]
    out = {}
    for i, marker in enumerate(markers):
        start = response.find(marker)
        if start == -1:
            out[keys[i]] = ""
            continue
        start += len(marker)
        end = len(response)
        if i + 1 < len(markers):
            next_start = response.find(markers[i + 1])
            if next_start != -1:
                end = next_start
        out[keys[i]] = response[start:end].strip()
    return out
