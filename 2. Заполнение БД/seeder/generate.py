from __future__ import annotations

import hashlib
import random
from collections import Counter
from datetime import datetime, timedelta, timezone

from .normalize import canonical_tag, sanitize_artist
from .models import (
    AlbumRow,
    ChartRow,
    CommentRow,
    Dataset,
    LikeRow,
    PlaylistRow,
    RemixDraft,
    RemixRow,
    RemixerRow,
    SingerRow,
    TagRow,
    UserRow,
    ViewRow,
)

REFERENCE_TIME = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)

COUNTRIES = (
    "Russia",
    "United States",
    "Germany",
    "Sweden",
    "Italy",
    "United Kingdom",
    "Japan",
    "France",
    "Netherlands",
    "Finland",
)

GENRES = (
    "Eurodance",
    "Hardbass",
    "Electronic",
    "Pop",
    "Disco",
    "Rock",
    "House",
    "Dance",
)

SYNTHETIC_ALBUMS = (
    ("Gachi Anthology", 2008),
    ("Right Version: The Collection", 2016),
    ("Slavic Bass", 2019),
    ("Gachi After Dark", 2022),
    ("Мемная фонотека", 2024),
)

BASE_TAGS = (
    "gachi",
    "right-version",
    "hardbass",
    "remix",
    "meme",
    "billy-herrington",
    "van-darkholme",
    "eurodance",
    "disco",
    "russian",
    "anime",
    "nightcore",
    "funny",
    "classic",
    "bass",
    "party",
    "viral",
    "cover",
    "male-vocal",
    "soundcloud",
    "youtube",
)

USER_ADJECTIVES = (
    "gachi",
    "billy",
    "van",
    "right",
    "bass",
    "night",
    "dark",
    "slav",
    "meme",
    "hard",
    "wild",
    "loud",
    "vintage",
    "hyper",
    "lucky",
    "silent",
    "crazy",
    "golden",
    "russian",
    "disco",
)

USER_NOUNS = (
    "fan",
    "listener",
    "dancer",
    "master",
    "boy",
    "slave",
    "lord",
    "hunter",
    "collector",
    "remixer",
    "guy",
    "wolf",
    "rambo",
    "baron",
    "king",
    "pirate",
    "soul",
    "voice",
    "beat",
    "bass",
    "storm",
    "club",
    "house",
    "rave",
    "party",
    "hero",
    "legend",
    "wanderer",
    "keeper",
    "critic",
)

PLAYLIST_PREFIXES = (
    "Gachi",
    "Right Version",
    "Hardbass",
    "Night",
    "Disco",
    "Bass",
    "Meme",
    "Slav",
    "Power",
    "Retro",
    "Wild",
    "Golden",
)

PLAYLIST_SUFFIXES = (
    "hits",
    "classics",
    "party",
    "workout",
    "anthems",
    "collection",
    "mix",
    "playlist",
    "vibes",
    "legends",
)

COMMENT_TEXTS = (
    "Этот ремикс просто легенда.",
    "Right version, слышно с первого бита.",
    "Билли бы одобрил.",
    "Слушаю уже десятый раз подряд.",
    "Басы пробивают насквозь.",
    "Оригинал тоже хорош, но тут магия.",
    "Слишком сильно для одного наушника.",
    "Ван Даркхолм в ударе.",
    "Напоминает старые добрые вечеринки.",
    "Гачи-ремейк, который мы заслужили.",
    "Кто ещё сюда пришёл из рекомендаций?",
    "Ставлю на повтор и ухожу в закат.",
    "Идеально для спортзала.",
    "Это должно быть в чарте выше.",
    "Ремиксер знает своё дело.",
    "Отличная обработка вокала.",
    "Ночью звучит особенно мощно.",
    "Классика жанра, без вариантов.",
    "Плейлист пополнился.",
    "Мемная, но качественная работа.",
)


def _random_time(rng: random.Random, days: int = 730) -> datetime:
    return REFERENCE_TIME - timedelta(
        days=rng.randint(0, days),
        hours=rng.randint(0, 23),
        minutes=rng.randint(0, 59),
        seconds=rng.randint(0, 59),
    )


def _password_hash(rng: random.Random) -> str:
    salt = rng.randbytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", b"gachi-demo-password", salt, 60_000)
    return f"pbkdf2_sha256$60000${salt.hex()}${digest.hex()}"


def _make_users(rng: random.Random, count: int = 100) -> list[UserRow]:
    users: list[UserRow] = []
    names: set[str] = set()
    roles = ("user", "moderator", "admin")
    weights = (90, 8, 2)

    while len(users) < count:
        name = (
            f"{rng.choice(USER_ADJECTIVES)}_{rng.choice(USER_NOUNS)}_{rng.randint(1, 9999)}"
        )
        if name in names:
            continue
        names.add(name)
        users.append(
            UserRow(
                name=name,
                pass_hash=_password_hash(rng),
                role=rng.choices(roles, weights=weights, k=1)[0],
            )
        )
    return users


