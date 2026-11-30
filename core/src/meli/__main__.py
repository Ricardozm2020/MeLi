import uvicorn

from meli.app import create_app
from meli.config import Settings


def _runtime():
    """MeLi's agent runtime, if nanobot is installed and configured."""
    try:
        from meli.runtime import NanobotRuntime

        return NanobotRuntime()
    except Exception as exc:  # not installed or not configured yet
        print(f"MeLi assistant disabled: {exc}")
        return None


def main() -> None:
    settings = Settings()
    app = create_app(settings, runtime=_runtime())
    uvicorn.run(app, host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
