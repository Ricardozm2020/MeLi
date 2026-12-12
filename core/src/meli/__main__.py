import argparse
from pathlib import Path

import uvicorn

from meli.app import create_app
from meli.personal.repository import home

HOST = "127.0.0.1"
PORT = 8766


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=home())
    parser.add_argument("--desktop", action="store_true")
    args = parser.parse_args()

    def stop():
        server.should_exit = True

    app = create_app(args.root, stop if args.desktop else None)
    server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=PORT))
    server.run()


if __name__ == "__main__":
    main()
