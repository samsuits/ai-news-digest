import os

from dotenv import load_dotenv


def get_setting(name: str, default: str | None = None) -> str:
    """Read a setting from the environment (or from the .env file)."""
    load_dotenv()
    value = os.getenv(name) or default
    if value is None:
        raise RuntimeError(f"Missing setting {name}. Add it to your .env file.")
    return value
