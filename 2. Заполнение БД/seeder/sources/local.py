from __future__ import annotations

import json
import logging
import random
from itertools import product

from ..config import FALLBACK_PATH
from ..models import RemixDraft
from ..normalize import normalize_tags

log = logging.getLogger(__name__)


def collect(limit: int, seed: int = 42) -> list[RemixDraft]:
    if limit <= 0:
        return []
    if not FALLBACK_PATH.exists():
        log.warning("Fallback-датасет не найден: %s", FALLBACK_PATH)
        return []

    try:
        payload = json.loads(FALLBACK_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        log.warning("Не удалось прочитать fallback-датасет: %s", exc)
        return []

    songs = payload.get("songs") or []
    remixers = payload.get("remixers") or ["Gachi Master"]
    if not songs:
        return []

    rng = random.Random(seed)
    pairs = list(product(songs, remixers))
    rng.shuffle(pairs)

    drafts: list[RemixDraft] = []
    for song, remixer in pairs:
        if len(drafts) >= limit:
            break
        artist = str(song.get("artist") or "").strip()
        track = str(song.get("track") or "").strip()
        if not track:
            continue
        remix_title = f"{track} (Gachi Remix)"
        title = f"{artist} - {remix_title}" if artist else remix_title
        year = song.get("year")
        drafts.append(
            RemixDraft(
                raw_title=title,
                new_author=artist or "Unknown Artist",
                remix_title=remix_title,
                track=track,
                original_artist=artist,
                remixer=remixer,
                resinger=song.get("resinger") or "Billy Herrington",
                source="local",
                album_title=song.get("album"),
                album_year=year if isinstance(year, int) and 1900 <= year <= 2100 else None,
                country=song.get("country"),
                genre=song.get("genre"),
                tags=normalize_tags(
                    song.get("tags") or (),
                    context=(title, artist, track, remixer),
                ),
            )
        )
    return drafts
