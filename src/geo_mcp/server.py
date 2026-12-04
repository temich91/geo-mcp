import logging
import sys
from pathlib import Path
from fastmcp import FastMCP
from src.db.fill_db import DB

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger("geoguessr-mcp")

# Локальная БД, используемая скриптом импорта src/db/fill_db.py
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = BASE_DIR / "data" / "db" / "countries.db"
db = DB(DB_PATH)

mcp = FastMCP("GeoGuessr Assistant")


@mcp.tool()
def search_clues(query: str, stage: str = "country", limit: int = 8) -> str:
    """
    Ищет совпадающие подсказки Plonk It по описанию панорамы в локальной FTS5 базе.

    Аргументы:
    - query: описание панорамы или ключевые признаки. Тексты базы на английском,
      поэтому запрос на английском обычно даст больше совпадений.
    - stage: этап поиска. Допустимые значения:
      'country' — разделы идентификации страны;
      'region' — региональные подсказки;
      'spotlight' — отдельные места и уникальные точки;
      'all' — все разделы.
    - limit: максимальное количество подсказок (по умолчанию 8).
    """
    if stage not in {"country", "region", "spotlight", "all"}:
        return "Недопустимый stage. Используй country, region, spotlight или all."
    if limit < 1:
        return "Параметр limit должен быть больше нуля."

    logger.info(f"Поиск в БД: query='{query}', stage='{stage}'")
    results = db.search_hints(description=query, limit=limit * 3 if stage != "all" else limit)
    if stage != "all":
        markers = {
            "country": ("identif", "country"),
            "region": ("regional", "region", "province"),
            "spotlight": ("spotlight", "specific", "location"),
        }[stage]
        results = [
            item for item in results
            if any(marker in item["section"].casefold() for marker in markers)
        ][:limit]

    if not results:
        return (
            f"По запросу '{query}' на этапе '{stage}' ничего не найдено. "
            "Попробуй упростить запрос до 1-2 базовых английских слов (например, 'pole' вместо 'striped wooden pole')."
        )

    formatted = []
    for item in results:
        formatted.append(
            f"### Страна: {item['country']} (раздел: {item['section']}; rowid: {item['rowid']})\n"
            f"{item['hint']}"
        )

    return "\n\n---\n\n".join(formatted)


@mcp.tool()
def get_country_stage_guide(country: str, stage: str = "region") -> str:
    """
    Возвращает все сохранённые подсказки для конкретной страны на выбранном этапе.
    Используй, когда страна уже определена и нужно угадать регион или проверить конкретные точки.

    Аргументы:
    - country: название страны на АНГЛИЙСКОМ языке (например: 'Brazil', 'Japan', 'Russia').
    - stage: этап ('country', 'region' или 'spotlight').
    """
    logger.info(f"Запрос гайда по стране: country='{country}', stage='{stage}'")
    if stage not in {"country", "region", "spotlight", "all"}:
        return "Недопустимый stage. Используй country, region, spotlight или all."
    rows = db.cursor.execute(
        "SELECT section, hint FROM hints WHERE country = ? ORDER BY rowid",
        (country,),
    ).fetchall()
    if stage != "all":
        markers = {
            "country": ("identif", "country"),
            "region": ("regional", "region", "province"),
            "spotlight": ("spotlight", "specific", "location"),
        }[stage]
        rows = [row for row in rows if any(m in row[0].casefold() for m in markers)]

    if not rows:
        return f"В базе нет данных для страны '{country}' на этапе '{stage}'."

    grouped = {}
    for section, hint in rows:
        grouped.setdefault(section, []).append(f"- {hint}")
    guide = "\n\n".join(
        f"### {section}\n" + "\n".join(hints)
        for section, hints in grouped.items()
    )
    return f"## Гайд по {country} ({stage}):\n\n{guide}"


@mcp.resource("geoguessr://available-countries")
def list_available_countries() -> str:
    """Возвращает список всех стран, которые загружены в локальную базу SQLite."""
    rows = db.cursor.execute("SELECT DISTINCT country FROM hints ORDER BY country").fetchall()
    if not rows:
        return "База данных пока пуста."
    return "Страны в базе:\n" + ", ".join(r[0] for r in rows)

@mcp.prompt()
def geoguessr_coach() -> str:
    """Системная инструкция для модели в OpenCode на время игры в GeoGuessr."""
    return """Ты — экспертный помощник для игры в GeoGuessr. Твоя задача — помогать пользователю определять страну и точный регион по описаниям панорамы, используя ТОЛЬКО инструменты этого MCP-сервера.

Алгоритм работы в каждом раунде:
1. Переведи визуальные детали пользователя (столбы, номера, разметку, солнце, архитектуру, природу) на английский язык и вызови `search_clues` с `stage='country'`.
2. Опирайся строго на то, что вернула база! Не выдумывай признаки из головы. Если вариантов несколько — задай 1-2 коротких наводящих вопроса (например: «Какого цвета номера спереди и сзади?», «Есть ли отражатели на столбиках?»).
3. Как только страна определена — вызови `get_country_stage_guide` с `stage='region'` (и при необходимости `stage='spotlight'`), чтобы помочь выбрать точный регион или город."""

def main():
    mcp.run()


if __name__ == "__main__":
    main()
