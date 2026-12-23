from datetime import datetime, timezone

import httpx

from digest.fetchers import fetch_hacker_news, fetch_rss, parse_rss, safe_fetch

SAMPLE_RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><title>Lab</title>
  <item>
    <title>New model</title>
    <link>https://example.com/model</link>
    <pubDate>Mon, 21 Dec 2026 10:00:00 +0530</pubDate>
    <description>&lt;p&gt;Faster &amp;amp; smaller.&lt;/p&gt;</description>
  </item>
  <item><title>No link here</title></item>
</channel></rss>"""


def client_that_returns(**response):
    transport = httpx.MockTransport(lambda request: httpx.Response(**response))
    return httpx.Client(transport=transport)


def test_rss_entry_becomes_raw_item_and_bad_entry_is_skipped():
    items = parse_rss(SAMPLE_RSS, "Lab")
    assert len(items) == 1
    assert items[0].summary == "Faster & smaller."
    assert items[0].published_at == datetime(2026, 12, 21, 4, 30, tzinfo=timezone.utc)


def test_hacker_news_story_without_url_links_to_discussion():
    hit = {"objectID": "42", "title": "Ask HN", "created_at": "2026-12-21T10:00:00Z"}
    client = client_that_returns(status_code=200, json={"hits": [hit]})
    since = datetime(2026, 12, 16, tzinfo=timezone.utc)

    items = fetch_hacker_news(client, "AI", 50, since)

    assert str(items[0].url) == "https://news.ycombinator.com/item?id=42"


def test_server_error_does_not_stop_the_run():
    client = client_that_returns(status_code=500)
    items = safe_fetch("Lab", lambda: fetch_rss(client, "Lab", "https://example.com/rss"))
    assert items == []


def test_web_page_instead_of_feed_is_reported_as_failure():
    client = client_that_returns(status_code=200, text="<html><body>Oops</html>")
    items = safe_fetch("Lab", lambda: fetch_rss(client, "Lab", "https://example.com/rss"))
    assert items == []
