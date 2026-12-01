from __future__ import annotations

import hashlib
import html
import re
from collections.abc import Iterable

from .models import RemixDraft

DEFAULT_RESINGERS = (
    "Billy Herrington",
    "Van Darkholme",
    "Ricardo Milos",
    "Dunkan",
    "Mark Wolff",
    "Steve Rambo",
)

RESINGER_ALIASES = {
    "billy herrington": "Billy Herrington",
    "билли херрингтон": "Billy Herrington",
    "van darkholme": "Van Darkholme",
    "ван даркхолм": "Van Darkholme",
    "ricardo milos": "Ricardo Milos",
    "рикардо милос": "Ricardo Milos",
    "dunkan": "Dunkan",
    "duncan": "Dunkan",
    "дункан": "Dunkan",
    "mark wolff": "Mark Wolff",
    "steve rambo": "Steve Rambo",
    "dennis": "Dennis",
    "denis": "Dennis",
}

GACHI_MARKERS = (
    "gachi",
    "гачи",
    "gachimuchi",
    "гачимучи",
    "ремикс",
    "версия",
    "right version",
    "♂",
    "boys",
    "fucking slave",
)

SERVICE_MARKERS = (
    "перезалив",
    "перезалито",
    "reupload",
    "премьера",
    "premiere",
    "official",
    "lyrics",
    "audio",
    "video",
    "clip",
    "mv",
    "hd",
    "4k",
)

TAG_ALIASES = {
    "right version": "right-version",
    "rightversion": "right-version",
    "right-version": "right-version",
    "right": "right-version",
    "version": "right-version",
    "only right": "right-version",
    "onlyright": "right-version",
    "правильная версия": "right-version",
    "правильнаяверсия": "right-version",
    "правильная": "right-version",
    "версия": "right-version",
    "gachi remix": "gachi",
    "gachi version": "gachi",
    "gachi mix": "gachi",
    "gachiremix": "gachi",
    "gachi muchi": "gachi",
    "gachi-muchi": "gachi",
    "gachimuchi": "gachi",
    "gachi": "gachi",
    "гачи": "gachi",
    "гачимучи": "gachi",
    "гачи мучи": "gachi",
    "гачи-мучи": "gachi",
    "гачи ремикс": "gachi",
    "гачи-ремикс": "gachi",
    "гачи микс": "gachi",
    "гачи-микс": "gachi",
    "гачи-ремик": "gachi",
    "remix": "remix",
    "ремикс": "remix",
    "mix": "remix",
    "микс": "remix",
    "hard bass": "hardbass",
    "hardbass": "hardbass",
    "хардбасс": "hardbass",
    "drum and bass": "drum-and-bass",
    "drum & bass": "drum-and-bass",
    "drum n bass": "drum-and-bass",
    "hip hop": "hip-hop",
    "lo fi": "lo-fi",
    "video game": "video-game",
    "sped up": "sped-up",
    "bass boosted": "bass-boosted",
    "billy herrington": "billy-herrington",
    "billy": "billy-herrington",
    "билли херрингтон": "billy-herrington",
    "van darkholme": "van-darkholme",
    "van": "van-darkholme",
    "ван даркхолм": "van-darkholme",
    "ricardo milos": "ricardo-milos",
    "ricardo": "ricardo-milos",
}

PROTECTED_TAGS = {
    "gachi",
    "hardbass",
    "remix",
    "meme",
    "billy-herrington",
    "van-darkholme",
    "ricardo-milos",
    "right-version",
    "eurodance",
    "eurodisco",
    "disco",
    "russian",
    "anime",
    "nightcore",
    "funny",
    "classic",
    "classical",
    "country",
    "bass",
    "party",
    "viral",
    "cover",
    "male-vocal",
    "soundcloud",
    "youtube",
    "pop",
    "rock",
    "alternative-rock",
    "indie",
    "punk",
    "metal",
    "house",
    "dance",
    "electronic",
    "latin",
    "reggaeton",
    "kpop",
    "trance",
    "chiptune",
    "eurobeat",
    "synthpop",
    "hardstyle",
    "phonk",
    "ambient",
    "parody",
    "comedy",
    "rap",
    "trap",
    "hip-hop",
    "rnb",
    "reggae",
    "dubstep",
    "drum-and-bass",
    "breakbeat",
    "hardcore",
    "techno",
    "experimental",
    "soundtrack",
    "video-game",
    "folk",
    "acoustic",
    "instrumental",
    "lo-fi",
    "mashup",
    "bootleg",
    "edit",
    "slowed",
    "reverb",
    "sped-up",
    "bass-boosted",
    "rave",
}