def _add_singer(
    singers: list[SingerRow],
    index: dict[str, int],
    name: str,
    *,
    genre: str | None,
    country: str | None,
    age: int | None,
) -> int:
    key = name.casefold().strip()
    if key in index:
        return index[key]
    idx = len(singers)
    index[key] = idx
    singers.append(SingerRow(name=name, age=age, genre=genre, country=country))
    return idx


def _stable_bucket(value: str, mod: int = 100) -> int:
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % mod


def build_dataset(
    drafts: list[RemixDraft],
    seed: int = 42,
    *,
    users_count: int = 100,
) -> Dataset:
    if not drafts:
        raise ValueError("Нет ремиксов для генерации датасета")

    rng = random.Random(seed)
    dataset = Dataset()

    dataset.users = _make_users(rng, users_count)

    singer_index: dict[str, int] = {}
    for draft in drafts:
        singer = sanitize_artist(draft.singer) or "Unknown Artist"
        _add_singer(
            dataset.singers,
            singer_index,
            singer,
            genre=draft.genre or rng.choice(GENRES),
            country=draft.country or rng.choice(COUNTRIES),
            age=rng.randint(22, 68),
        )

    album_index: dict[tuple[str, int], int] = {}

    def add_album(title: str, year: int) -> int:
        key = (title.casefold().strip(), year)
        if key in album_index:
            return album_index[key]
        idx = len(dataset.albums)
        album_index[key] = idx
        dataset.albums.append(AlbumRow(title=title, year=year))
        return idx

    remixer_index: dict[str, int] = {}
    for draft in drafts:
        key = draft.remixer.casefold().strip()
        if key in remixer_index:
            continue
        remixer_index[key] = len(dataset.remixers)
        dataset.remixers.append(
            RemixerRow(
                name=draft.remixer.strip(),
                age=rng.randint(18, 50),
                registered_at=_random_time(rng, days=1500),
                favorite_singer_idx=rng.randrange(len(dataset.singers)),
            )
        )

    synthetic_years: dict[str, int] = {}
    known_albums: dict[str, tuple[str, int]] = {}
    for draft in drafts:
        singer = sanitize_artist(draft.singer) or "Unknown Artist"
        singer_key = singer.casefold()
        if singer_key not in synthetic_years:
            synthetic_years[singer_key] = rng.randint(1975, 2024)
        if draft.album_title:
            year = draft.album_year or synthetic_years[singer_key]
            known_albums.setdefault(singer_key, (draft.album_title, year))

    def synthetic_album_idx(key: str, salt: str) -> int:
        title, year = SYNTHETIC_ALBUMS[
            _stable_bucket(salt + key, len(SYNTHETIC_ALBUMS))
        ]
        return add_album(title, year)

    def choose_singer_album(singer_key: str) -> int | None:
        known = known_albums.get(singer_key)
        if known is not None:
            if _stable_bucket(f"real|{singer_key}") < 70:
                return add_album(*known)
            return None
        if _stable_bucket(f"synthetic|{singer_key}") < 65:
            return synthetic_album_idx(singer_key, "synthetic-album|")
        return None

    singer_album_choices = {
        singer_key: choose_singer_album(singer_key)
        for singer_key in singer_index
        if singer_key != "unknown artist"
    }

    for draft in drafts:
        singer = sanitize_artist(draft.singer) or "Unknown Artist"
        singer_key = singer.casefold()
        title_key = (draft.remix_title or draft.raw_title).casefold()

        if singer_key == "unknown artist":
            if (
                draft.album_title
                and _stable_bucket(f"unknown-real|{title_key}") < 70
            ):
                album_idx = add_album(
                    draft.album_title,
                    draft.album_year or synthetic_years[singer_key],
                )
            elif _stable_bucket(f"unknown-synthetic|{title_key}") < 35:
                album_idx = synthetic_album_idx(title_key, "unknown-album|")
            else:
                album_idx = None
        else:
            album_idx = singer_album_choices[singer_key]

        singer_idx = singer_index[singer_key]
        remixer_idx = remixer_index[draft.remixer.casefold().strip()]

        dataset.remixes.append(
            RemixRow(
                title=draft.remix_title or draft.raw_title,
                source_url=draft.source_url,
                remixer_idx=remixer_idx,
                singer_idx=singer_idx,
                album_idx=album_idx,
            )
        )

    remix_count = len(dataset.remixes)

    tag_index: dict[str, int] = {}
    for label in BASE_TAGS:
        tag_index[label.casefold()] = len(dataset.tags)
        dataset.tags.append(
            TagRow(
                label=label,
                created_at=_random_time(rng),
                creator_idx=rng.randrange(len(dataset.users)),
            )
        )
    for draft in drafts:
        for tag in draft.tags:
            label = canonical_tag(tag)
            if not label or label in tag_index:
                continue
            tag_index[label] = len(dataset.tags)
            dataset.tags.append(
                TagRow(
                    label=label,
                    created_at=_random_time(rng),
                    creator_idx=rng.randrange(len(dataset.users)),
                )
            )

    for idx, draft in enumerate(drafts):
        wanted = [canonical_tag(tag) for tag in draft.tags]
        available = [tag_index[tag] for tag in wanted if tag and tag in tag_index]
        if not available:
            available = [rng.randrange(len(dataset.tags))]
        extra = rng.randint(1, 2) - len(available)
        for _ in range(max(0, extra)):
            candidate = rng.randrange(len(dataset.tags))
            if candidate not in available:
                available.append(candidate)
        for tag_idx in dict.fromkeys(available[:3]):
            dataset.remix_tag.append((idx, tag_idx))

    playlist_count = max(10, remix_count // 4)
    used_titles: set[str] = set()
    for idx in range(playlist_count):
        while True:
            title = (
                f"{rng.choice(PLAYLIST_PREFIXES)} {rng.choice(PLAYLIST_SUFFIXES)} "
                f"#{idx + 1}"
            )
            if title.casefold() not in used_titles:
                used_titles.add(title.casefold())
                break
        dataset.playlists.append(
            PlaylistRow(
                title=title,
                created_at=_random_time(rng),
                is_public=rng.random() < 0.8,
                user_idx=rng.randrange(len(dataset.users)),
            )
        )

        size = min(remix_count, rng.randint(8, 25))
        remixes = rng.sample(range(remix_count), k=size)
        for remix_idx in remixes:
            dataset.playlist_remix.append((idx, remix_idx))

    popularity = [rng.paretovariate(1.25) for _ in range(remix_count)]
    views_count = max(200, remix_count * 50)
    chosen_remixes = rng.choices(
        range(remix_count), weights=popularity, k=views_count
    )
    for remix_idx in chosen_remixes:
        dataset.views.append(
            ViewRow(
                viewed_at=_random_time(rng),
                user_idx=rng.randrange(len(dataset.users)),
                remix_idx=remix_idx,
            )
        )

    likes_target = min(remix_count * 25, remix_count * len(dataset.users))
    like_pairs: set[tuple[int, int]] = set()
    guard = 0
    while len(like_pairs) < likes_target and guard < likes_target * 20:
        like_pairs.add(
            (rng.randrange(len(dataset.users)), rng.randrange(remix_count))
        )
        guard += 1
    for user_idx, remix_idx in sorted(like_pairs):
        dataset.likes.append(
            LikeRow(
                created_at=_random_time(rng),
                user_idx=user_idx,
                remix_idx=remix_idx,
            )
        )

    top_level_count = max(20, remix_count * 5 // 2)
    reply_count = max(10, remix_count)
    top_level: list[CommentRow] = []
    for _ in range(top_level_count):
        top_level.append(
            CommentRow(
                text=rng.choice(COMMENT_TEXTS),
                created_at=_random_time(rng),
                user_idx=rng.randrange(len(dataset.users)),
                remix_idx=rng.choices(
                    range(remix_count), weights=popularity, k=1
                )[0],
                parent_idx=None,
            )
        )

    replies_by_parent: dict[int, list[CommentRow]] = {}
    for _ in range(reply_count):
        parent_idx = rng.randrange(len(top_level))
        parent = top_level[parent_idx]
        reply = CommentRow(
            text=rng.choice(
                (
                    "Согласен, ремикс топ.",
                    "Вот это вкус.",
                    "Плюсую, слушаю дальше.",
                    "А есть ссылка на оригинал?",
                    "Басы действительно решают.",
                    "Не ожидал такого качества.",
                )
            ),
            created_at=parent.created_at
            + timedelta(minutes=rng.randint(1, 60 * 24 * 10)),
            user_idx=rng.randrange(len(dataset.users)),
            remix_idx=parent.remix_idx,
            parent_idx=None,
        )
        replies_by_parent.setdefault(parent_idx, []).append(reply)

    top_level_order = list(range(len(top_level)))
    rng.shuffle(top_level_order)
    dataset.comments = []
    for top_idx in top_level_order:
        parent = top_level[top_idx]
        parent_idx = len(dataset.comments)
        dataset.comments.append(parent)
        for reply in replies_by_parent.get(top_idx, ()):
            reply.parent_idx = parent_idx
            dataset.comments.append(reply)

    views_by_remix = Counter(view.remix_idx for view in dataset.views)
    likes_by_remix = Counter(like.remix_idx for like in dataset.likes)
    comments_by_remix = Counter(comment.remix_idx for comment in dataset.comments)

    scores = [
        views_by_remix[idx]
        + 3 * likes_by_remix[idx]
        + 2 * comments_by_remix[idx]
        for idx in range(remix_count)
    ]
    chart_size = min(50, remix_count)
    for place, remix_idx in enumerate(
        sorted(range(remix_count), key=lambda idx: scores[idx], reverse=True)[
            :chart_size
        ],
        start=1,
    ):
        dataset.chart.append(
            ChartRow(
                remix_idx=remix_idx,
                place=place,
                views=views_by_remix[remix_idx],
            )
        )

    return dataset
