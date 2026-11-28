"""
Парсер текстового содержимого одной страницы гайда на страну с https://www.plonkit.net/
"""
import os.path
import re
import bs4
import requests
import json
from utils.paths import *

def remove_brackets(text: str) -> str:
    return re.sub(r"\s*\([^()]*\)", "", text)

class PlonkitParser:
    def __init__(self, url: str, output_path: Path):
        self.url = url
        self.output_path = output_path
        self._create_output_dir()
        self.output_path = output_path
        self.data = self._get_hints_data()

    def _create_output_dir(self):
        if not os.path.exists(self.output_path):
            os.mkdir(self.output_path)

    def _get_hints_data(self):
        response = requests.get(self.url).text
        page_soup = bs4.BeautifulSoup(response, features="lxml")
        data_soup = page_soup.find("script", id="__PRELOADED_DATA__")
        data_json = json.loads(data_soup.text.strip())
        if data_json["success"] != "true":
            assert f"Ошибка загрузки страницы {self.url}"
        return data_json["data"]

    def _get_metadata(self) -> dict:
        return {
            "Country": self.data["public"]["title"],
            "Code": self.data["public"]["code"]
        }

    def _get_hints(self):
        hints = {}
        for step in self.data["public"]["steps"]:
            if step["kind"] != "tip":
                continue
            hints[step["title"]] = []
            for item in step["items"]:
                if item["kind"] == "tip":
                    descriptions = (remove_brackets(desc) for desc in item["data"]["text"])
                    hints[step["title"]].extend(descriptions)

        return hints

    def create_markdown(self):
        lines = []
        lines.append("---")
        for k, v in self._get_metadata().items():
            lines.append(f"{k}: {v}")
        lines.append("---\n")

        hints = self._get_hints()
        for hint_title, hint_list in hints.items():
            lines.append(f"## {hint_title}")
            for hint in hint_list:
                # Очищаем внутренние переносы внутри одной подсказки, чтобы не ломать список
                clean_hint = " ".join(hint.split())
                lines.append(f"- {clean_hint}")
            lines.append("")

        filename = f"{self.data['public']['slug']}.md"

        with open(self.output_path / filename, "w", encoding="utf-8") as file:
            file.write("\n".join(lines))
