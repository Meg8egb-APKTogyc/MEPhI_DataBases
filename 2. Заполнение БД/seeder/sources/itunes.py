from __future__ import annotations

import json
import logging
import os
import re
import time
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlencode

import requests

from ..config import USER_AGENT
from ..models import OriginalInfo

log = logging.getLogger(__name__)

BASE_URL = "https://itunes.apple.com/search"
MIN_INTERVAL = float(os.getenv("ITUNES_MIN_INTERVAL", "0.75"))
NON_WORD_RE = re.compile(r"[^0-9a-zа-яё]+")


def _normalized(value: str) -> str:
    return NON_WORD_RE.sub(" ", (value or "").casefold()).strip()


def _similarity(left: str, right: str) -> float:
    left, right = _normalized(left), _normalized(right)
    if not left or not right:
        return 0.0
    score = SequenceMatcher(None, left, right).ratio()
    if left in right or right in left:
        score = max(score, 0.92)
    return score


def _track_score(artist: str, track: str, result: dict) -> float:
    track_score = _similarity(track, str(result.get("trackName") or ""))
    if not artist:
        return track_score
    artist_score = _similarity(artist, str(result.get("artistName") or ""))
    return 0.65 * track_score + 0.35 * artist_score


class ITunes:
    def __init__(self, cache_path: Path | None = None, enabled: bool = True):
        self.enabled = enabled
        self.cache_path = cache_path
        self.cache: dict[str, dict] = {}
        self.memo: dict[tuple[str, str], OriginalInfo | None] = {}
        self._last_request = 0.0
        self._dirty = False
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
        if cache_path and cache_path.exists():
            try:
                self.cache = json.loads(cache_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                log.warning("Не удалось прочитать кэш iTunes: %s", cache_path)

    def _get(self, params: dict[str, str | int]) -> dict | None:
        if not self.enabled:
            return None
        key = urlencode(sorted((k, str(v)) for k, v in params.items()))
        if key in self.cache:
            return self.cache[key]

        for attempt in range(3):
            delay = MIN_INTERVAL - (time.monotonic() - self._last_request)
            if delay > 0:
                time.sleep(delay)
            try:
                response = self.session.get(BASE_URL, params=params, timeout=20)
                self._last_request = time.monotonic()
                if response.status_code in (403, 429):
                    retry_after = response.headers.get("Retry-After")
                    pause = float(retry_after) if retry_after and retry_after.isdigit() else 5 * (2**attempt)
                    log.warning(
                        "iTunes ограничил запросы (%s), пауза %.0f сек (попытка %d/3)",
                        response.status_code,
                        pause,
                        attempt + 1,
                    )
                    time.sleep(pause)
                    continue
                response.raise_for_status()
                data = response.json()
                break
            except (requests.RequestException, ValueError) as exc:
                self._last_request = time.monotonic()
                log.warning("iTunes ошибка: %s", exc)
                return None
        else:
            log.warning("iTunes: лимит запросов не отпустил, пропускаю %r", params.get("term"))
            return None

        self.cache[key] = data
        self._dirty = True
        return data

    def find_original(self, artist: str, track: str) -> OriginalInfo | None:
        if not self.enabled or not track:
            return None

        cache_key = (artist.casefold().strip(), track.casefold().strip())
        if cache_key in self.memo:
            return self.memo[cache_key]

        term = " ".join(part for part in (artist.strip(), track.strip()) if part)
        data = self._get(
            {
                "term": term,
                "entity": "song",
                "media": "music",
                "limit": 15,
                "country": "US",
                "lang": "en_us",
            }
        )
        results = (data or {}).get("results") or []
        results = [item for item in results if isinstance(item, dict)]
        if not results:
            self.memo[cache_key] = None
            return None

        best = max(results, key=lambda item: _track_score(artist, track, item))
        if _track_score(artist, track, best) < 0.55:
            self.memo[cache_key] = None
            return None

        release_date = str(best.get("releaseDate") or "")
        match = re.search(r"(\d{4})", release_date)
        year = int(match.group(1)) if match else None
        if year is not None and not 1900 <= year <= 2100:
            year = None

        info = OriginalInfo(
            artist=str(best.get("artistName") or artist),
            title=str(best.get("trackName") or track),
            album=best.get("collectionName"),
            year=year,
            country=None,
            genre=best.get("primaryGenreName"),
        )
        self.memo[cache_key] = info
        return info

    def close(self) -> None:
        if not self._dirty or not self.cache_path:
            return
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.cache_path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(self.cache, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            tmp.replace(self.cache_path)
        except OSError as exc:
            log.warning("Не удалось сохранить кэш iTunes: %s", exc)
