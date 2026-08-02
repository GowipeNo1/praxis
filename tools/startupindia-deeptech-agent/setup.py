"""One-time Notion database creation. Run: python setup.py"""
import os
from dotenv import load_dotenv
from notion_client import Client

load_dotenv()


def main():
    token = os.environ["NOTION_TOKEN"]
    parent_page_id = os.environ["NOTION_PARENT_PAGE_ID"]
    client = Client(auth=token)

    db = client.databases.create(
        parent={"type": "page_id", "page_id": parent_page_id},
        title=[{"type": "text", "text": {"content": "StartupIndia DeepTech Watch"}}],
        properties={
            "Name": {"title": {}},
            "URL": {"url": {}},
            "Source": {"select": {}},
            "Date Found": {"date": {}},
            "Status": {
                "select": {
                    "options": [
                        {"name": "New", "color": "blue"},
                        {"name": "Saved", "color": "green"},
                        {"name": "Interesting", "color": "green"},
                        {"name": "Shortlisted", "color": "purple"},
                        {"name": "Skip", "color": "gray"},
                        {"name": "Not relevant", "color": "red"},
                    ]
                }
            },
            "DPIIT Recognised": {"checkbox": {}},
            "State": {"rich_text": {}},
            "Sectors": {"multi_select": {}},
            "AI Score": {"number": {}},
            "Summary": {"rich_text": {}},
            "Notes": {"rich_text": {}},
        },
    )
    print(f"Created database: {db['id']}")
    print("Add this to your .env as NOTION_DATABASE_ID")


if __name__ == "__main__":
    main()
