# geo-mcp

`geo-mcp` — локальный MCP-сервер-помощник для GeoGuessr. Он ищет признаки на панораме в локальной полнотекстовой SQLite-базе и возвращает подсказки Plonk It по стране, региону или конкретной локации.

Сервер предоставляет `search_clues`, `get_country_stage_guide`, ресурс `geoguessr://available-countries` и prompt `geoguessr_coach`.

## Как это устроено

```text
Plonk It sitemap/pages → Markdown → SQLite FTS5 → FastMCP через stdio
                                             ├→ Codex
                                             └→ OpenCode
```

Сервер работает локально через `stdio`, поэтому отдельный HTTP-порт для него не нужен.

## Развертывание с нуля

Требования: Python 3.12+, [uv](https://docs.astral.sh/uv/) и интернет-доступ к `plonkit.net`.

```bash
git clone <URL-репозитория>
cd geo-mcp
uv sync
uv run geo-mcp-bootstrap
```

`geo-mcp-bootstrap` загружает страницы стран из sitemap Plonk It, сохраняет их в `data/countries/*.md` и пересоздаёт базу `data/db/countries.db`. Между запросами по умолчанию выдерживается пауза 10 секунд:

```bash
uv run geo-mcp-bootstrap --sleep 5
```

Каталог `data/` создаётся при развертывании и не хранится в Git. Полный bootstrap может занять время из-за пауз и ограничений сайта.

## Отдельные команды

```bash
uv run geo-mcp-scrape --sleep 10  # скачать/обновить Markdown-подсказки
uv run geo-mcp-build-db           # пересобрать только SQLite-базу
uv run src/geo_mcp/server.py      # запустить MCP-сервер вручную
uv run python -m compileall -q src # проверить синтаксис
```

## Подключение к OpenCode

В репозитории есть `opencode.json`. Перед запуском замените `/path/to/geo-mcp/` на фактический абсолютный путь к проекту:

```json
{
  "$schema": "https://opencode.ai",
  "mcp": {
    "geo-mcp": {
      "type": "local",
      "command": [
        "uv", "--directory", "/path/to/geo-mcp/",
        "run", "src/geo_mcp/server.py"
      ],
      "enabled": true
    }
  }
}
```

После изменения конфигурации перезапустите OpenCode или перезагрузите MCP-сервер. Пример запроса в чате:

```text
Помоги определить страну по описанию панорамы: белые номера, деревянные столбы,
правостороннее движение и горный рельеф. Используй инструменты geo-mcp.
```

## Подключение к Codex

Для Codex используется `.codex/config.toml`:

```toml
[mcp_servers.geomcp]
command = "/path/to/geo-mcp/.venv/bin/python"
args = ["/path/to/geo-mcp/src/geo_mcp/server.py"]
```

Замените `/path/to/geo-mcp/` на фактический путь проекта. Окружение должно быть создано командой `uv sync`, после чего перезапустите Codex или обновите список MCP-серверов.

Пример запроса:

```text
Используй geo-mcp как тренера GeoGuessr. Я вижу желтые задние номера,
бетонные столбы и тропическую растительность. Сначала определи вероятную страну,
затем задай один уточняющий вопрос.
```

Для точного поиска описывайте тип столбов, разметку, номера, знаки, растительность, архитектуру и рельеф.

## Обновление базы

Для полного обновления данных повторите:

```bash
uv run geo-mcp-bootstrap
```

Bootstrap пересоздаёт базу заново, поэтому старые записи не дублируются. Если сайт ограничивает запросы, увеличьте `--sleep` и запустите команду снова.

Не добавляйте реальные локальные пути, токены или персональные настройки в Git. В конфигурационных файлах репозитория оставлен безопасный пример `/path/to/geo-mcp/`.
