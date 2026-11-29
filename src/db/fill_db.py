import sqlite3
from pathlib import Path
from src.utils.paths import *


class DB:
    def __init__(self, path):
        self.connection = sqlite3.connect(path)
        self.cursor = self.connection.cursor()
        self.create_db()

    def create_db(self):
        self.cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS hints USING fts5(
                id UNINDEXED,
                country UNINDEXED,
                section UNINDEXED,
                hint
            );
        """)
        self.connection.commit()

    def fill_db(self, markdown_path: Path):
        """Загружает данные из .md файла страны, храня каждую подсказку в отдельной записи"""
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
                        rows.append((len(rows) + 1, country, current_section, hint))

            if country is None:
                raise ValueError(f"В {md} не найдено поле Country в YAML front matter")

        self.cursor.executemany(
            "INSERT INTO hints (id, country, section, hint) VALUES (?, ?, ?, ?)",
            rows,
        )
        self.connection.commit()

if __name__ == "__main__":
    DB_PATH = DATA_DIR / "db/countries.db"
    MARKDOWN_DIR = DATA_DIR / "countries"

    db = DB(DB_PATH)
    db.fill_db(MARKDOWN_DIR)
