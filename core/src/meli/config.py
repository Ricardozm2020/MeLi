from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings, read from env vars prefixed with ``MELI_``."""

    model_config = SettingsConfigDict(env_prefix="MELI_")

    # Bind to localhost only: the core holds personal data and must not be
    # reachable from the network unless the user explicitly changes this.
    host: str = "127.0.0.1"
    port: int = 8765
    data_dir: Path = Path.home() / ".meli"
