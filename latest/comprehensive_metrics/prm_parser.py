"""
ASPECT .prm file parser.

Produces a nested dict representing the parameter tree, e.g.:

  {
    "Dimension": "2",
    "End time": "0.5",
    "Geometry model": {
        "_model": "box",          # shorthand: 'set Model name = box'
        "Box": {
            "X extent": "1",
            "Y extent": "1",
        }
    },
    ...
  }

Keys are stored with their original casing. Values are always strings
(callers normalise / compare downstream).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Union


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_prm(source: Union[str, Path]) -> dict:
    """Parse a .prm file (path or raw string) into a nested dict."""
    if isinstance(source, Path) or (isinstance(source, str) and "\n" not in source and Path(source).exists()):
        text = Path(source).read_text(encoding="utf-8", errors="replace")
    else:
        text = source  # raw string passed directly
    lines = text.splitlines()
    root: dict = {}
    _parse_block(lines, 0, root)
    return root


def flatten_params(tree: dict, prefix: str = "") -> dict[str, str]:
    """
    Flatten a nested param tree into a dict of dotted-path keys → values.

    e.g. "Geometry model.Box.X extent" -> "1"

    Subsection dicts are recursed; string values are leaf params.
    """
    result: dict[str, str] = {}
    for k, v in tree.items():
        full_key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            result.update(flatten_params(v, full_key))
        else:
            result[full_key] = v
    return result


def get_sections(tree: dict, prefix: str = "") -> list[str]:
    """Return all subsection path strings in the tree."""
    sections: list[str] = []
    for k, v in tree.items():
        if isinstance(v, dict):
            full = f"{prefix}.{k}" if prefix else k
            sections.append(full)
            sections.extend(get_sections(v, full))
    return sections


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_SET_RE = re.compile(r"^\s*set\s+(.+?)\s*=\s*(.*?)\s*$", re.IGNORECASE)
_SUB_RE = re.compile(r"^\s*subsection\s+(.+?)\s*$", re.IGNORECASE)
_END_RE = re.compile(r"^\s*end\s*$", re.IGNORECASE)
_COMMENT_RE = re.compile(r"#.*$")


def _strip_comment(line: str) -> str:
    return _COMMENT_RE.sub("", line).strip()


def _parse_block(lines: list[str], start: int, target: dict) -> int:
    """
    Parse lines[start:] into *target*, stopping at an 'end' line.
    Returns the index of the line AFTER the closing 'end' (or len(lines)).
    """
    i = start
    while i < len(lines):
        raw = lines[i]
        line = _strip_comment(raw)
        i += 1

        if not line:
            continue

        m_end = _END_RE.match(line)
        if m_end:
            return i  # caller's subsection is closed

        m_sub = _SUB_RE.match(line)
        if m_sub:
            section_name = m_sub.group(1).strip()
            child: dict = {}
            i = _parse_block(lines, i, child)
            # Merge if section already seen (rare but valid in ASPECT)
            if section_name in target and isinstance(target[section_name], dict):
                target[section_name].update(child)
            else:
                target[section_name] = child
            continue

        m_set = _SET_RE.match(line)
        if m_set:
            key = m_set.group(1).strip()
            val = m_set.group(2).strip()
            target[key] = val
            continue

    return i
