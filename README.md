# geo-mcp

## Развертывание с нуля

Требования: Python 3.12+ и [uv](https://docs.astral.sh/uv/).

```bash
git clone <URL-репозитория>
cd geo-mcp
uv sync
uv run geo-mcp-bootstrap
```

Команда `geo-mcp-bootstrap`:

1. загружает страницы стран из sitemap Plonk It;
2. сохраняет подсказки в `data/countries/*.md`;
3. пересоздаёт FTS5-базу `data/db/countries.db`.

По умолчанию между запросами выдерживается пауза 10 секунд. Для изменения паузы:

```bash
uv run geo-mcp-bootstrap --sleep 5
```

После этого MCP-сервер запускается командой:

```bash
uv run src/geo_mcp/server.py
```

Для OpenCode конфигурация уже находится в `opencode.json`. Если подсказки уже скачаны, только пересобрать базу можно так:

```bash
uv run geo-mcp-build-db
```

Парсер обращается к внешнему сайту Plonk It, поэтому bootstrap требует интернет-доступа. Файлы `data/` намеренно не входят в Git и создаются при развертывании.
