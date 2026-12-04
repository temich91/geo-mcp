import sqlite3
from pathlib import Path
from src.utils.paths import *


class DB:
    def __init__(self, path):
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

if __name__ == "__main__":
    DB_PATH = DATA_DIR / "db/countries.db"
    MARKDOWN_DIR = DATA_DIR / "countries"

    db = DB(DB_PATH)
    db.fill_db(MARKDOWN_DIR)
