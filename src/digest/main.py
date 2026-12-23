import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import yaml

from digest.fetchers import fetch_hacker_news, fetch_rss, safe_fetch
from digest.models import RawItem

CONFIG_FILE = Path(__file__).resolve().parents[2] / "config" / "sources.yaml"


def collect(client: httpx.Client, config: dict, since: datetime) -> list[RawItem]:
    items = []
    for feed in config["rss"]:
        items += safe_fetch(
            feed["name"],
            lambda: fetch_rss(client, feed["name"], feed["url"]),
        )
    hn = config["hacker_news"]
    items += safe_fetch(
        "Hacker News",
        lambda: fetch_hacker_news(client, hn["query"], hn["min_points"], since),
    )
    return [i for i in items if i.published_at and i.published_at >= since]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    config = yaml.safe_load(CONFIG_FILE.read_text(encoding="utf-8"))
    since = datetime.now(timezone.utc) - timedelta(days=config["days"])

    headers = {"User-Agent": "ai-news-digest (student project)"}
    with httpx.Client(timeout=20, follow_redirects=True, headers=headers) as client:
        items = collect(client, config, since)

    if not items:
        raise SystemExit("No items collected. Check the errors above.")

    items.sort(key=lambda i: i.published_at, reverse=True)
    print(f"\n{len(items)} items from the last {config['days']} days. Newest 10:")
    for item in items[:10]:
        print(f"- [{item.source_name}] {item.title}\n  {item.url}")


if __name__ == "__main__":
    main()
