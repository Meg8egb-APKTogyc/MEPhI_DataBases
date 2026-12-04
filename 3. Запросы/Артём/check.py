#!/usr/bin/env python3
"""Чекер для стенда из 10 SQL-заданий.

Сравнивает результат запроса с эталонным SHA-256-хэшем. Эталонные строки
в открытом виде не хранятся и не выводятся.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Sequence

try:
    import psycopg
except ImportError:  # pragma: no cover - подсказка при запуске не тем Python
    sys.stderr.write(
        "Не найден psycopg. Запусти чекер через venv:\n"
        '  "../../.venv/bin/python check.py"\n'
    )
    raise SystemExit(2)


TASKS_TOTAL = 10
MAX_ROWS = 10_000
QUERY_TIMEOUT = "10s"
SESSION_TIMEZONE = "Europe/Moscow"

TABLES = (
    "albums",
    "chart",
    "comments",
    "likes",
    "playlist_remix",
    "playlists",
    "remix_tag",
    "remixes",
    "remixers",
    "singers",
    "tags",
    "users",
    "views",
)


def repo_root() -> Path:
    """Корень репозитория: .../БД."""
    return Path(__file__).resolve().parents[2]


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        values[key] = value
    return values


def connect_db(dsn: str | None = None) -> "psycopg.Connection":
    if dsn:
        conn = psycopg.connect(dsn, autocommit=False)
    else:
        env = dict(os.environ)
        env.update(load_env(repo_root() / ".env"))

        database_url = env.get("DATABASE_URL")
        if database_url:
            conn = psycopg.connect(database_url, autocommit=False)
        else:
            params = {
                "host": env.get("POSTGRES_HOST", "localhost"),
                "port": env.get("POSTGRES_PORT", "5432"),
                "dbname": env.get("POSTGRES_DB", "gachi_remixes"),
                "user": env.get("POSTGRES_USER", "postgres"),
                "password": env.get("POSTGRES_PASSWORD", "postgres"),
            }
            conn = psycopg.connect(**params, autocommit=False)

    conn.read_only = True
    return conn


def canonical_value(value: Any) -> Any:
    """Приводит значение из psycopg к стабильному JSON-представлению."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, Decimal):
        if value.is_nan() or value.is_infinite():
            return str(value)
        text = format(value.normalize(), "f")
        if text in ("-0", "0", "-0.0", "0.0"):
            return 0
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        if re.fullmatch(r"-?\d+", text):
            return int(text)
        return text
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return str(value)
        return canonical_value(Decimal(str(value)))
    if isinstance(value, dt.datetime):
        if value.tzinfo is not None:
            value = value.astimezone(dt.timezone.utc)
        return value.isoformat()
    if isinstance(value, (dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, memoryview):
        return bytes(value).hex()
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).hex()
    if isinstance(value, (list, tuple)):
        return [canonical_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): canonical_value(val) for key, val in sorted(value.items())}
    return str(value)


