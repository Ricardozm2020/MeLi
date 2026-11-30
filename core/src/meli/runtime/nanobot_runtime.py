from pathlib import Path
from typing import Any


class NanobotRuntime:
    """Thin adapter over nanobot's SDK facade (``nanobot.nanobot.Nanobot``).

    nanobot is an optional dependency (``uv sync --extra nanobot``). Keeping it
    behind this adapter lets us follow upstream releases and swap or add a
    runtime later without touching the broker, memory or messaging code.
    """

    def __init__(self, config_path: str | Path | None = None, **kwargs: Any) -> None:
        try:
            from nanobot.nanobot import Nanobot
        except ImportError as exc:  # pragma: no cover - depends on install extras
            raise RuntimeError("nanobot is not installed. Run `uv sync --extra nanobot`.") from exc
        self._bot = Nanobot.from_config(config_path, **kwargs)

    async def ask(self, message: str, *, session_key: str = "meli:default") -> str:
        result = await self._bot.run(message, session_key=session_key)
        return result.content
