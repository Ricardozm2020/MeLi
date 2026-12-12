"""Run standalone when the owner is offline, otherwise send an intent over local IPC."""

import asyncio
import sys
from pathlib import Path

from meli.personal.commands import dispatch, parse
from meli.personal.ipc import forward
from meli.personal.repository import Repository
from meli.personal.service import Service


def main() -> None:
    argv = sys.argv[1:]
    args = parse(argv)
    output = asyncio.run(forward(args.root, argv))
    if output is None:
        output = dispatch(Service(Repository(args.root)), args, Path.cwd())
    if output:
        print(output)


if __name__ == "__main__":
    main()
