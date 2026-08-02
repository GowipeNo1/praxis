import os

from notion_client import Client
from notion_client.errors import APIResponseError

_client = None


def get_client():
    global _client
    if _client is None:
        _client = Client(auth=os.environ["NOTION_TOKEN"])
    return _client


def get_existing_urls(db_id: str) -> set[str]:
    client, seen, cursor = get_client(), set(), None
    while True:
        resp = client.databases.query(
            database_id=db_id, page_size=100, **({"start_cursor": cursor} if cursor else {})
        )
        for page in resp["results"]:
            url = page["properties"].get("URL", {}).get("url", "")
            if url:
                seen.add(url)
        if not resp["has_more"]:
            break
        cursor = resp["next_cursor"]
    return seen


def push_item(db_id: str, item: dict) -> bool:
    props = {
        "Name": {"title": [{"text": {"content": item.get("name", "")[:100]}}]},
        "URL": {"url": item.get("url")},
        "Source": {"select": {"name": item.get("source", "Unknown")}},
        "Date Found": {"date": {"start": item.get("date_found")}},
        "Status": {"select": {"name": "New"}},
        "DPIIT Recognised": {"checkbox": bool(item.get("dpiit_recognised"))},
        "State": {"rich_text": [{"text": {"content": item.get("state") or ""}}]},
        "Sectors": {
            "multi_select": [{"name": s[:100]} for s in (item.get("sectors") or [])]
        },
    }
    if item.get("ai_score") is not None:
        props["AI Score"] = {"number": item["ai_score"]}
    if item.get("ai_summary"):
        props["Summary"] = {"rich_text": [{"text": {"content": item["ai_summary"][:2000]}}]}
    if item.get("ai_notes"):
        props["Notes"] = {"rich_text": [{"text": {"content": item["ai_notes"][:2000]}}]}

    try:
        get_client().pages.create(parent={"database_id": db_id}, properties=props)
        return True
    except APIResponseError as e:
        print(f"[notion] Push failed: {e}")
        return False


def sync(db_id: str, items: list[dict]) -> tuple[int, int]:
    existing = get_existing_urls(db_id)
    added = skipped = 0
    for item in items:
        if item.get("url") in existing:
            skipped += 1
            continue
        if push_item(db_id, item):
            added += 1
            existing.add(item["url"])
        else:
            skipped += 1
    return added, skipped
