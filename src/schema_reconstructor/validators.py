"""Structural validation of generated output.

These checks catch malformed Mermaid/DBML/JSON/CSV before it is handed to
a user. They validate structure, not rendering in a specific tool version.
"""

from __future__ import annotations

import csv
import io
import json
import re


def validate_mermaid(text: str) -> list[str]:
    problems = []
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines or lines[0].strip() != "erDiagram":
        problems.append("mermaid output must start with 'erDiagram'")
        return problems
    depth = 0
    for line in lines[1:]:
        stripped = line.strip()
        if stripped.endswith("{"):
            depth += 1
        elif stripped == "}":
            depth -= 1
            if depth < 0:
                problems.append("unbalanced closing brace in mermaid output")
                depth = 0
        elif depth == 0 and "--" in stripped:
            if not re.match(r"^\S+ \S+--\S+ \S+ : \".*\"$", stripped):
                problems.append(f"malformed mermaid relationship line: {stripped}")
    if depth != 0:
        problems.append("unbalanced braces in mermaid output")
    return problems


def validate_dbml(text: str) -> list[str]:
    problems = []
    depth = 0
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("//") or not stripped:
            continue
        depth += stripped.count("{") - stripped.count("}")
        if depth < 0:
            problems.append("unbalanced closing brace in DBML output")
            depth = 0
        if stripped.startswith("Ref:") and not re.match(
            r'^Ref: "[^"]+"\."[^"]+" [<>-] "[^"]+"\."[^"]+"', stripped
        ):
            problems.append(f"malformed DBML Ref line: {stripped}")
    if depth != 0:
        problems.append("unbalanced braces in DBML output")
    return problems


def validate_json(text: str) -> list[str]:
    try:
        json.loads(text)
    except json.JSONDecodeError as exc:
        return [f"invalid JSON: {exc}"]
    return []


def validate_csv(text: str) -> list[str]:
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error as exc:
        return [f"invalid CSV: {exc}"]
    if not rows:
        return ["CSV output is empty"]
    width = len(rows[0])
    problems = [
        f"CSV row {i + 1} has {len(row)} fields, expected {width}"
        for i, row in enumerate(rows)
        if len(row) != width
    ]
    return problems
