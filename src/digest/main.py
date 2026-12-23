from digest.config import get_setting
from digest.models import RawItem


def main() -> None:
    model = get_setting("GEMINI_MODEL", "gemini-3.8-flash")
    item = RawItem(
        source_type="feed",
        source_name="Example Lab Blog",
        title="  A sample story  ",
        url="https://example.com/post",
        published_at="2026-12-23T08:00:00+05:30",
    )
    print(f"Model to use later: {model}")
    print(item.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
