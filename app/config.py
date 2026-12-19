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
    openrouter_api_key: str | None
    openrouter_model: str
    analyzer: str  # "claude" or "baseline"
    database_url: str
    duplicate_threshold: float


def get_settings() -> Settings:
    key = os.getenv("ANTHROPIC_API_KEY") or None
    or_key = os.getenv("OPENROUTER_API_KEY") or None
    # If no key is set we fall back to the rule-based baseline so the app still runs.
    default_analyzer = "claude" if key else "openrouter" if or_key else "baseline"
    return Settings(
        anthropic_api_key=key,
        model=os.getenv("BUGBRIEF_MODEL", "claude-sonnet-5-5"),
        openrouter_api_key=or_key,
        openrouter_model=os.getenv(
            "OPENROUTER_MODEL",
            "google/gemma-4-31b-it:free,google/gemma-4-26b-a4b-it:free,particle-ai/particle-1:free,"
            "recursive/flint-v1.1:free,nvidia/nemotron-3.5-super-vl:free,nvidia/nemotron-3-ultra-550b-a55b:free,"
            "openrouter/free"),
        analyzer=os.getenv("BUGBRIEF_ANALYZER", default_analyzer).lower(),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./bugbrief.db"),
        duplicate_threshold=float(os.getenv("BUGBRIEF_DUP_THRESHOLD", "0.25")),
    )
