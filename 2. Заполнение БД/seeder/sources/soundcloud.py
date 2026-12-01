from __future__ import annotations

import json
import logging
import re
import shlex
from urllib.parse import quote_plus, urljoin

import requests

from ..config import USER_AGENT
from ..models import RemixDraft
from ..normalize import dedupe_drafts, make_draft

log = logging.getLogger(__name__)

SEARCH_PAGE = "https://soundcloud.com/search?q={query}"
API_SEARCH = "https://api-v2.soundcloud.com/search/tracks"
CLIENT_ID_RE = re.compile(r'client_id\s*[:=]\s*["\']([A-Za-z0-9]{32})["\']')
SCRIPT_SRC_RE = re.compile(r'<script[^>]+src="([^"]+)"')
HYDRATION_RE = re.compile(
    r'<script[^>]*id="__sc_hydration"[^>]*>(.*?)</script>', re.DOTALL
)

DEFAULT_QUERIES = ("gachi remix", "гачи ремикс")


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.8,ru;q=0.6",
        }
    )
    return session


def _find_client_id(session: requests.Session, query: str, html: str) -> str | None:
    match = CLIENT_ID_RE.search(html)
    if match:
        return match.group(1)

    hydration = HYDRATION_RE.search(html)
    if hydration:
        try:
            payload = json.loads(hydration.group(1))
            match = CLIENT_ID_RE.search(json.dumps(payload))
            if match:
                return match.group(1)
        except (ValueError, TypeError):
            pass

    script_urls = SCRIPT_SRC_RE.findall(html)
    for src in script_urls[:20]:
        if not src:
            continue
        if src.startswith("//"):
            src = f"https:{src}"
        elif not src.startswith("http"):
            src = urljoin("https://soundcloud.com", src)
        if "sndcdn.com" not in src and "soundcloud.com" not in src:
            continue
        try:
            js = session.get(src, timeout=15).text
        except requests.RequestException:
            continue
        match = CLIENT_ID_RE.search(js)
        if match:
            return match.group(1)

    log.warning("SoundCloud: не удалось найти client_id для %r", query)
    return None


def _collect_query(
    session: requests.Session,
    query: str,
    client_id: str,
    limit: int,
) -> list[RemixDraft]:
    params = {
        "q": query,
        "client_id": client_id,
        "limit": min(limit, 200),
        "offset": 0,
        "linked_partitioning": 1,
        "app_locale": "en",
    }
    try:
        response = session.get(API_SEARCH, params=params, timeout=20)
        response.raise_for_status()
    except requests.RequestException as exc:
        log.warning("SoundCloud API ошибка (%s): %s", query, exc)
        return []

    drafts: list[RemixDraft] = []
    try:
        payload = response.json()
    except ValueError:
        log.warning("SoundCloud вернул не JSON для %r", query)
        return []

    for track in payload.get("collection") or []:
        if not isinstance(track, dict):
            continue
        title = track.get("title") or ""
        user = track.get("user") or {}
        uploader = user.get("username") or user.get("permalink") or "SoundCloud uploader"
        url = track.get("permalink_url")
        tags = []
        if track.get("genre"):
            tags.append(str(track["genre"]))
        if track.get("tag_list"):
            try:
                tags.extend(shlex.split(str(track["tag_list"])))
            except ValueError:
                tags.extend(str(track["tag_list"]).split())
        draft = make_draft(title, uploader, "soundcloud", url, tags=tags)
        if draft:
            drafts.append(draft)
    return drafts


def collect(limit: int, queries: tuple[str, ...] = DEFAULT_QUERIES) -> list[RemixDraft]:
    if limit <= 0:
        return []

    session = _session()
    drafts: list[RemixDraft] = []
    for query in queries:
        page_url = SEARCH_PAGE.format(query=quote_plus(query))
        try:
            page = session.get(page_url, timeout=20)
            page.raise_for_status()
        except requests.RequestException as exc:
            log.warning("SoundCloud недоступен (%s): %s", query, exc)
            continue

        client_id = _find_client_id(session, query, page.text)
        if not client_id:
            continue
        drafts.extend(_collect_query(session, query, client_id, limit - len(drafts)))
        if len(drafts) >= limit:
            break

    return dedupe_drafts(drafts)[:limit]