def result_hash(task_id: str, rows: Iterable[Sequence[Any]], column_count: int) -> str:
    normalized = [[canonical_value(value) for value in row] for row in rows]
    normalized.sort(
        key=lambda row: json.dumps(
            row, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
    )
    payload = {
        "columns": column_count,
        "rows": normalized,
    }
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{task_id}\n{blob}".encode("utf-8")).hexdigest()


def dataset_fingerprint(conn: "psycopg.Connection") -> str:
    parts = []
    for table in TABLES:
        count = conn.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
        parts.append(f"{table}={count}")
    conn.rollback()
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def strip_leading_comments(sql: str) -> str:
    index = 0
    length = len(sql)
    while index < length:
        if sql[index].isspace():
            index += 1
        elif sql.startswith("--", index):
            newline = sql.find("\n", index)
            index = length if newline == -1 else newline + 1
        elif sql.startswith("/*", index):
            depth = 1
            index += 2
            while index < length and depth:
                if sql.startswith("/*", index):
                    depth += 1
                    index += 2
                elif sql.startswith("*/", index):
                    depth -= 1
                    index += 2
                else:
                    index += 1
        else:
            break
    return sql[index:]


def only_comments(text: str) -> bool:
    index = 0
    length = len(text)
    while index < length:
        if text[index].isspace():
            index += 1
        elif text.startswith("--", index):
            newline = text.find("\n", index)
            index = length if newline == -1 else newline + 1
        elif text.startswith("/*", index):
            depth = 1
            index += 2
            while index < length and depth:
                if text.startswith("/*", index):
                    depth += 1
                    index += 2
                elif text.startswith("*/", index):
                    depth -= 1
                    index += 2
                else:
                    index += 1
        else:
            return False
    return True


def top_level_semicolons(sql: str) -> list[int]:
    """Возвращает позиции ';' вне строк, кавычек и комментариев."""
    positions: list[int] = []
    index = 0
    length = len(sql)
    state = "normal"
    block_depth = 0
    dollar_tag = ""

    while index < length:
        char = sql[index]

        if state == "normal":
            if char == "'":
                state = "single"
                index += 1
            elif char == '"':
                state = "double"
                index += 1
            elif sql.startswith("--", index):
                state = "line_comment"
                index += 2
            elif sql.startswith("/*", index):
                state = "block_comment"
                block_depth = 1
                index += 2
            elif char == "$":
                match = re.match(r"\$[A-Za-z_0-9]*\$", sql[index:])
                if match:
                    dollar_tag = match.group(0)
                    state = "dollar"
                    index += len(dollar_tag)
                else:
                    index += 1
            elif char == ";":
                positions.append(index)
                index += 1
            else:
                index += 1

        elif state == "single":
            if char == "'":
                if index + 1 < length and sql[index + 1] == "'":
                    index += 2
                else:
                    state = "normal"
                    index += 1
            else:
                index += 1

        elif state == "double":
            if char == '"':
                if index + 1 < length and sql[index + 1] == '"':
                    index += 2
                else:
                    state = "normal"
                    index += 1
            else:
                index += 1

        elif state == "line_comment":
            if char == "\n":
                state = "normal"
            index += 1

        elif state == "block_comment":
            if sql.startswith("/*", index):
                block_depth += 1
                index += 2
            elif sql.startswith("*/", index):
                block_depth -= 1
                index += 2
                if block_depth == 0:
                    state = "normal"
            else:
                index += 1

        elif state == "dollar":
            if sql.startswith(dollar_tag, index):
                index += len(dollar_tag)
                state = "normal"
            else:
                index += 1

    return positions


def validate_single_statement(sql: str) -> tuple[bool, str | None]:
    semicolons = top_level_semicolons(sql)
    if len(semicolons) > 1:
        return False, "в файле должно быть ровно одно SQL-выражение"
    if len(semicolons) == 1 and not only_comments(sql[semicolons[0] + 1 :]):
        return False, "после ';' есть ещё SQL-код"
    return True, None


def run_query(
    conn: "psycopg.Connection", sql: str
) -> tuple[list[tuple[Any, ...]], int]:
    try:
        conn.execute(f"SET LOCAL statement_timeout = '{QUERY_TIMEOUT}'")
        conn.execute(f"SET LOCAL TIME ZONE '{SESSION_TIMEZONE}'")
        cursor = conn.execute(sql)
        rows = cursor.fetchmany(MAX_ROWS + 1)
        if len(rows) > MAX_ROWS:
            raise RuntimeError(
                f"запрос вернул больше {MAX_ROWS} строк; результат слишком большой"
            )
        column_count = len(cursor.description) if cursor.description else 0
        return [tuple(row) for row in rows], column_count
    finally:
        conn.rollback()


def short_error(exc: Exception) -> str:
    text = str(exc).strip().splitlines()
    message = text[0] if text else exc.__class__.__name__
    return message[:400]


def find_solution(directory: Path, task_number: int) -> Path | None:
    for name in (f"{task_number:02d}.sql", f"{task_number}.sql"):
        candidate = directory / name
        if candidate.is_file():
            return candidate
    return None


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Проверка 10 SQL-заданий по захешированным эталонам."
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="папка с файлами 01.sql … 10.sql (по умолчанию — папка чекера)",
    )
    parser.add_argument(
        "--task",
        type=int,
        choices=range(1, TASKS_TOTAL + 1),
        metavar="N",
        help="проверить только задание N (1–10)",
    )
    parser.add_argument(
        "--dsn",
        help="строка подключения PostgreSQL; по умолчанию берётся из .env",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="показывать количество строк и столбцов в вашем результате",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    directory = args.dir.expanduser().resolve()
    expected_path = Path(__file__).resolve().parent / "expected.json"

    if not expected_path.is_file():
        print(f"Ошибка: не найден файл с эталонами: {expected_path}")
        return 2

    try:
        expected = json.loads(expected_path.read_text(encoding="utf-8"))
        expected_tasks: dict[str, dict[str, str]] = expected["tasks"]
    except (OSError, ValueError, KeyError) as exc:
        print(f"Ошибка: не удалось прочитать {expected_path}: {exc}")
        return 2

    if not directory.is_dir():
        print(f"Ошибка: папка с решениями не найдена: {directory}")
        return 2

    numbers = [args.task] if args.task else list(range(1, TASKS_TOTAL + 1))

    try:
        conn = connect_db(args.dsn)
    except Exception as exc:
        print(f"Ошибка подключения к PostgreSQL: {short_error(exc)}")
        return 2

    expected_fingerprint = expected.get("dataset_fingerprint")
    if expected_fingerprint:
        try:
            actual_fingerprint = dataset_fingerprint(conn)
            if actual_fingerprint != expected_fingerprint:
                print(
                    "[!] Внимание: данные в БД отличаются от тех, для которых "
                    "посчитаны хэши. Результаты могут быть неверными."
                )
        except Exception as exc:
            conn.rollback()
            print(f"[!] Не удалось проверить отпечаток данных: {short_error(exc)}")

    passed = 0
    failed = 0
    missing = 0

    for number in numbers:
        task_id = f"{number:02d}"
        solution_path = find_solution(directory, number)

        if solution_path is None:
            missing += 1
            print(f"[--] Задание {task_id}: решение не найдено")
            continue

        try:
            sql = solution_path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            failed += 1
            print(f"[FAIL] Задание {task_id}: не удалось прочитать файл: {exc}")
            continue

        body = strip_leading_comments(sql)
        if not body.strip():
            missing += 1
            print(f"[--] Задание {task_id}: файл не содержит запроса")
            continue

        if not re.match(r"(?is)^(SELECT|WITH)\b", body):
            failed += 1
            print(f"[FAIL] Задание {task_id}: запрос должен начинаться с SELECT или WITH")
            continue

        valid, message = validate_single_statement(sql)
        if not valid:
            failed += 1
            print(f"[FAIL] Задание {task_id}: {message}")
            continue

        try:
            rows, column_count = run_query(conn, sql)
        except Exception as exc:
            conn.rollback()
            failed += 1
            print(f"[FAIL] Задание {task_id}: ошибка SQL: {short_error(exc)}")
            continue

        actual_hash = result_hash(task_id, rows, column_count)
        expected_hash = expected_tasks.get(task_id, {}).get("hash")

        if expected_hash and actual_hash == expected_hash:
            passed += 1
            print(f"[OK]   Задание {task_id}")
            if args.verbose:
                print(f"       строк: {len(rows)}, столбцов: {column_count}")
        else:
            failed += 1
            print(f"[FAIL] Задание {task_id}: результат не совпадает с эталоном")
            if args.verbose:
                print(f"       получено строк: {len(rows)}, столбцов: {column_count}")

    conn.close()

    total = len(numbers)
    print()
    print(f"Итог: пройдено {passed} из {total}.")
    if failed:
        print(f"Провалено: {failed}.")
    if missing:
        print(f"Не сдано: {missing}.")

    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
