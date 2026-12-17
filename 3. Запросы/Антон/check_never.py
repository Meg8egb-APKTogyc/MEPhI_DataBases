#!/usr/bin/env python3
"""Проверка трёх вариантов решения задания 07 («никогда не»)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Sequence

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

import check  # noqa: E402

TASK_ID = "07"
VARIANTS = ("07.sql", "07_alt1.sql", "07_alt2.sql")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Проверка вариантов решения задания 07."
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=BASE_DIR,
        help="папка с файлами 07.sql, 07_alt1.sql, 07_alt2.sql",
    )
    parser.add_argument(
        "--dsn",
        help="строка подключения PostgreSQL; по умолчанию берётся из .env",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    directory = args.dir.expanduser().resolve()
    expected_path = BASE_DIR / "expected.json"

    if not expected_path.is_file():
        print(f"Ошибка: не найден файл с эталонами: {expected_path}")
        return 2

    try:
        expected = json.loads(expected_path.read_text(encoding="utf-8"))
        expected_hash = expected["tasks"][TASK_ID]["hash"]
    except (OSError, ValueError, KeyError) as exc:
        print(f"Ошибка: не удалось прочитать {expected_path}: {exc}")
        return 2

    if not directory.is_dir():
        print(f"Ошибка: папка с решениями не найдена: {directory}")
        return 2

    try:
        conn = check.connect_db(args.dsn)
    except Exception as exc:
        print(f"Ошибка подключения к PostgreSQL: {check.short_error(exc)}")
        return 2

    passed = 0
    failed = 0
    missing = 0

    try:
        for name in VARIANTS:
            path = directory / name
            if not path.is_file():
                missing += 1
                print(f"[--] {name}: файл не найден")
                continue

            try:
                sql = path.read_text(encoding="utf-8-sig")
            except OSError as exc:
                failed += 1
                print(f"[FAIL] {name}: не удалось прочитать файл: {exc}")
                continue

            body = check.strip_leading_comments(sql)
            if not body.strip():
                missing += 1
                print(f"[--] {name}: файл не содержит запроса")
                continue

            if not re.match(r"(?is)^(SELECT|WITH)\b", body):
                failed += 1
                print(f"[FAIL] {name}: запрос должен начинаться с SELECT или WITH")
                continue

            valid, message = check.validate_single_statement(sql)
            if not valid:
                failed += 1
                print(f"[FAIL] {name}: {message}")
                continue

            try:
                rows, column_count = check.run_query(conn, sql)
            except Exception as exc:
                conn.rollback()
                failed += 1
                print(f"[FAIL] {name}: ошибка SQL: {check.short_error(exc)}")
                continue

            actual_hash = check.result_hash(TASK_ID, rows, column_count)
            if actual_hash == expected_hash:
                passed += 1
                print(f"[OK]   {name}")
            else:
                failed += 1
                print(f"[FAIL] {name}: результат не совпадает с эталоном 07")
    finally:
        conn.close()

    print()
    print(f"Итог: пройдено {passed} из {len(VARIANTS)}.")
    if failed:
        print(f"Провалено: {failed}.")
    if missing:
        print(f"Не сдано: {missing}.")
    return 0 if passed == len(VARIANTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
