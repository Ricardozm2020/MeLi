"""Fixed, offline unittest command over an explicitly selected, flat Python snapshot."""

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from meli.personal.domain import Artifact, Proposal

PROFILE = """
(version 1)
(deny default)
(import "system.sb")
(deny network*)
(deny process-fork)
(allow process-exec (literal (param "BIN")))
(allow file-read* file-map-executable (subpath (param "PY")))
(allow file-read* (subpath (param "SRC")))
(allow file-read* file-write* (subpath (param "OUT")))
(allow sysctl-read)
"""
BOOT = """
import os, resource, sys
resource.setrlimit(resource.RLIMIT_CPU, (3,3))
resource.setrlimit(resource.RLIMIT_FSIZE,(1048576,1048576))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
"""
TEST = """
import unittest
suite=unittest.TestLoader().discover(os.getcwd())
if not suite.countTestCases():
    sys.exit(3)
result=unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() and not result.skipped else 1)
"""
COMMAND = "python -I -B -S / unittest discover test*.py"


class Unavailable(Exception):
    pass


def fingerprint(files: dict[str, str]) -> str:
    if (
        not files
        or len(set(n.casefold() for n in files)) != len(files)
        or any(not re.fullmatch(r"[a-zA-Z_]\w*\.py", name) for name in files)
    ):
        raise ValueError("Choose Python files from one directory")
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def isolated(files: dict[str, str], script: str, timeout: float = 8) -> tuple[int, str]:
    tool = Path("/usr/bin/sandbox-exec")
    if sys.platform != "darwin" or not tool.is_file() or getattr(sys, "frozen", False):
        raise Unavailable("Requires macOS sandbox-exec and a standalone Python interpreter")
    python = Path(sys.executable).resolve()
    fingerprint(files)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory).resolve()
        src = root / "src"
        out = root / "out"
        src.mkdir()
        out.mkdir()
        for name, value in files.items():
            (src / name).write_text(value, encoding="utf-8")
        cmd = [
            str(tool),
            "-D",
            f"PY={Path(sys.base_prefix).resolve()}",
            "-D",
            f"BIN={python}",
            "-D",
            f"SRC={src}",
            "-D",
            f"OUT={out}",
            "-p",
            PROFILE,
            str(python),
            "-I",
            "-B",
            "-S",
            "-c",
            BOOT + script,
        ]
        with (root / "result").open("wb") as output:
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=src,
                    env={"TMPDIR": str(out), "LANG": "C"},
                    stdin=subprocess.DEVNULL,
                    stdout=output,
                    stderr=subprocess.STDOUT,
                    timeout=timeout,
                )
            except subprocess.TimeoutExpired:
                return -1, "time limit exceeded"
        return proc.returncode, (root / "result").read_bytes()[:8192].decode("utf-8", "replace")


class Verifier:
    name = "macos-unittest"

    def __init__(self, files: dict[str, str], timeout: float = 8):
        self.files = files
        self.timeout = timeout

    def execute(self, proposal: Proposal) -> Artifact:
        version = fingerprint(self.files)
        if proposal.revision != version or proposal.purpose != "verify":
            raise ValueError("snapshot or action changed")
        start = time.monotonic()
        code, output = isolated(self.files, TEST, self.timeout)
        passed = (
            code == 0
            and re.search(r"Ran [1-9]\d* tests? in ", output)
            and output.rstrip().endswith("OK")
        )
        return Artifact(
            command=COMMAND,
            environment=f"macOS sandbox / Python {sys.version.split()[0]}",
            version=version,
            exit_code=code,
            output=output,
            elapsed_ms=int((time.monotonic() - start) * 1000),
            outcome="passed" if passed else "interrupted" if code < 0 else "failed",
        )
