"""File names for saved captures."""

from datetime import datetime
from pathlib import Path


def capture_filename(when: datetime, extension: str) -> str:
    """Like macOS screenshots, so files sort by time: 'Context Shot 2026-12-10 at
    21.04.05.png'."""
    return f"Context Shot {when:%Y-%m-%d} at {when:%H.%M.%S}.{extension}"


def unique_path(directory: Path, filename: str) -> Path:
    """directory/filename, or with ' (2)', ' (3)'... added if it already exists."""
    path = directory / filename
    stem, suffix = path.stem, path.suffix
    n = 2
    while path.exists():
        path = directory / f"{stem} ({n}){suffix}"
        n += 1
    return path
