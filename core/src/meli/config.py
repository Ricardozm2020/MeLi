from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings, read from env vars prefixed with ``MELI_``."""

    model_config = SettingsConfigDict(env_prefix="MELI_")

    # Bind to localhost only: the core holds personal data and must not be
    # reachable from the network unless the user explicitly changes this.
    host: str = "127.0.0.1"
    port: int = 8765
    data_dir: Path = Path.home() / ".meli"
    # "sqlite" persists encrypted data under data_dir; "memory" keeps
    # everything in process (tests, demos).
    storage: Literal["sqlite", "memory"] = "sqlite"
    # Base64 data key (32 bytes). The desktop app passes it from the OS
    # keychain. If unset, a key file is created in data_dir with 0600 perms.
    data_key: str | None = None

    # External agents reachable over ACP: name -> command. Override with
    # MELI_AGENTS='{"name": ["cmd", "arg"]}'.
    agents: dict[str, list[str]] = {
        "claude-code": ["npx", "-y", "@zed-industries/claude-code-acp"],
        "codex": ["npx", "-y", "@zed-industries/codex-acp"],
    }
    # Directory delegated agents work in unless a request names another one.
    workspace_dir: Path | None = None

    # Matrix homeserver for built-in messaging. Without it, messages stay in
    # process (development). Use an access token, or a user and password.
    matrix_homeserver: str | None = None
    matrix_user: str | None = None
    matrix_password: SecretStr | None = None
    matrix_access_token: SecretStr | None = None

    # MeLi's own identity in rooms (a Matrix user id when using Matrix).
    assistant_id: str = "meli"
    # The model provider is a third party too: memories above this level need
    # approval before they go into a prompt. 1 = personal.
    model_trust_ceiling: int = 1

    @property
    def db_path(self) -> Path:
        return self.data_dir / "meli.db"
