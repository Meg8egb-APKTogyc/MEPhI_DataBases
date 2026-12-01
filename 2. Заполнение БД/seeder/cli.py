from __future__ import annotations

import argparse
import logging
import sys

import psycopg

from .config import ITUNES_CACHE, MUSICBRAINZ_CACHE, db_dsn, ensure_cache_dir
from .generate import build_dataset
from .loader import load
from .models import RemixDraft
from .normalize import dedupe_drafts, sanitize_artist
from .sources import local, musicbrainz, soundcloud, youtube
from .sources.itunes import ITunes

log = logging.getLogger("seeder")


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m seeder",
        description="Собирает гачи-ремиксы и заполняет PostgreSQL.",
    )
    parser.add_argument(
        "--source",
        choices=("auto", "youtube", "soundcloud", "local"),
        default="auto",
        help="откуда брать ремиксы (auto: YouTube -> SoundCloud -> локальный fallback)",
    )
    parser.add_argument("--limit", type=int, default=200, help="сколько ремиксов собрать")
    parser.add_argument("--seed", type=int, default=42, help="seed для генерации данных")
    parser.add_argument("--users", type=int, default=100, help="сколько пользователей создать")
    parser.add_argument(
        "--query",
        action="append",
        dest="queries",
        help="поисковый запрос (можно указывать несколько раз)",
    )
    parser.add_argument(
        "--no-originals",
        action="store_true",
        dest="no_original_lookup",
        help="не искать оригиналы онлайн (iTunes)",
    )
    parser.add_argument(
        "--musicbrainz",
        action="store_true",
        help="дополнительно искать оригиналы в MusicBrainz, если iTunes не нашёл",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="пересоздать схему из 01_schema.sql перед загрузкой",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="собрать и сгенерировать данные, но не писать в БД",
    )
    parser.add_argument("--dsn", help="строка подключения PostgreSQL")
    return parser.parse_args(argv)


def _fill_from_local(
    drafts: list[RemixDraft], limit: int, seed: int
) -> list[RemixDraft]:
    if len(drafts) >= limit:
        return drafts
    fallback = local.collect(limit * 2, seed=seed)
    return dedupe_drafts([*drafts, *fallback])[:limit]


def _collect(args: argparse.Namespace) -> list[RemixDraft]:
    limit = max(1, args.limit)
    queries = tuple(args.queries) if args.queries else None

    if args.source == "local":
        drafts = local.collect(limit, seed=args.seed)
    elif args.source == "youtube":
        drafts = youtube.collect(limit, queries or youtube.DEFAULT_QUERIES)
    elif args.source == "soundcloud":
        drafts = soundcloud.collect(limit, queries or soundcloud.DEFAULT_QUERIES)
    else:
        youtube_quota = max(1, limit // 2)
        soundcloud_quota = max(1, limit - youtube_quota)
        drafts = youtube.collect(youtube_quota, queries or youtube.DEFAULT_QUERIES)
        drafts = dedupe_drafts(
            [
                *drafts,
                *soundcloud.collect(
                    soundcloud_quota,
                    queries or soundcloud.DEFAULT_QUERIES,
                ),
            ]
        )
        drafts = _fill_from_local(drafts, limit, args.seed)

    drafts = dedupe_drafts(drafts)[:limit]
    if not drafts:
        raise RuntimeError("Не удалось собрать ни одного ремикса")
    return drafts


def _enrich(drafts: list[RemixDraft], args: argparse.Namespace) -> None:
    if args.no_original_lookup or args.source == "local":
        return

    ensure_cache_dir()
    itunes_client = ITunes(ITUNES_CACHE)
    mb_client = (
        musicbrainz.MusicBrainz(MUSICBRAINZ_CACHE) if args.musicbrainz else None
    )
    try:
        total = len(drafts)
        for index, draft in enumerate(drafts, start=1):
            if draft.album_title and draft.country:
                continue
            info = itunes_client.find_original(draft.original_artist, draft.track)
            if not info and mb_client is not None:
                info = mb_client.find_original(draft.original_artist, draft.track)
            if info:
                artist = sanitize_artist(info.artist)
                if artist:
                    draft.original_artist = artist
                    draft.new_author = artist
                draft.album_title = draft.album_title or info.album
                draft.album_year = draft.album_year or info.year
                draft.country = draft.country or info.country
                draft.genre = draft.genre or info.genre
            if index % 10 == 0:
                log.info("Оригиналы: обработано %d/%d", index, total)
    finally:
        itunes_client.close()
        if mb_client is not None:
            mb_client.close()


def _print_dataset(dataset) -> None:
    log.info("Сгенерированный датасет:")
    for table, count in dataset.counts().items():
        log.info("  %-16s %d", table, count)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )
    args = _parse_args(argv)

    try:
        drafts = _collect(args)
        log.info("Собрано ремиксов: %d (источники: %s)", len(drafts), args.source)
        _enrich(drafts, args)
        dataset = build_dataset(drafts, seed=args.seed, users_count=max(1, args.users))
        _print_dataset(dataset)

        if args.dry_run:
            log.info("Dry-run: в БД ничего не записано")
            return 0

        dsn = db_dsn(args.dsn)
        stats = load(dataset, dsn, reset=args.reset)
        log.info("Данные успешно загружены в PostgreSQL:")
        for table, count in stats.items():
            log.info("  %-16s %d", table, count)
        return 0
    except RuntimeError as exc:
        log.error("%s", exc)
        return 1
    except psycopg.OperationalError as exc:
        log.error("Не удалось подключиться к PostgreSQL: %s", exc)
        log.error("Поднимите БД: docker compose up -d и проверьте .env")
        return 2
    except psycopg.IntegrityError as exc:
        log.error("Нарушено ограничение БД: %s", exc)
        log.error("Попробуйте запустить с --reset")
        return 3
    except KeyboardInterrupt:
        log.warning("Прервано пользователем")
        return 130


if __name__ == "__main__":
    sys.exit(main())
