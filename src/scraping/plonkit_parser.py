"""
Парсер текстового содержимого одной страницы гайда на страну с https://www.plonkit.net/
"""
import os.path
import re
import bs4
import requests
import json
import time
from src.utils.paths import *

def remove_brackets(text: str) -> str:
    return re.sub(r"\s*\([^()]*\)", "", text)

class PlonkitParser:
    def __init__(self, output_path: Path):
        self.output_path = output_path
        self._create_output_dir()
        self.output_path = output_path

    def _create_output_dir(self):
        if not os.path.exists(self.output_path):
            os.mkdir(self.output_path)

    def _get_hints_data(self, url):
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
        }
        response = None
        for attempt in range(4):
            print(f"Запрос {url}: попытка {attempt + 1}/4, таймаут 30 сек.")
            try:
                response = requests.get(url, headers=headers, timeout=30)
            except requests.exceptions.RequestException as error:
                if attempt == 3:
                    print(f"Запрос {url} не удался после 4 попыток: {error}")
                    raise
                wait_seconds = 10 * (2 ** attempt)
                print(
                    f"Сетевая ошибка при запросе {url} "
                    f"(попытка {attempt + 1}/4): {error}. "
                    f"Повтор через {wait_seconds} сек."
                )
                time.sleep(wait_seconds)
                continue

            response_preview = response.content[:20000].lower()
            is_rate_limited = (
                response.status_code == 429
                or b"1015" in response_preview
            )
            if not is_rate_limited:
                response.raise_for_status()
                break
            if attempt == 3:
                print(f"Ограничение запросов не снято после 4 попыток: {url}")
                raise requests.HTTPError(
                    f"Ограничение запросов (Error 1015) сохраняется для {url}",
                    response=response,
                )
            retry_after = response.headers.get("Retry-After")
            try:
                wait_seconds = int(retry_after) if retry_after else 60 * (2 ** attempt)
            except ValueError:
                wait_seconds = 60 * (2 ** attempt)
            print(
                f"Лимит запросов для {url} "
                f"(попытка {attempt + 1}/4); повтор через {wait_seconds} сек."
            )
            time.sleep(wait_seconds)

        page_soup = bs4.BeautifulSoup(response.content, features="lxml")
        data_soup = page_soup.find("script", id="__PRELOADED_DATA__")
        if data_soup is None:
            title = page_soup.title.get_text(strip=True) if page_soup.title else "без заголовка"
            raise ValueError(
                f"На странице {response.url} не найден script#__PRELOADED_DATA__. "
                f"HTTP {response.status_code}, title: {title}. "
            )

        data_json = json.loads(data_soup.get_text(strip=True))
        if data_json.get("success") not in (True, "true"):
            raise ValueError(f"Ошибка загрузки данных страницы {url}: success={data_json.get('success')!r}")
        return data_json["data"]

    def _get_metadata(self, data) -> dict:
        return {
            "Country": data["public"]["title"],
            "Code": data["public"]["code"]
        }

    def _get_hints(self, data):
        hints = {}
        for step in data["public"]["steps"]:
            if step["kind"] != "tip":
                continue
            hints[step["title"]] = []
            for item in step["items"]:
                if item["kind"] == "tip":
                    descriptions = (remove_brackets(desc) for desc in item["data"]["text"])
                    hints[step["title"]].extend(descriptions)

        return hints

    def create_markdown(self, url):
        data = self._get_hints_data(url)

        lines = []
        lines.append("---")
        for k, v in self._get_metadata(data).items():
            lines.append(f"{k}: {v}")
        lines.append("---\n")

        hints = self._get_hints(data)
        for hint_title, hint_list in hints.items():
            lines.append(f"## {hint_title}")
            for hint in hint_list:
                clean_hint = " ".join(hint.split())
                lines.append(f"- {clean_hint}")
            lines.append("")

        filename = f"{data['public']['slug']}.md"

        with open(self.output_path / filename, "w", encoding="utf-8") as file:
            file.write("\n".join(lines))