INVALID_ARTIST_MARKERS = (
    "перезалив",
    "reupload",
    "люблю",
    "gachi",
    "гачи",
    "remix",
    "ремикс",
    "right version",
    "right-version",
    "prod.",
    "prod ",
)

BRACKET_RE = re.compile(r"[\(\[]([^\)\]]*)[\)\]]")
UNICODE_BRACKETS_RE = re.compile(r"[【「『]([^】」』]*)[】」』]")
SPACES_RE = re.compile(r"\s+")
DASH_SPLIT_RE = re.compile(r"\s+[-–—]\s+")
SINGLE_DASH_RE = re.compile(r"[-–—]")
SERVICE_MARKER_RE = re.compile(
    r"(?i)(?:[\(\[]\s*(?:" + "|".join(SERVICE_MARKERS) + r")\s*[\)\]]"
    r"|\b(?:перезалив|перезалито|reupload|премьера|premiere)\b)"
)
REMIX_SUFFIX_RE = re.compile(
    r"(?i)\b(gachi|гачи|gachimuchi|гачимучи)\s*(remix|version|edit|mix|ремикс|версия)?\b"
    r"|\bright\s*version\b"
    r"|\bremix\b"
    r"|\bversion\b"
    r"|\bремикс\b"
    r"|\bверсия\b"
)


def has_gachi_marker(text: str) -> bool:
    lowered = html.unescape(text).casefold()
    return any(marker in lowered for marker in GACHI_MARKERS)


