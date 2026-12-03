#!/usr/bin/env python3
"""Summarize the roadmap checklist in docs/iterations.md for a status review.

Prints a Markdown section with a table of done and open items per iteration
and the open items of the current iteration (the first one with open items).
With --previous, it also lists the items that changed since an earlier status
review, by comparing against the checklist that review recorded.

Usage:
  python3 tools/roadmap_status.py
  python3 tools/roadmap_status.py --previous docs/status/0001-....md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ITERATIONS = ROOT / "docs" / "iterations.md"

SECTION = re.compile(r"^##\s+(.+?)\s*$")
ITEM = re.compile(r"^\s*-\s+\[([ xX])\]\s+(.+?)\s*$")
# A status review records the checklist inside its <details> block: a
# "#### <section title>" line, then that section's "- [x] <item>" lines.
RECORDED_SECTION = re.compile(r"^####\s+(.+?)\s*$")


def parse_iterations(text: str) -> list[tuple[str, list[tuple[bool, str]]]]:
    """Return (section title, [(done, item text)]) for every section with a checklist."""
    sections: list[tuple[str, list[tuple[bool, str]]]] = []
    title = None
    for line in text.splitlines():
        m = SECTION.match(line)
        if m:
            title = m.group(1)
            sections.append((title, []))
            continue
        m = ITEM.match(line)
        if m and title is not None:
            sections[-1][1].append((m.group(1).lower() == "x", m.group(2)))
    return [(t, items) for t, items in sections if items]


def parse_recorded(text: str) -> dict[tuple[str, str], bool]:
    """Read the checklist a previous status review recorded in its <details> block."""
    state = {}
    inside = False
    title = None
    for line in text.splitlines():
        if line.strip().startswith("<details"):
            inside = True
        elif line.strip().startswith("</details>"):
            inside = False
        elif inside:
            m = RECORDED_SECTION.match(line)
            if m:
                title = m.group(1)
                continue
            m = ITEM.match(line)
            if m and title is not None:
                state[(title, m.group(2))] = m.group(1).lower() == "x"
    return state


def current_state(sections) -> dict[tuple[str, str], bool]:
    return {(t, item): done for t, items in sections for done, item in items}


def changes(previous: dict, current: dict) -> list[str]:
    """Describe items that were added, removed, finished or reopened."""
    lines = []
    for key, done in current.items():
        title, item = key
        if key not in previous:
            lines.append(f"- Added to {title}{' (done)' if done else ''}: {item}")
        elif done and not previous[key]:
            lines.append(f"- Done in {title}: {item}")
        elif not done and previous[key]:
            lines.append(f"- Reopened in {title}: {item}")
    for title, item in sorted(previous.keys() - current.keys()):
        lines.append(f"- Removed or reworded in {title}: {item}")
    return lines


def render(sections, previous: dict | None = None) -> str:
    out = ["## Roadmap", "", "| Section | Done | Open |", "| --- | --- | --- |"]
    for title, items in sections:
        done = sum(1 for d, _ in items if d)
        out.append(f"| {title} | {done} | {len(items) - done} |")

    current = next(((t, items) for t, items in sections if not all(d for d, _ in items)), None)
    if current:
        out += ["", f"Still open in {current[0]}:", ""]
        out += [f"- {item}" for done, item in current[1] if not done]

    if previous is not None:
        diff = changes(previous, current_state(sections))
        out += ["", "### Roadmap changes since the previous review", ""]
        out += diff or ["- No checklist items changed."]

    out += ["", "<details><summary>Full checklist at this review</summary>"]
    for title, items in sections:
        out += ["", f"#### {title}", ""]
        out += [f"- [{'x' if done else ' '}] {item}" for done, item in items]
    out += ["", "</details>"]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--iterations", type=Path, default=ITERATIONS)
    parser.add_argument("--previous", type=Path, help="the previous status review")
    args = parser.parse_args(argv)

    sections = parse_iterations(args.iterations.read_text(encoding="utf-8"))
    previous = parse_recorded(args.previous.read_text(encoding="utf-8")) if args.previous else None
    sys.stdout.write(render(sections, previous))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
