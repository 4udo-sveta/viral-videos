# core/zapcap_client.py — Этап 5: наложение субтитров через Zapcap API (zapcap.ai)
import logging

import requests

from config import settings

logger = logging.getLogger(__name__)

BASE_PATH = ""
VIDEOS_URL_PATH = "/videos"
VIDEOS_URL_UPLOAD = "/videos/url"
TEMPLATES_PATH = "/templates"
TASK_PATH = "/videos/{video_id}/task"
TASK_STATUS_PATH = "/videos/{video_id}/task/{task_id}"


def _headers() -> dict:
    return {"x-api-key": (settings.zapcap_api_key or "").strip(), "Content-Type": "application/json"}


def _get_template_id() -> str:
    """Возвращает template_id из настроек или первый доступный из API."""
    tid = (settings.zapcap_template_id or "").strip()
    if tid:
        return tid
    base = (settings.zapcap_base_url or "https://api.zapcap.ai").rstrip("/")
    try:
        r = requests.get(base + TEMPLATES_PATH, headers=_headers(), timeout=15)
        r.raise_for_status()
        data = r.json()
        templates = data if isinstance(data, list) else data.get("templates", data.get("data", []))
        if templates and isinstance(templates, list):
            first = templates[0]
            return first.get("id") or first.get("templateId") or ""
    except Exception as e:
        logger.warning("Zapcap get templates: %s", e)
    return ""


def add_subtitles(video_url: str, subtitles_text: str = "") -> dict:
    """
    Загружает видео по URL в Zapcap и создаёт задачу на транскрипцию и наложение субтитров.
    Zapcap сам распознаёт речь в видео и накладывает субтитры по выбранному шаблону.
    Параметр subtitles_text не передаётся в API (Zapcap генерирует субтитры из аудио).

    Параметры:
    - video_url: URL готового видео (например из Kie AI).
    - subtitles_text: не используется в Zapcap API (оставлен для совместимости с интерфейсом).

    Возвращает:
    - dict: video_id, task_id, status ("processing" | "completed" | "failed"), result_url при completed.
    """
    api_key = (settings.zapcap_api_key or "").strip()
    if not api_key:
        return {
            "video_id": "",
            "task_id": "",
            "status": "failed",
            "result_url": "",
            "error": "ZAPCAP_API_KEY не задан. Получите ключ в https://platform.zapcap.ai/dashboard/api-key",
        }
    base = (settings.zapcap_base_url or "https://api.zapcap.ai").rstrip("/")

    # 1) Upload by URL
    try:
        r = requests.post(
            base + VIDEOS_URL_UPLOAD,
            headers=_headers(),
            json={"url": video_url},
            timeout=60,
        )
        r.raise_for_status()
        upload_data = r.json()
        video_id = upload_data.get("id") or upload_data.get("videoId", "")
        if not video_id:
            return {
                "video_id": "",
                "task_id": "",
                "status": "failed",
                "result_url": "",
                "error": "Zapcap не вернул id видео",
            }
    except requests.RequestException as e:
        logger.exception("Zapcap upload by URL: %s", e)
        return {
            "video_id": "",
            "task_id": "",
            "status": "failed",
            "result_url": "",
            "error": str(e),
        }

    # 2) Get template
    template_id = _get_template_id()
    if not template_id:
        return {
            "video_id": video_id,
            "task_id": "",
            "status": "failed",
            "result_url": "",
            "error": "Не удалось получить template_id. Задайте ZAPCAP_TEMPLATE_ID в .env или проверьте API.",
        }

    # 3) Create task
    try:
        r = requests.post(
            base + TASK_PATH.format(video_id=video_id),
            headers=_headers(),
            json={
                "templateId": template_id,
                "autoApprove": True,
                "language": "ru",
            },
            timeout=30,
        )
        r.raise_for_status()
        task_data = r.json()
        task_id = task_data.get("taskId") or task_data.get("task_id", "")
        if not task_id:
            return {
                "video_id": video_id,
                "task_id": "",
                "status": "failed",
                "result_url": "",
                "error": "Zapcap не вернул taskId",
            }
        return {
            "video_id": video_id,
            "task_id": task_id,
            "status": "processing",
            "result_url": "",
        }
    except requests.RequestException as e:
        logger.exception("Zapcap create task: %s", e)
        return {
            "video_id": video_id,
            "task_id": "",
            "status": "failed",
            "result_url": "",
            "error": str(e),
        }


def check_subtitles_status(video_id: str, task_id: str) -> dict:
    """
    Проверяет статус задачи наложения субтитров в Zapcap.
    Возвращает: status ("processing" | "completed" | "failed"), result_url при completed.
    """
    api_key = (settings.zapcap_api_key or "").strip()
    if not api_key or not video_id or not task_id:
        return {"status": "failed", "result_url": "", "error": "Нет video_id, task_id или API ключа"}
    base = (settings.zapcap_base_url or "https://api.zapcap.ai").rstrip("/")
    url = base + TASK_STATUS_PATH.format(video_id=video_id, task_id=task_id)
    try:
        r = requests.get(url, headers=_headers(), timeout=30)
        r.raise_for_status()
        data = r.json()
        status = (data.get("status") or "").lower()
        result_url = data.get("downloadUrl") or data.get("download_url") or data.get("result_url", "")

        if status == "completed":
            return {"status": "completed", "result_url": result_url}
        if status == "failed":
            return {"status": "failed", "result_url": "", "error": data.get("message") or data.get("error", "Failed")}
        return {"status": "processing", "result_url": ""}
    except requests.RequestException as e:
        logger.exception("Zapcap task status: %s", e)
        return {"status": "failed", "result_url": "", "error": str(e)}