def _strip_brackets(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        segment = match.group(0).casefold()
        if (
            any(marker in segment for marker in GACHI_MARKERS)
            or "remix" in segment
            or "version" in segment
            or "official" in segment
            or "audio" in segment
            or len(match.group(1).strip()) <= 2
        ):
            return " "
        return match.group(0)

    text = UNICODE_BRACKETS_RE.sub(replace, text)
    return BRACKET_RE.sub(replace, text)


def strip_service_markers(text: str) -> str:
    value = html.unescape(text or "")
    value = SERVICE_MARKER_RE.sub(" ", value)
    value = SPACES_RE.sub(" ", value)
    return value.strip(" \t\r\n-–—|:;.,\"'«»")


def clean_title(title: str) -> str:
    text = html.unescape(title)
    text = text.replace("♂", " ").replace("乇", " ")
    text = _strip_brackets(text)
    text = REMIX_SUFFIX_RE.sub(" ", text)
    text = re.sub(r"(?i)\b(gachi|гачи|gachimuchi)\b", " ", text)
    text = text.replace("|", " ")
    text = SPACES_RE.sub(" ", text)
    return text.strip(" \t\r\n-–—:;.,\"'«»")


def parse_artist_track(title: str) -> tuple[str, str]:
    text = clean_title(title)
    parts = DASH_SPLIT_RE.split(text, maxsplit=1)
    if len(parts) == 2:
        artist, track = parts[0].strip(), parts[1].strip()
    elif len(SINGLE_DASH_RE.findall(text)) == 1:
        artist, track = (part.strip() for part in SINGLE_DASH_RE.split(text, maxsplit=1))
        if len(artist) < 2 or len(track) < 2:
            artist, track = "", text.strip()
    else:
        artist, track = "", text.strip()
    return artist, track


def _meaningful_title(text: str) -> bool:
    value = html.unescape(text)
    value = re.sub(r"[♂️♀【】\[\]()|/\\,;.!?\"'«»\-–—_]+", " ", value)
    value = re.sub(
        r"(?i)\b(gachi|гачи|gachimuchi|гачимучи|remix|ремикс|version|версия|right|only)\b",
        " ",
        value,
    )
    value = SPACES_RE.sub(" ", value).strip()
    return len(re.sub(r"[^0-9A-Za-zА-Яа-яЁё]", "", value)) >= 2


def sanitize_artist(value: str) -> str:
    artist = strip_service_markers(value)
    artist = re.sub(r"[\[\(][^\]\)]{0,24}[\]\)]", " ", artist)
    artist = SPACES_RE.sub(" ", artist)
    artist = artist.strip(" \t\r\n-–—|:;.,\"'«»")
    if not artist:
        return ""

    lowered = artist.casefold()
    if any(marker in lowered for marker in INVALID_ARTIST_MARKERS):
        return ""
    if len(artist) > 40 or len(artist.split()) > 5:
        return ""
    if any(char in artist for char in ",()[]{}!?;"):
        return ""
    if not re.search(r"[0-9A-Za-zА-Яа-яЁё]", artist):
        return ""
    return artist


def extract_remix_title(raw_title: str, author_raw: str) -> str:
    text = strip_service_markers(raw_title)
    if not text:
        return clean_title(raw_title)

    author_variants = [
        author_raw,
        strip_service_markers(author_raw),
        sanitize_artist(author_raw),
    ]
    for author in dict.fromkeys(value for value in author_variants if value):
        pattern = re.compile(
            rf"^\s*{re.escape(author)}\s*[-–—|:]\s*", re.IGNORECASE
        )
        replaced = pattern.sub("", text, count=1)
        if replaced != text:
            text = replaced
            break
    else:
        parts = DASH_SPLIT_RE.split(text, maxsplit=1)
        if len(parts) == 1 and len(SINGLE_DASH_RE.findall(text)) == 1:
            parts = SINGLE_DASH_RE.split(text, maxsplit=1)
        if len(parts) == 2 and parts[0].strip() and parts[1].strip():
            if _meaningful_title(parts[1]):
                text = parts[1]
            elif _meaningful_title(parts[0]):
                text = parts[0]

    text = SPACES_RE.sub(" ", text).strip(" \t\r\n-–—|:;.,\"'«»")
    if _meaningful_title(text):
        return text
    fallback = clean_title(raw_title)
    return fallback if _meaningful_title(fallback) else "Unknown Track"


def detect_resinger(text: str) -> str:
    lowered = text.casefold()
    for alias, canonical in RESINGER_ALIASES.items():
        if alias in lowered:
            return canonical

    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()
    return DEFAULT_RESINGERS[int(digest, 16) % len(DEFAULT_RESINGERS)]


def canonical_tag(tag: str) -> str | None:
    raw = html.unescape(str(tag or "")).strip()
    raw = raw.strip("\"'`«»[]()")
    raw = raw.replace("_", " ")
    raw = SPACES_RE.sub(" ", raw).strip(" \t\r\n-–—:;.,!?")
    if not raw:
        return None

    key = raw.casefold()
    alias = TAG_ALIASES.get(key) or TAG_ALIASES.get(key.replace("-", " "))
    if alias:
        return alias

    if len(key) < 3 or len(key) > 30 or len(key.split()) > 2:
        return None
    if re.search(r"\d", key):
        return None
    if not re.fullmatch(r"[0-9a-zа-яё\s\-]+", key):
        return None
    if re.fullmatch(r"[0-9\-\s]+", key):
        return None
    if re.search(r"[a-z]", key) and re.search(r"[а-яё]", key):
        return None
    if re.search(r"(gachi|гачи|gachimuchi|remix|ремикс|version|версия|right)", key):
        return None
    return key.replace(" ", "-")


def normalize_tags(tags: Iterable[str], *, context: Iterable[str] = ()) -> tuple[str, ...]:
    result: list[str] = []
    for tag in tags:
        canonical = canonical_tag(tag)
        if canonical in PROTECTED_TAGS:
            result.append(canonical)
    return tuple(dict.fromkeys(result))


def make_draft(
    title: str,
    remixer: str,
    source: str,
    source_url: str | None = None,
    *,
    tags: Iterable[str] = (),
    require_marker: bool = True,
) -> RemixDraft | None:
    title = (title or "").strip()
    remixer = (remixer or "").strip()
    if not title or not remixer:
        return None
    if require_marker and not has_gachi_marker(title):
        return None
    lowered_title = title.casefold()
    if (
        "playlist" in lowered_title
        or "плейлист" in lowered_title
        or "плайлист" in lowered_title
        or "best remixes" in lowered_title
        or "сборник" in lowered_title
        or lowered_title.startswith(("топ ", "top "))
    ):
        return None

    artist_raw, track = parse_artist_track(title)
    if not track:
        return None

    artist = sanitize_artist(artist_raw)
    remix_title = extract_remix_title(title, artist_raw)
    clean_tags = normalize_tags(
        tags,
        context=(title, artist_raw, artist, track, remixer),
    )

    return RemixDraft(
        raw_title=title,
        new_author=artist or "Unknown Artist",
        remix_title=remix_title,
        track=track,
        original_artist=artist,
        remixer=remixer,
        resinger=detect_resinger(f"{title} {remixer}"),
        source=source,
        source_url=source_url,
        tags=clean_tags,
    )


def dedupe_drafts(drafts: Iterable[RemixDraft]) -> list[RemixDraft]:
    result: list[RemixDraft] = []
    seen: set[tuple[str, str]] = set()
    for draft in drafts:
        key = (
            SPACES_RE.sub(" ", draft.track.casefold()).strip(),
            SPACES_RE.sub(" ", draft.remixer.casefold()).strip(),
        )
        if not key[0] or key in seen:
            continue
        seen.add(key)
        result.append(draft)
    return result
