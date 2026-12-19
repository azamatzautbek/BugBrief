"""Application settings, read from environment variables (never from code)."""
import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(path: Path = Path(".env")) -> None:
    """Tiny .env loader: KEY=VALUE lines; real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if v.strip():
                os.environ.setdefault(k.strip(), v.strip())


_load_dotenv()


@dataclass(frozen=True)
class Settings:
    anthropic_api_key: str | None
    model: str
    analyzer: str  # "claude" or "baseline"
    database_url: str
    duplicate_threshold: float


def get_settings() -> Settings:
    key = os.getenv("ANTHROPIC_API_KEY") or None
    # If no key is set we fall back to the rule-based baseline so the app still runs.
    default_analyzer = "claude" if key else "baseline"
    return Settings(
        anthropic_api_key=key,
        model=os.getenv("BUGBRIEF_MODEL", "claude-sonnet-5-5"),
        analyzer=os.getenv("BUGBRIEF_ANALYZER", default_analyzer).lower(),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./bugbrief.db"),
        duplicate_threshold=float(os.getenv("BUGBRIEF_DUP_THRESHOLD", "0.25")),
    )
