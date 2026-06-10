#!/usr/bin/env python3
"""diskpeek — fast disk usage analyzer with color-coded output."""

import argparse
import fnmatch
import json
import os
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional


# ANSI color codes
RED = "\033[91m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
CYAN = "\033[96m"
DIM = "\033[2m"
BOLD = "\033[1m"
RESET = "\033[0m"

SIZE_UNITS = {"B": 1, "K": 1024, "KB": 1024, "M": 1024**2, "MB": 1024**2,
              "G": 1024**3, "GB": 1024**3, "T": 1024**4, "TB": 1024**4}


def human_size(nbytes: int) -> str:
    """Convert bytes to human-readable string."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(nbytes) < 1024:
            return f"{nbytes:>7.1f} {unit}" if unit != "B" else f"{nbytes:>7d} B"
        nbytes /= 1024
    return f"{nbytes:>7.1f} PB"


def parse_size(s: str) -> int:
    """Parse human-readable size string like '10M' into bytes."""
    s = s.strip().upper()
    for suffix in sorted(SIZE_UNITS, key=len, reverse=True):
        if s.endswith(suffix):
            return int(float(s[: -len(suffix)]) * SIZE_UNITS[suffix])
    return int(s)


def color_for_size(size: int) -> str:
    """Return ANSI color based on file size."""
    if size >= 1024**3:   # >= 1GB
        return RED
    elif size >= 100 * 1024**2:  # >= 100MB
        return YELLOW
    else:
        return GREEN


@dataclass
class Entry:
    path: str
    size: int
    is_dir: bool


@dataclass
class ScanResult:
    root: str
    entries: list = field(default_factory=list)
    total_size: int = 0
    total_items: int = 0
    elapsed: float = 0.0


def scan_directory(root: str, max_depth: Optional[int] = None,
                   exclude: list[str] = None, min_size: int = 0) -> ScanResult:
    """Recursively scan a directory and return size info."""
    exclude = exclude or []
    result = ScanResult(root=os.path.abspath(root))
    start = time.monotonic()

    def _should_exclude(name: str) -> bool:
        return any(fnmatch.fnmatch(name, pat) for pat in exclude)

    def _scan(path: str, depth: int):
        if max_depth is not None and depth > max_depth:
            return 0
        try:
            entries_list = os.scandir(path)
        except PermissionError:
            return 0

        dir_size = 0
        with entries_list:
            for entry in entries_list:
                if _should_exclude(entry.name):
                    continue
                try:
                    if entry.is_symlink():
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        sub_size = _scan(entry.path, depth + 1)
                        if sub_size >= min_size:
                            result.entries.append(
                                Entry(path=entry.path, size=sub_size, is_dir=True)
                            )
                        dir_size += sub_size
                    else:
                        fsize = entry.stat(follow_symlinks=False).st_size
                        if fsize >= min_size:
                            result.entries.append(
                                Entry(path=entry.path, size=fsize, is_dir=False)
                            )
                        dir_size += fsize
                        result.total_items += 1
                except (PermissionError, OSError):
                    continue

        result.total_items += 1
        return dir_size

    result.total_size = _scan(root, 0)
    result.elapsed = time.monotonic() - start
    return result


def format_table(entries: list[Entry], root: str, top: int = 20) -> str:
    """Format entries as a color-coded table."""
    sorted_entries = sorted(entries, key=lambda e: e.size, reverse=True)[:top]
    lines = []

    lines.append(f"\n  {BOLD}{CYAN}diskpeek{RESET} — {root}\n")
    lines.append(f"  {'Size':>10s}   Path")
    lines.append(f"  {'─' * 40}")

    for entry in sorted_entries:
        color = color_for_size(entry.size)
        rel = os.path.relpath(entry.path, root)
        if entry.is_dir:
            rel += "/"
        lines.append(f"  {color}{human_size(entry.size)}{RESET}   {rel}")

    return "\n".join(lines)


def output_json(result: ScanResult) -> str:
    """Serialize scan result as JSON."""
    data = {
        "root": result.root,
        "total_size": result.total_size,
        "total_size_human": human_size(result.total_size).strip(),
        "total_items": result.total_items,
        "elapsed_seconds": round(result.elapsed, 3),
        "entries": [
            {
                "path": e.path,
                "size": e.size,
                "size_human": human_size(e.size).strip(),
                "is_dir": e.is_dir,
            }
            for e in sorted(result.entries, key=lambda x: x.size, reverse=True)
        ],
    }
    return json.dumps(data, indent=2)


def main():
    parser = argparse.ArgumentParser(
        prog="diskpeek",
        description="Fast disk usage analyzer with color-coded output.",
    )
    parser.add_argument("path", nargs="?", default=".",
                        help="Directory to scan (default: current dir)")
    parser.add_argument("-d", "--depth", type=int, default=None,
                        help="Max recursion depth")
    parser.add_argument("-n", "--top", type=int, default=20,
                        help="Show top N entries (default: 20)")
    parser.add_argument("-x", "--exclude", nargs="*", default=[],
                        help="Glob patterns to exclude (e.g. .git node_modules)")
    parser.add_argument("-m", "--min-size", type=str, default="0",
                        help="Minimum size filter (e.g. 1M, 500K)")
    parser.add_argument("--json", action="store_true",
                        help="Output as JSON")

    args = parser.parse_args()

    if not os.path.isdir(args.path):
        print(f"Error: '{args.path}' is not a directory", file=sys.stderr)
        sys.exit(1)

    min_size = parse_size(args.min_size)
    result = scan_directory(args.path, max_depth=args.depth,
                            exclude=args.exclude, min_size=min_size)

    if args.json:
        print(output_json(result))
    else:
        print(format_table(result.entries, result.root, top=args.top))
        print(f"\n  {DIM}Total: {human_size(result.total_size).strip()} "
              f"across {result.total_items:,} items")
        print(f"  Scanned in {result.elapsed:.1f}s{RESET}\n")


if __name__ == "__main__":
    main()
