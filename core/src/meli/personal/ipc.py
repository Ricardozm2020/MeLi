"""Private Unix socket for CLI commands while the long-lived core owns the workspace."""

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from meli.personal.commands import dispatch, parse
from meli.personal.service import Service


async def forward(root: Path, argv: list[str]) -> str | None:
    link = root / "command.sock"
    if not link.is_symlink():
        return None
    try:
        reader, writer = await asyncio.open_unix_connection(str(link.readlink()))
    except (ConnectionRefusedError, FileNotFoundError):
        # No request was sent. A terminated owner may have left its endpoint behind.
        return None
    try:
        writer.write(json.dumps([argv, str(Path.cwd())]).encode())
        writer.write_eof()
        result = await reader.read()
    finally:
        writer.close()
        await writer.wait_closed()
    if not result:
        raise RuntimeError("Lost contact with the core. Check history before retrying.")
    success, output = json.loads(result)
    if not success:
        raise SystemExit(output)
    return output


@asynccontextmanager
async def command_server(root: Path, service: Service):
    async def handle(reader, writer):
        try:
            request = await reader.read()
            if not request:
                writer.close()
                return
            argv, cwd = json.loads(request)
            args = parse(argv)
            if args.command == "recover":
                raise ValueError("Recovery is owned by the running core")
            result = await asyncio.to_thread(dispatch, service, args, Path(cwd))
            reply = [True, result]
        except (KeyError, ValueError, OSError, SystemExit) as error:
            reply = [False, str(error)]
        writer.write(json.dumps(reply).encode())
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    # Keep the socket name within Darwin's sockaddr_un limit even for long home paths.
    link = root / "command.sock"
    with TemporaryDirectory(dir="/tmp", prefix="meli-") as directory:
        path = Path(directory) / "cli"
        if link.is_symlink():
            try:
                _, writer = await asyncio.open_unix_connection(str(link.readlink()))
            except (ConnectionRefusedError, FileNotFoundError):
                link.unlink()
            else:
                writer.close()
                await writer.wait_closed()
                raise RuntimeError("The workspace already has a running core")
        async with await asyncio.start_unix_server(handle, path=str(path)):
            link.symlink_to(path)
            try:
                yield
            finally:
                link.unlink()
