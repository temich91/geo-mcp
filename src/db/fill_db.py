import sqlite3
import argparse
from pathlib import Path
from utils.paths import *


class DB:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.cursor = self.connection.cursor()
        self.create_db()

    def create_db(self):
        existing = self.cursor.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'hints'"
        ).fetchone()
        if existing and "id UNINDEXED" in existing[0]:
            self.cursor.execute("DROP TABLE hints")
        self.cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS hints USING fts5(
                country UNINDEXED,
                section UNINDEXED,
                hint
            );
        """)
        self.connection.commit()

    def fill_db(self, markdown_path: Path):
        """Загружает подсказки из Markdown, по одной строке на запись."""
        rows = []
        for md in sorted(Path(markdown_path).glob("*.md")):
            country = None
            current_section = None
            in_metadata_box = False

            for line in md.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if stripped == "---":
                    in_metadata_box = not in_metadata_box
                    continue
                if in_metadata_box and stripped.startswith("Country:"):
                    country = stripped.partition(":")[2].strip().strip("\"'")
                    continue
                if stripped.startswith("## "):
                    current_section = stripped[3:].strip()
                    continue
                if stripped.startswith("- ") and country and current_section:
                    hint = stripped[2:].strip()
                    if hint:
                        rows.append((country, current_section, hint))

            if country is None:
                raise ValueError(f"В {md} не найдено поле Country в YAML front matter")

        if rows:
            self.cursor.executemany(
                "INSERT INTO hints (country, section, hint) VALUES (?, ?, ?)",
                rows,
            )
        self.connection.commit()

    def rebuild(self, markdown_path: Path):
        self.cursor.execute("DROP TABLE IF EXISTS hints")
        self.create_db()
        self.fill_db(markdown_path)

    def search_hints(self, description: str, limit: int = 20) -> list[dict]:
        """Находит наиболее релевантные подсказки по текстовому описанию панорамы.

        Запрос разбивается на слова и объединяется через OR, чтобы вернуть совпадения
        даже при частичном пересечении с формулировкой подсказки.
        """
        terms = [term.replace('"', '""') for term in description.split() if term.strip()]
        if not terms:
            return []
        if limit < 1:
            raise ValueError("limit должен быть положительным числом")

        match_query = " OR ".join(f'"{term}"' for term in terms)
        self.cursor.execute(
            """
            SELECT rowid, country, section, hint, rank
            FROM hints
            WHERE hint MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (match_query, limit),
        )
        return [
            {"rowid": row[0], "country": row[1], "section": row[2], "hint": row[3], "rank": row[4]}
            for row in self.cursor.fetchall()
        ]

    def close(self):
        self.connection.close()

def main():
    parser = argparse.ArgumentParser(description="Создать SQLite FTS-базу из Markdown-подсказок")
    parser.add_argument("--source", type=Path, default=DATA_DIR / "countries")
    parser.add_argument("--database", type=Path, default=DATA_DIR / "db/countries.db")
    args = parser.parse_args()
    db = DB(args.database)
    db.rebuild(args.source)
    count = db.cursor.execute("SELECT COUNT(*) FROM hints").fetchone()[0]
    db.close()
    print(f"База создана: {args.database} ({count} подсказок)")


if __name__ == "__main__":
    main()
