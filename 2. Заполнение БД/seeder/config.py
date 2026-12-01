from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BASE_DIR / ".env", override=True)

SCHEMA_PATH = BASE_DIR / "01_schema.sql"
CACHE_DIR = BASE_DIR / ".seeder_cache"
FALLBACK_PATH = BASE_DIR / "seeder" / "datasets" / "fallback.json"
MUSICBRAINZ_CACHE = CACHE_DIR / "musicbrainz.json"
ITUNES_CACHE = CACHE_DIR / "itunes.json"

USER_AGENT = "gachi-remixes-seeder/1.0 (educational MEPHI database project)"


def db_dsn(explicit: str | None = None) -> str:
    if explicit:
        return explicit

    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "postgres")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    database = os.getenv("POSTGRES_DB", "gachi_remixes")

    return (
        f"postgresql://{quote(user, safe='')}:{quote(password, safe='')}"
        f"@{host}:{port}/{quote(database, safe='')}"
    )


def ensure_cache_dir() -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR
