import calendar
import html
import logging
import re
from collections.abc import Callable
from datetime import datetime, timezone

import feedparser
import httpx
from pydantic import ValidationError

from digest.models import RawItem

log = logging.getLogger(__name__)

HN_API = "https://hn.algolia.com/api/v1/search_by_date"


def clean_text(text: str, limit: int = 500) -> str:
    """Remove HTML tags and extra spaces, then cut long text."""
    without_tags = re.sub(r"<[^>]+>", " ", text)
    return " ".join(html.unescape(without_tags).split())[:limit]


def build_item(**fields) -> RawItem | None:
    """Make a RawItem. Skip one bad entry instead of losing the whole source."""
    try:
        return RawItem(**fields)
    except ValidationError as error:
        log.warning("Skipped a bad item from %s: %s", fields.get("source_name"), error)
        return None


def parse_rss(content: bytes, source_name: str) -> list[RawItem]:
    feed = feedparser.parse(content)
    if feed.bozo and not feed.entries:
        raise ValueError(f"{source_name} did not return a readable feed")

    items = []
    for entry in feed.entries:
        parsed = entry.get("published_parsed") or entry.get("updated_parsed")
        published = None
        if parsed:
            published = datetime.fromtimestamp(calendar.timegm(parsed), tz=timezone.utc)
        item = build_item(
            source_type="feed",
            source_name=source_name,
            title=entry.get("title", ""),
            url=entry.get("link", ""),
            published_at=published,
            summary=clean_text(entry.get("summary", "")),
        )
        if item:
            items.append(item)
    return items


def fetch_rss(client: httpx.Client, source_name: str, url: str) -> list[RawItem]:
    response = client.get(url)
    response.raise_for_status()
    return parse_rss(response.content, source_name)


def fetch_hacker_news(
    client: httpx.Client, query: str, min_points: int, since: datetime
) -> list[RawItem]:
    params = {
        "query": query,
        "tags": "story",
        "numericFilters": f"created_at_i>{int(since.timestamp())},points>{min_points}",
        "hitsPerPage": 50,
    }
    response = client.get(HN_API, params=params)
    response.raise_for_status()

    items = []
    for hit in response.json()["hits"]:
        discussion = f"https://news.ycombinator.com/item?id={hit['objectID']}"
        item = build_item(
            source_type="feed",
            source_name="Hacker News",
            title=hit.get("title") or "",
            url=hit.get("url") or discussion,
            published_at=hit.get("created_at"),
            summary=f"{hit.get('points', 0)} points, {hit.get('num_comments', 0)} comments",
        )
        if item:
            items.append(item)
    return items


def safe_fetch(source_name: str, fetch: Callable[[], list[RawItem]]) -> list[RawItem]:
    """Run one fetcher. If it fails, log it and return an empty list."""
    try:
        items = fetch()
    except Exception as error:
        log.error("Source failed: %s (%s: %s)", source_name, type(error).__name__, error)
        return []
    log.info("%s: %d items", source_name, len(items))
    return items
