import time
from pathlib import Path
import requests
import xml.etree.ElementTree as ET
from src.scraping.plonkit_parser import PlonkitParser
from src.utils.paths import *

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

def scrape_hints(sleep_time: int=10):
    global OUTPUT_DIR, SITEMAP_URL
    country_urls = get_links(SITEMAP_URL)
    print(f"Найдено страниц стран: {len(country_urls)}")

    parser = PlonkitParser(output_path=OUTPUT_DIR)
    for url in country_urls[9:]:
        parser.create_markdown(url)
        time.sleep(sleep_time)


if __name__ == "__main__":
    OUTPUT_DIR = DATA_DIR / "countries"
    SITEMAP_URL = "https://www.plonkit.net/sitemap.xml"
    scrape_hints()
