import uvicorn

from meli.config import Settings


def main() -> None:
    settings = Settings()
    uvicorn.run("meli.app:create_app", factory=True, host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
