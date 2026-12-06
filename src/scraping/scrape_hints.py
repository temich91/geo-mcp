import argparse
import time
from pathlib import Path
import requests
import xml.etree.ElementTree as ET
from scraping.plonkit_parser import PlonkitParser
from utils.paths import *

def get_links(url: str):
    response = requests.get(url)
    root = ET.fromstring(response.content)

    all_urls = [elem.text for elem in root.iter() if elem.tag.endswith("loc")]

    exclude = {
        "https://plonkit.net",
        "https://www.plonkit.net/",
        "https://www.plonkit.net/leaderboard",
        "https://www.plonkit.net/beginners-guide",
        "https://www.plonkit.net/highscores",
        "https://www.plonkit.net/regional",
        "https://www.plonkit.net/tools",
        "https://www.plonkit.net/guide",
        "https://www.plonkit.net/guide-editor",
        "https://www.plonkit.net/map",
        "https://www.plonkit.net/maps",
        "https://www.plonkit.net/top",
        "https://www.plonkit.net/speedruns",
        "https://www.plonkit.net/rules",
        "https://www.plonkit.net/rules-solo",
        "https://www.plonkit.net/rules-assisted",
        "https://www.plonkit.net/submit",
        "https://www.plonkit.net/changelog",
        "https://www.plonkit.net/feedback",
        "https://www.plonkit.net/veteran",
        "https://www.plonkit.net/donate",
        "https://www.plonkit.net/spillover-countries",
    }

    return sorted([
        url for url in all_urls
        if url not in exclude and not url.endswith("/records")
    ])

def scrape_hints(output_dir: Path = DATA_DIR / "countries", sitemap_url: str = "https://www.plonkit.net/sitemap.xml", sleep_time: int = 10):
    country_urls = get_links(sitemap_url)
    print(f"Найдено страниц стран: {len(country_urls)}")

    parser = PlonkitParser(output_path=output_dir)
    for index, url in enumerate(country_urls, start=1):
        print(f"Обработка страницы {index}/{len(country_urls)}: {url}")
        parser.create_markdown(url)
        if index < len(country_urls):
            time.sleep(sleep_time)


def main():
    parser = argparse.ArgumentParser(description="Загрузить подсказки Plonk It в Markdown")
    parser.add_argument("--sleep", type=int, default=10, help="Пауза между запросами в секундах")
    parser.add_argument("--output", type=Path, default=DATA_DIR / "countries")
    parser.add_argument("--sitemap", default="https://www.plonkit.net/sitemap.xml")
    args = parser.parse_args()
    scrape_hints(args.output, args.sitemap, args.sleep)


if __name__ == "__main__":
    main()
