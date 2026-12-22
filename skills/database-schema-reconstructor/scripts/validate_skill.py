#!/usr/bin/env python3
"""Validate this skill's structure against the Agent Skills specification.

Checks: SKILL.md exists, YAML frontmatter present, name rules (<=64 chars,
lowercase/numbers/hyphens, no leading/trailing/consecutive hyphens, matches
directory name), description present and <=1024 characters, referenced
files exist. Standard library only.
"""

from __future__ import annotations

import os
import re
import sys


def main() -> int:
    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    skill_md = os.path.join(skill_dir, "SKILL.md")
    problems: list[str] = []
    if not os.path.isfile(skill_md):
        print(f"FAIL: {skill_md} not found")
        return 1
    text = open(skill_md, encoding="utf-8").read()
    match = re.match(r"^---\n(.*?)\n---\n", text, flags=re.S)
    if not match:
        print("FAIL: SKILL.md has no YAML frontmatter block")
        return 1
    frontmatter = match.group(1)
    fields = {}
    for line in frontmatter.splitlines():
        field = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", line)
        if field:
            fields[field.group(1)] = field.group(2).strip().strip("'\"")
    name = fields.get("name", "")
    if not name:
        problems.append("frontmatter missing 'name'")
    else:
        if len(name) > 64:
            problems.append(f"name is {len(name)} chars, max 64")
        if not re.fullmatch(r"[a-z0-9-]+", name):
            problems.append("name must be lowercase letters, numbers, hyphens")
        if name.startswith("-") or name.endswith("-") or "--" in name:
            problems.append("name must not start/end with hyphen or contain '--'")
        if name != os.path.basename(skill_dir):
            problems.append(
                f"name {name!r} does not match directory "
                f"{os.path.basename(skill_dir)!r}"
            )
    description = fields.get("description", "")
    if not description:
        problems.append("frontmatter missing 'description'")
    elif len(description) > 1024:
        problems.append(f"description is {len(description)} chars, max 1024")
    for ref in re.findall(
        r"\]\((references/[^)]+|scripts/[^)]+|examples/[^)]+)\)", text
    ):
        if not os.path.exists(os.path.join(skill_dir, ref)):
            problems.append(f"referenced file missing: {ref}")
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}")
        return 1
    print(f"OK: {name} (description {len(description)} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
