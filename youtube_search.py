# youtube_search.py — поиск Shorts, метаданные, топ по просмотрам
import logging
from datetime import datetime, timezone
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import settings

logger = logging.getLogger(__name__)


def _parse_duration(iso_duration: str) -> int:
    """ISO 8601 duration (PT1M30S) -> секунды."""
    if not iso_duration or not iso_duration.startswith("PT"):
        return 0
    total = 0
    s = iso_duration[2:]
    i = 0
    while i < len(s):
        j = i
        while j < len(s) and s[j].isdigit():
            j += 1
        if j == i:
            i += 1
            continue
        num = int(s[i:j])
        if j < len(s):
            unit = s[j]
            if unit == "H":
                total += num * 3600
            elif unit == "M":
                total += num * 60
            elif unit == "S":
                total += num
            j += 1
        i = j
    return total


def search_shorts(query: str, max_results: int = 50) -> list[dict[str, Any]]:
    """
    Поиск Shorts по запросу. YouTube API не даёт строго «только Shorts»,
    но videoDuration=short ограничивает длительность (короткие ролики).
    Возвращает список словарей с id, title, channelId, publishedAt, duration_seconds.
    """
    youtube = build("youtube", "v3", developerKey=settings.youtube_api_key)
    try:
        search_response = youtube.search().list(
            q=query,
            type="video",
            videoDuration="short",
            part="id,snippet",
            maxResults=min(max_results, 50),
            relevanceLanguage="ru",
        ).execute()
    except HttpError as e:
        logger.error("YouTube search error: %s", e)
        return []

    video_ids = [
        item["id"]["videoId"]
        for item in search_response.get("items", [])
        if item["id"].get("videoId")
    ]
    if not video_ids:
        return []

    # Метаданные и статистика для сортировки по просмотрам
    videos_response = youtube.videos().list(
        part="snippet,contentDetails,statistics",
        id=",".join(video_ids),
    ).execute()

    out = []
    for item in videos_response.get("items", []):
        vid = item["id"]
        sn = item.get("snippet", {})
        stat = item.get("statistics", {})
        details = item.get("contentDetails", {})
        duration_seconds = _parse_duration(details.get("duration", ""))

        # Только короткие (до 60 сек) — на всякий случай фильтруем
        if duration_seconds > 65:
            continue

        views = int(stat.get("viewCount", 0))
        likes = int(stat.get("likeCount", 0))
        comments_count = int(stat.get("commentCount", 0))
        published_at = sn.get("publishedAt", "")

        # views_per_day
        try:
            published = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            days_since = max((now - published).days, 1)
            views_per_day = round(views / days_since)
        except Exception:
            views_per_day = 0

        # engagement_rate (%)
        engagement_rate = round((likes + comments_count) / max(views, 1) * 100, 2)

        out.append({
            "video_id": vid,
            "title": sn.get("title", ""),
            "description": sn.get("description", ""),
            "tags": sn.get("tags", []) or [],
            "channel_id": sn.get("channelId", ""),
            "channel_title": sn.get("channelTitle", ""),
            "published_at": published_at,
            "duration_seconds": duration_seconds,
            "view_count": views,
            "like_count": likes,
            "comments_count": comments_count,
            "views_per_day": views_per_day,
            "engagement_rate": engagement_rate,
        })

    # Сортировка по просмотрам по убыванию
    out.sort(key=lambda x: x["view_count"], reverse=True)
    return out


def get_top_shorts_by_views(query: str, top_n: int = 10) -> list[dict[str, Any]]:
    """Поиск Shorts по запросу и возврат топ-N по просмотрам."""
    items = search_shorts(query, max_results=50)
    return items[:top_n]
