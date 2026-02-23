# core/kie_ai_client.py — Этап 5: отправка на генерацию видео в Kie AI (Sora)
import json
import logging
from typing import Any

import requests

from config import settings

logger = logging.getLogger(__name__)

CREATE_URL = "/api/v1/jobs/createTask"
RECORD_URL = "/api/v1/jobs/recordInfo"
MODEL = "sora-2-pro-text-to-video"


def generate_video(sora_prompt: str) -> dict:
    """
    Отправляет запрос на генерацию видео в Kie AI (Sora 2 Pro).

    Параметры:
    - sora_prompt: полный режиссёрский промпт (визуал + озвучка + звук —
      всё включено в одном тексте, 300-500 слов).

    Возвращает:
    - dict: video_id (taskId), status ("processing" | "completed" | "failed"),
      video_url (если status completed).
    """
    base = (settings.kie_ai_base_url or "https://api.kie.ai").rstrip("/")
    url = base + CREATE_URL
    headers = {
        "Authorization": f"Bearer {settings.kie_ai_api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": MODEL,
        "input": {
            "prompt": sora_prompt,
            "aspect_ratio": "portrait",
            "n_frames": "15",
            "size": "high",
            "remove_watermark": True,
            "upload_method": "s3",
        },
    }
    try:
        r = requests.post(url, headers=headers, json=body, timeout=60)
        r.raise_for_status()
        data = r.json()
        if data.get("code") != 200:
            return {
                "video_id": "",
                "status": "failed",
                "video_url": "",
                "error": data.get("msg", "Unknown error"),
            }
        task_id = (data.get("data") or {}).get("taskId", "")
        if not task_id:
            return {"video_id": "", "status": "failed", "video_url": "", "error": "No taskId"}
        return {
            "video_id": task_id,
            "status": "processing",
            "video_url": "",
        }
    except requests.RequestException as e:
        logger.exception("Kie AI createTask error: %s", e)
        return {
            "video_id": "",
            "status": "failed",
            "video_url": "",
            "error": str(e),
        }


def check_video_status(video_id: str) -> dict:
    """
    Проверяет статус генерации по taskId.
    Возвращает: status ("processing" | "completed" | "failed"), video_url при completed.
    """
    base = (settings.kie_ai_base_url or "https://api.kie.ai").rstrip("/")
    url = base + RECORD_URL
    headers = {"Authorization": f"Bearer {settings.kie_ai_api_key}"}
    try:
        r = requests.get(url, params={"taskId": video_id}, headers=headers, timeout=30)
        r.raise_for_status()
        data = r.json()
        if data.get("code") != 200:
            return {
                "status": "failed",
                "video_url": "",
                "error": data.get("msg", "Unknown error"),
            }
        d = data.get("data") or {}
        state = d.get("state", "")
        if state == "success":
            try:
                result_json = d.get("resultJson") or "{}"
                parsed = json.loads(result_json) if isinstance(result_json, str) else result_json
                urls = parsed.get("resultUrls") or []
                video_url = urls[0] if urls else ""
            except Exception:
                video_url = ""
            return {"status": "completed", "video_url": video_url}
        if state == "fail":
            return {
                "status": "failed",
                "video_url": "",
                "error": d.get("failMsg") or d.get("failCode") or "Generation failed",
            }
        return {"status": "processing", "video_url": ""}
    except requests.RequestException as e:
        logger.exception("Kie AI recordInfo error: %s", e)
        return {"status": "failed", "video_url": "", "error": str(e)}
