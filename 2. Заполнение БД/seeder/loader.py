from __future__ import annotations

import logging
import re
from collections.abc import Sequence

import psycopg
from psycopg import Connection, Cursor

from .config import SCHEMA_PATH
from .models import Dataset

log = logging.getLogger(__name__)


def _strip_transaction(sql: str) -> str:
    sql = re.sub(r"^\s*BEGIN\s*;\s*", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\s*COMMIT\s*;\s*$", "", sql, flags=re.IGNORECASE)
    return sql.strip()


def apply_schema(conn: Connection) -> None:
    sql = _strip_transaction(SCHEMA_PATH.read_text(encoding="utf-8"))
    with conn.transaction():
        conn.execute(sql)
    log.info("Схема применена: %s", SCHEMA_PATH.name)


def schema_exists(conn: Connection) -> bool:
    row = conn.execute("SELECT to_regclass('public.singers')").fetchone()
    return bool(row and row[0])


def _insert_returning_ids(
    cur: Cursor,
    sql: str,
    params: Sequence[tuple],
) -> list[int]:
    if not params:
        return []
    cur.executemany(sql, params, returning=True)
    ids: list[int] = []
    while True:
        row = cur.fetchone()
        if row is not None:
            ids.append(row[0])
        if not cur.nextset():
            break
    return ids


def _insert_many(cur: Cursor, sql: str, params: Sequence[tuple]) -> None:
    if params:
        cur.executemany(sql, params)


def load(dataset: Dataset, dsn: str, *, reset: bool = False) -> dict[str, int]:
    with psycopg.connect(dsn) as conn:
        if reset or not schema_exists(conn):
            apply_schema(conn)

        with conn.transaction():
            with conn.cursor() as cur:
                singer_ids = _insert_returning_ids(
                    cur,
                    "INSERT INTO singers (name, age, genre, country) "
                    "VALUES (%s, %s, %s, %s) RETURNING id",
                    [(s.name, s.age, s.genre, s.country) for s in dataset.singers],
                )

                album_ids = _insert_returning_ids(
                    cur,
                    "INSERT INTO albums (title, year) VALUES (%s, %s) RETURNING id",
                    [(a.title, a.year) for a in dataset.albums],
                )

                user_ids = _insert_returning_ids(
                    cur,
                    "INSERT INTO users (name, pass_hash, role) "
                    "VALUES (%s, %s, %s) RETURNING id",
                    [(u.name, u.pass_hash, u.role) for u in dataset.users],
                )

                remixer_ids = _insert_returning_ids(
                    cur,
                    "INSERT INTO remixers (name, age, registered_at, favorite_singer_id) "
                    "VALUES (%s, %s, %s, %s) RETURNING id",
                    [
                        (
                            r.name,
                            r.age,
                            r.registered_at,
                            singer_ids[r.favorite_singer_idx]
                            if r.favorite_singer_idx is not None
                            else None,
                        )
                        for r in dataset.remixers
                    ],
                )

                remix_ids = _insert_returning_ids(
                    cur,
                    "INSERT INTO remixes "
                    "(new_author, title, source_url, remixer_id, "
                    "original_singer_id, resinger_id, album_id) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
                    [
                        (
                            r.new_author,
                            r.title,
                            r.source_url,
                            remixer_ids[r.remixer_idx],
                            singer_ids[r.original_singer_idx],
                            singer_ids[r.resinger_idx],
                            album_ids[r.album_idx] if r.album_idx is not None else None,
                        )
                        for r in dataset.remixes
                    ],
                )

                tag_ids = _insert_returning_ids(
                    cur,
                    "INSERT INTO tags (label, created_at, creator_id) "
                    "VALUES (%s, %s, %s) RETURNING id",
                    [
                        (t.label, t.created_at, user_ids[t.creator_idx])
                        for t in dataset.tags
                    ],
                )

                playlist_ids = _insert_returning_ids(
                    cur,
                    "INSERT INTO playlists (title, created_at, is_public, user_id) "
                    "VALUES (%s, %s, %s, %s) RETURNING id",
                    [
                        (
                            p.title,
                            p.created_at,
                            p.is_public,
                            user_ids[p.user_idx],
                        )
                        for p in dataset.playlists
                    ],
                )

                _insert_many(
                    cur,
                    "INSERT INTO playlist_remix (playlist_id, remix_id) VALUES (%s, %s)",
                    [
                        (playlist_ids[playlist_idx], remix_ids[remix_idx])
                        for playlist_idx, remix_idx in dataset.playlist_remix
                    ],
                )

                _insert_many(
                    cur,
                    "INSERT INTO remix_tag (remix_id, tag_id) VALUES (%s, %s)",
                    [
                        (remix_ids[remix_idx], tag_ids[tag_idx])
                        for remix_idx, tag_idx in dataset.remix_tag
                    ],
                )

                _insert_many(
                    cur,
                    "INSERT INTO views (viewed_at, user_id, remix_id) "
                    "VALUES (%s, %s, %s)",
                    [
                        (v.viewed_at, user_ids[v.user_idx], remix_ids[v.remix_idx])
                        for v in dataset.views
                    ],
                )

                _insert_many(
                    cur,
                    "INSERT INTO likes (created_at, user_id, remix_id) "
                    "VALUES (%s, %s, %s)",
                    [
                        (like.created_at, user_ids[like.user_idx], remix_ids[like.remix_idx])
                        for like in dataset.likes
                    ],
                )

                comment_ids: list[int] = []
                for comment in dataset.comments:
                    parent_id = (
                        comment_ids[comment.parent_idx]
                        if comment.parent_idx is not None
                        else None
                    )
                    cur.execute(
                        "INSERT INTO comments "
                        "(text, created_at, user_id, remix_id, parent_id) "
                        "VALUES (%s, %s, %s, %s, %s) RETURNING id",
                        (
                            comment.text,
                            comment.created_at,
                            user_ids[comment.user_idx],
                            remix_ids[comment.remix_idx],
                            parent_id,
                        ),
                    )
                    comment_ids.append(cur.fetchone()[0])

                _insert_many(
                    cur,
                    "INSERT INTO chart (remix_id, place, views) VALUES (%s, %s, %s)",
                    [
                        (remix_ids[c.remix_idx], c.place, c.views)
                        for c in dataset.chart
                    ],
                )

    return table_counts(dsn)


def table_counts(dsn: str) -> dict[str, int]:
    tables = (
        "singers",
        "albums",
        "users",
        "remixers",
        "remixes",
        "playlists",
        "tags",
        "playlist_remix",
        "remix_tag",
        "views",
        "chart",
        "comments",
        "likes",
    )
    result: dict[str, int] = {}
    with psycopg.connect(dsn) as conn:
        for table in tables:
            row = conn.execute(f"SELECT count(*) FROM {table}").fetchone()
            result[table] = int(row[0]) if row else 0
    return result
