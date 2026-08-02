"""
Startup India public directory — DPIIT-recognised startups filtered to deep-tech sectors.
Method: POST to the site's own public search API (no auth required).
Confirmed live: https://api.startupindia.gov.in/sih/api/noauth/search/profiles
"""
import time
from datetime import datetime, timezone

import requests
import yaml
from pathlib import Path

API_URL = "https://api.startupindia.gov.in/sih/api/noauth/search/profiles"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Origin": "https://www.startupindia.gov.in",
    "Referer": "https://www.startupindia.gov.in/content/sih/en/search.html",
}

# Sector name -> Startup India sector ObjectId, scraped from the live filter panel.
# Only the deep-tech-relevant subset is kept here; extend as needed.
SECTOR_IDS = {
    "Machine Learning": "5f48ce5f2a9bb065cdfa1798",
    "Data Science": "5f48ce5f2a9bb065cdfa179c",
    "Big Data": "5f48ce5f2a9bb065cdfa179b",
    "NLP": "5f48ce5f2a9bb065cdfa1799",
    "Natural Language Processing": "5f48ce5f2a9bb065cdfa183f",
    "Robotics": "5f48ce5f2a9bb065cdfa1787",
    "Robotics Technology": "5f48ce5f2a9bb065cdfa181a",
    "Robotics Application": "5f48ce5f2a9bb065cdfa181b",
    "Space Technology": "5f8433cb5874226324bd45fc",
    "Semiconductor": "5f48ce5f2a9bb065cdfa17e1",
    "Biotechnology": "5f48ce5f2a9bb065cdfa17e7",
    "Drones": "5f48ce5f2a9bb065cdfa1793",
    "3d printing": "5f48ce5f2a9bb065cdfa17e3",
    "Electronics / Instrumentation": "5f48ce5f2a9bb065cdfa176f",
    "Embedded": "5f48ce5f2a9bb065cdfa17e0",
    "Cyber Security": "5f48ce5f2a9bb065cdfa181d",
    "Bitcoin and Blockchain": "5f48ce5f2a9bb065cdfa17d9",
    "Assistance Technology": "61261fa118746c467b35678f",
}


def _config():
    return yaml.safe_load((Path(__file__).parent.parent.parent / "config.yaml").read_text())


def fetch() -> list[dict]:
    config = _config()
    wanted = config.get("deeptech_sectors", [])
    max_pages = config.get("max_pages_per_sector", 3)
    sector_ids = [SECTOR_IDS[name] for name in wanted if name in SECTOR_IDS]

    results = []
    for page in range(max_pages):
        body = {
            "query": "",
            "focusSector": False,
            "industries": [],
            "sectors": sector_ids,
            "states": [],
            "cities": [],
            "stages": [],
            "badges": [],
            "roles": ["Startup"],
            "page": page,
            "sort": {"orders": [{"field": "registeredOn", "direction": "DESC"}]},
            "dpiitRecogniseUser": False,
            "internationalUser": False,
        }
        resp = requests.post(API_URL, json=body, headers=HEADERS, timeout=20)
        if resp.status_code != 200:
            break
        content = resp.json().get("content", [])
        if not content:
            break
        results.extend(_normalise(item) for item in content)
        time.sleep(1)

    return results


def _normalise(raw: dict) -> dict:
    return {
        "name": raw.get("name", ""),
        "url": f"https://www.startupindia.gov.in/content/sih/en/profile.Startup.{raw['id']}.html",
        "source": "StartupIndia",
        "date_found": datetime.now(timezone.utc).date().isoformat(),
        "dpiit_recognised": bool(raw.get("dippCertified")),
        "dipp_number": raw.get("dippNumber"),
        "state": raw.get("state"),
        "city": raw.get("city"),
        "sectors": raw.get("sectors") or [],
        "industries": raw.get("industries") or [],
        "stages": raw.get("stages") or [],
        "registered_on": raw.get("registeredOn"),
    }
