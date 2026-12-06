"""Полная подготовка проекта: скачать подсказки и собрать локальную БД."""

import argparse
from pathlib import Path

from db.fill_db import DB
from scraping.scrape_hints import scrape_hints
from utils.paths import DATA_DIR


def main():
    parser = argparse.ArgumentParser(description="Развернуть geo-mcp с нуля")
    parser.add_argument("--sleep", type=int, default=10, help="Пауза между запросами к Plonk It")
    parser.add_argument("--output", type=Path, default=DATA_DIR / "countries")
    parser.add_argument("--database", type=Path, default=DATA_DIR / "db/countries.db")
    args = parser.parse_args()

    print("Шаг 1/2: загрузка подсказок Plonk It")
    scrape_hints(output_dir=args.output, sleep_time=args.sleep)
    print("Шаг 2/2: создание SQLite-базы")
    db = DB(args.database)
    db.rebuild(args.output)
    count = db.cursor.execute("SELECT COUNT(*) FROM hints").fetchone()[0]
    db.close()
    print(f"Готово: {count} подсказок записано в {args.database}")


if __name__ == "__main__":
    main()
