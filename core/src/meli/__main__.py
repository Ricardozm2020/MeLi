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
    args = parser.parse_args()
    uvicorn.run(create_app(args.root), host=HOST, port=PORT)


if __name__ == "__main__":
    main()
