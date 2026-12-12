"""Run only in the isolated interpreter. Parse the selected files without importing them."""

import ast
import difflib
import json
from pathlib import Path


def analyze(review: bool):
    findings = []
    patches = []
    for path in sorted(Path.cwd().glob("*.py")):
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines(keepends=True)
        changes = lines.copy()
        edits = {}
        for node in ast.walk(ast.parse(text, filename=path.name)):
            if (
                isinstance(node, ast.Compare)
                and len(node.ops) == 1
                and isinstance(node.ops[0], (ast.Eq, ast.NotEq))
                and isinstance(node.comparators[0], ast.Constant)
                and node.comparators[0].value is None
                and isinstance(node.left, ast.Name)
            ):
                findings.append(f"{path.name}:{node.lineno}: None comparison")
                if not review and node.lineno == node.end_lineno:
                    index = node.lineno - 1
                    op = "is" if isinstance(node.ops[0], ast.Eq) else "is not"
                    replacement = f"{node.left.id} {op} None"
                    edits.setdefault(index, []).append(
                        (node.col_offset, node.end_col_offset, replacement)
                    )
            if review and isinstance(node, ast.arguments):
                for default in [*node.defaults, *node.kw_defaults]:
                    if isinstance(default, (ast.Dict, ast.List, ast.Set)):
                        findings.append(f"{path.name}:{default.lineno}: mutable default")
            if review and isinstance(node, ast.ExceptHandler) and node.type is None:
                findings.append(f"{path.name}:{node.lineno}: bare except")
        for index, spans in edits.items():
            data = lines[index].encode()
            for start, end, replacement in sorted(spans, reverse=True):
                data = data[:start] + replacement.encode() + data[end:]
            changes[index] = data.decode()
        patches.extend(difflib.unified_diff(lines, changes, "a/" + path.name, "b/" + path.name))
    print(json.dumps({"findings": findings, "patch": "".join(patches)}))
