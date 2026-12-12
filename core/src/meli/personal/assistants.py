"""Two constrained local roles. Analysis cannot import the project or apply a patch."""

import json
import time
from pathlib import Path

from meli.personal.domain import Artifact, Proposal
from meli.personal.sandbox import fingerprint, isolated

ROLES = {"implement": "python-patch", "review": "python-review"}
ACTIONS = {"implement": "Suggest None comparison patch", "review": "Review Python AST"}


class Assistant:
    def __init__(self, purpose: str, files: dict[str, str]):
        self.name = ROLES[purpose]
        self.files = files

    def execute(self, proposal: Proposal) -> Artifact:
        version = fingerprint(self.files)
        if version != proposal.revision or ROLES[proposal.purpose] != self.name:
            raise ValueError("assistant or version changed")
        start = time.monotonic()
        worker = Path(__file__).with_name("analysis_worker.py").read_text(encoding="utf-8")
        review = proposal.purpose == "review"
        code, output = isolated(self.files, worker + f"\nanalyze({review})")
        findings = []
        if code == 0:
            try:
                report = json.loads(output)
            except json.JSONDecodeError:
                code, output = 1, "Incomplete analysis report (8 KiB limit)"
            else:
                findings = report["findings"]
                output = report["patch"]
        return Artifact(
            command=ACTIONS[proposal.purpose],
            environment=f"macOS sandbox / {self.name}",
            version=version,
            exit_code=code,
            output=output,
            findings=findings,
            elapsed_ms=int((time.monotonic() - start) * 1000),
            outcome="analyzed" if code == 0 else "interrupted" if code < 0 else "failed",
        )
