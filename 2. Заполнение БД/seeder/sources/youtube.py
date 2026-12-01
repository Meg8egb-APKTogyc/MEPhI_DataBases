from __future__ import annotations

import logging
import math

from ..models import RemixDraft
from ..normalize import dedupe_drafts, make_draft

log = logging.getLogger(__name__)

DEFAULT_QUERIES = ("gachi remix", "гачи ремикс", "gachi version")


def collect(
    limit: int,
    queries: tuple[str, ...] = DEFAULT_QUERIES,
) -> list[RemixDraft]:
    if limit <= 0:
        return []

    try:
        from yt_dlp import YoutubeDL
    except ImportError:
        log.warning("yt-dlp не установлен, YouTube пропущен")
        return []

    per_query = max(1, math.ceil(limit / max(1, len(queries))))
    options = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
        "ignoreerrors": True,
        "socket_timeout": 20,
        "retries": 2,
    }

    drafts: list[RemixDraft] = []
    try:
        with YoutubeDL(options) as ydl:
            for query in queries:
                search = f"ytsearch{per_query}:{query}"
                log.info("YouTube: %s", search)
                try:
                    info = ydl.extract_info(search, download=False)
                except Exception as exc:  # noqa: BLE001 - source must not kill the run
                    log.warning("YouTube поиск не удался (%s): %s", query, exc)
                    continue

                for entry in (info or {}).get("entries") or []:
                    if not entry:
                        continue
                    title = entry.get("title") or ""
                    uploader = (
                        entry.get("uploader")
                        or entry.get("channel")
                        or entry.get("uploader_id")
                        or "YouTube uploader"
                    )
                    video_id = entry.get("id")
                    url = entry.get("webpage_url")
                    if not url and video_id:
                        url = f"https://www.youtube.com/watch?v={video_id}"
                    draft = make_draft(title, uploader, "youtube", url)
                    if draft:
                        drafts.append(draft)
                if len(drafts) >= limit:
                    break
    except Exception as exc:  # noqa: BLE001
        log.warning("YouTube недоступен: %s", exc)

    return dedupe_drafts(drafts)[:limit]
