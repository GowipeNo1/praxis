# StartupIndia DeepTech Agent

Monitors the public Startup India directory (`api.startupindia.gov.in`) for newly
registered DPIIT startups in deep-tech sectors (ML, robotics, space tech, semiconductors,
biotech, drones, etc.), scores/summarises each with Gemini, and syncs new entries to Notion.
Runs free on GitHub Actions.

## Setup (< 5 min)

1. `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and fill in:
   - `NOTION_TOKEN` — [Notion integration token](https://www.notion.so/my-integrations)
   - `NOTION_PARENT_PAGE_ID` — page to create the tracking database under (share it with your integration first)
   - `GEMINI_API_KEY` — free tier at [aistudio.google.com](https://aistudio.google.com/apikey)
3. `python setup.py` — creates the Notion database once, prints `NOTION_DATABASE_ID` to add to `.env`
4. `python -m scraper.main` — run once locally to confirm it works
5. Add the three secrets (`NOTION_TOKEN`, `NOTION_DATABASE_ID`, `GEMINI_API_KEY`) to the GitHub repo's
   Settings → Secrets → Actions, so `.github/workflows/scraper.yml` can run on schedule (daily 03:00 UTC)

## Customising scope

Edit `deeptech_sectors` in [config.yaml](config.yaml) — see `SECTOR_IDS` in
[scraper/sources/startupindia.py](scraper/sources/startupindia.py) for the full name→id map available
(add more from the site's Sector filter if you want to widen/narrow beyond the deep-tech curated list).

Edit [profile/context.md](profile/context.md) to tell Gemini what you're actually looking for —
it's blended into every scoring prompt.

## Feedback loop

Mark rows in Notion `Status` as `Saved`/`Interesting` (positive) or `Skip`/`Not relevant` (negative).
There's no automatic Notion→feedback.json sync wired up yet — `ai/memory.py` reads
`data/feedback.json`, but populating it from Notion status changes needs a small script you write
per your Notion workspace layout (query the DB for status-tagged rows, call `save_feedback()`).

## Skipped / not built

- Sheets/Supabase storage backends (`storage.provider` in config.yaml only wires to `notion`)
- Auto feedback sync from Notion back into `data/feedback.json`

Add either if you need them — the templates for both are in the parent `data-scraper-agent` skill.
