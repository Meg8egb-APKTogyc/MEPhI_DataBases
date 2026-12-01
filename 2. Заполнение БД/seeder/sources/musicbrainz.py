from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from urllib.parse import urlencode

import requests

from ..config import USER_AGENT
from ..models import OriginalInfo

log = logging.getLogger(__name__)

BASE_URL = "https://musicbrainz.org/ws/2"
MIN_INTERVAL = 1.1
YEAR_RE = re.compile(r"(\d{4})")
COUNTRY_NAMES = {
    "AU": "Australia",
    "BE": "Belgium",
    "BR": "Brazil",
    "CA": "Canada",
    "DE": "Germany",
    "DK": "Denmark",
    "ES": "Spain",
    "FI": "Finland",
    "FR": "France",
    "GB": "United Kingdom",
    "IE": "Ireland",
    "IT": "Italy",
    "JP": "Japan",
    "KR": "South Korea",
    "MD": "Moldova",
    "NL": "Netherlands",
    "NO": "Norway",
    "PA": "Panama",
    "RO": "Romania",
    "RU": "Russia",
    "SE": "Sweden",
    "US": "United States",
}


def _safe_query(value: str) -> str:
    return re.sub(r'["\\]', " ", value or "").strip()


def _year(value: str | None) -> int | None:
    match = YEAR_RE.search(value or "")
    if not match:
        return None
    year = int(match.group(1))
    return year if 1900 <= year <= 2100 else None


class MusicBrainz:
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
                log.warning("Не удалось прочитать кэш MusicBrainz: %s", cache_path)

    def _get(self, endpoint: str, params: dict[str, str | int]) -> dict | None:
        if not self.enabled:
            return None

        key = f"{endpoint}?{urlencode(sorted((k, str(v)) for k, v in params.items()))}"
        if key in self.cache:
            return self.cache[key]

        for attempt in range(3):
            delay = MIN_INTERVAL - (time.monotonic() - self._last_request)
            if delay > 0:
                time.sleep(delay)
            try:
                response = self.session.get(
                    f"{BASE_URL}/{endpoint}", params=params, timeout=20
                )
                self._last_request = time.monotonic()
                response.raise_for_status()
                data = response.json()
                break
            except requests.HTTPError as exc:
                self._last_request = time.monotonic()
                status = exc.response.status_code if exc.response is not None else 0
                if status >= 500 and attempt < 2:
                    log.warning(
                        "MusicBrainz временно недоступен (%s), повтор %d/2",
                        status,
                        attempt + 1,
                    )
                    time.sleep(2 + attempt * 2)
                    continue
                log.warning("MusicBrainz ошибка (%s): %s", endpoint, exc)
                return None
            except (requests.RequestException, ValueError) as exc:
                self._last_request = time.monotonic()
                log.warning("MusicBrainz ошибка (%s): %s", endpoint, exc)
                return None

        self.cache[key] = data
        self._dirty = True
        return data

    def _lookup_artist(self, mbid: str | None) -> tuple[str | None, str | None]:
        if not mbid:
            return None, None
        data = self._get(f"artist/{mbid}", {"fmt": "json", "inc": "genres"})
        if not data:
            return None, None
        genres = data.get("genres") or []
        genre = genres[0].get("name") if genres and isinstance(genres[0], dict) else None
        country = data.get("country")
        if country:
            country = COUNTRY_NAMES.get(country, country)
        return country, genre

    def find_original(self, artist: str, track: str) -> OriginalInfo | None:
        if not self.enabled or not track:
            return None

        cache_key = (artist.casefold().strip(), track.casefold().strip())
        if cache_key in self.memo:
            return self.memo[cache_key]

        queries: list[str] = []
        quoted_track = _safe_query(track)
        quoted_artist = _safe_query(artist)
        if quoted_artist:
            queries.append(f'recording:"{quoted_track}" AND artist:"{quoted_artist}"')
        queries.append(f'recording:"{quoted_track}"')

        recording = None
        for index, query in enumerate(queries):
            data = self._get(
                "recording", {"query": query, "fmt": "json", "limit": 5}
            )
            if data is None and index == 0 and quoted_artist:
                break
            recordings = (data or {}).get("recordings") or []
            recordings = [
                item
                for item in recordings
                if isinstance(item, dict) and int(item.get("score") or 0) >= 60
            ]
            if recordings:
                recording = max(recordings, key=lambda item: int(item.get("score") or 0))
                break

        if not recording:
            self.memo[cache_key] = None
            return None

        artist_credit = recording.get("artist-credit") or []
        artist_name = artist
        artist_mbid = None
        if artist_credit and isinstance(artist_credit[0], dict):
            artist_obj = artist_credit[0].get("artist") or {}
            artist_name = artist_obj.get("name") or artist_name
            artist_mbid = artist_obj.get("id")

        country, genre = self._lookup_artist(artist_mbid)

        album = None
        releases = [
            release
            for release in (recording.get("releases") or [])
            if isinstance(release, dict)
        ]
        dated_releases = [
            (release, _year(release.get("date"))) for release in releases
        ]
        dated_releases = [
            (release, year) for release, year in dated_releases if year is not None
        ]
        if dated_releases:
            selected, release_year = min(dated_releases, key=lambda pair: pair[1])
            album = selected.get("title")
        else:
            release_year = None
            if releases:
                album = releases[0].get("title")

        year = _year(recording.get("first-release-date")) or release_year

        info = OriginalInfo(
            artist=artist_name,
            title=recording.get("title") or track,
            album=album,
            year=year,
            country=country,
            genre=genre,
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
            log.warning("Не удалось сохранить кэш MusicBrainz: %s", exc)
