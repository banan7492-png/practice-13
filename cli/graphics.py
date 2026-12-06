"""Прості елементи для консолі: кольори та таблиці."""

import os
import sys
from typing import List, Sequence

if os.name == "nt":
    os.system("")  # вмикає ANSI-кольори у cmd/PowerShell

USE_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ

BOLD = "1"
RED = "31"
GREEN = "32"
YELLOW = "33"
CYAN = "36"


def colored(text: str, code: str) -> str:
    return f"\x1b[{code}m{text}\x1b[0m" if USE_COLOR else text


def shorten(text: str, width: int) -> str:
    return text if len(text) <= width else text[:width - 3] + "..."


def table(headers: Sequence[str], rows: Sequence[Sequence], max_width: int = 40) -> str:
    cells: List[List[str]] = [[shorten(str(c), max_width) for c in row] for row in rows]
    widths = [len(h) for h in headers]
    for row in cells:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def line(values):
        return "  ".join(v.ljust(w) for v, w in zip(values, widths)).rstrip()

    out = [colored(line(headers), BOLD), "  ".join("-" * w for w in widths)]
    out += [line(row) for row in cells]
    return "\n".join(out)
