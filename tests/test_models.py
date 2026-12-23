import pytest
from pydantic import ValidationError

from digest.models import RawItem


def make(**changes):
    data = {
        "source_type": "feed",
        "source_name": "Blog",
        "title": "Hello",
        "url": "https://example.com/a",
    }
    data.update(changes)
    return RawItem(**data)


def test_title_is_trimmed():
    assert make(title="  Hello  ").title == "Hello"


def test_time_is_converted_to_utc():
    item = make(published_at="2026-12-23T08:00:00+05:30")
    assert item.published_at.isoformat() == "2026-12-23T02:30:00+00:00"


@pytest.mark.parametrize(
    "changes",
    [
        {"title": "   "},
        {"url": "not a link"},
        {"source_type": "podcast"},
        {"published_at": "2026-12-23T08:00:00"},
    ],
)
def test_bad_data_is_rejected(changes):
    with pytest.raises(ValidationError):
        make(**changes)
