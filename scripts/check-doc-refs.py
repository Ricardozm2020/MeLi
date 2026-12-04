#!/usr/bin/env python3
"""Fail when a Markdown doc names something the code no longer has.

Checks every `backticked` reference in tracked *.md files:
  - paths (contain "/" or a file extension) must exist
  - API routes ("GET /v1/..." or "/v1/...") must be in the OpenAPI schema
  - MELI_* environment variables must be core settings
  - CamelCase identifiers must appear in the source
and every relative Markdown/HTML link must point at an existing file.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPAN = re.compile(r"`([^`\n]+)`")
LINK = re.compile(r"\]\(([^)\s]+)\)|(?:src|srcset|href)=\"([^\"]+)\"")
ROUTE = re.compile(r"^(?:(GET|POST|PUT|PATCH|DELETE) )?(/v1/\S*)$")
ENV = re.compile(r"^MELI_[A-Z_]+$")
IDENT = re.compile(r"^[A-Z][a-z]+(?:[A-Z][a-z0-9]*)+$")
PATHLIKE = re.compile(r"^[\w.-]+(?:/[\w.-]*)*\.?\w*/?$")


def tracked(*patterns: str) -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", *patterns], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return [ROOT / p for p in out.split()]


def route_pattern(path: str) -> re.Pattern[str]:
    return re.compile("^" + re.sub(r"\\\{[^}]+\\\}", "[^/]+", re.escape(path)) + "$")


def main() -> int:
    schema = json.loads((ROOT / "apps/desktop/src/api/openapi.json").read_text())
    routes = {
        (method.upper(), route_pattern(path))
        for path, ops in schema["paths"].items()
        for method in ops
    }
    source = "\n".join(p.read_text(errors="ignore") for p in tracked("core/src", "apps/desktop/src", "scripts"))
    settings = (ROOT / "core/src/meli/config.py").read_text()

    errors = []
    for doc in tracked("*.md"):
        text = re.sub(r"```.*?```", "", doc.read_text(), flags=re.S)
        for ref in SPAN.findall(text):
            ref = ref.strip()
            if m := ROUTE.match(ref):
                method, path = m.group(1), m.group(2).split("?")[0]
                if not any(
                    (method is None or method == mm) and pat.match(path) for mm, pat in routes
                ):
                    errors.append(f"{doc.relative_to(ROOT)}: no API route {ref}")
            elif ENV.match(ref):
                field = ref.removeprefix("MELI_").lower()
                if not re.search(rf"^\s+{field}\s*:", settings, re.M) and ref not in source:
                    errors.append(f"{doc.relative_to(ROOT)}: unknown setting {ref}")
            elif IDENT.match(ref):
                if not re.search(rf"\b{ref}\b", source):
                    errors.append(f"{doc.relative_to(ROOT)}: {ref} is not in the source")
            elif " " not in ref and ("/" in ref or re.search(r"\.\w+$", ref)) and PATHLIKE.match(ref):
                candidates = [ROOT / ref, doc.parent / ref, ROOT / "core" / ref, ROOT / "core/src/meli" / ref]
                looks_like_file = "/" in ref or ref.endswith((".sh", ".md", ".py", ".json", ".yml"))
                if looks_like_file and not any(c.exists() for c in candidates):
                    errors.append(f"{doc.relative_to(ROOT)}: missing path {ref}")
        for target in (a or b for a, b in LINK.findall(text)):
            if re.match(r"^(?:[a-z]+:|#|mailto:)", target):
                continue
            path = target.split("#")[0]
            if path and not (doc.parent / path).exists():
                errors.append(f"{doc.relative_to(ROOT)}: broken link {target}")
    for e in errors:
        print(e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
