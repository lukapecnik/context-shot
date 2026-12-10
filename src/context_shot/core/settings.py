"""User settings and where they are stored."""

import json
import os
import tempfile
from dataclasses import dataclass, field, replace
from enum import StrEnum
from pathlib import Path
from typing import Any

from context_shot.core.annotations import Color, Tool


class FileFormat(StrEnum):
    PNG = "png"
    JPEG = "jpeg"

    @property
    def extension(self) -> str:
        return "jpg" if self is FileFormat.JPEG else "png"


# Modifier names, in the order they are usually shown.
MODIFIERS = ("control", "option", "shift", "command")


@dataclass(frozen=True)
class Shortcut:
    """A key combination. key is a platform-neutral name such as '4', 'A' or 'F5'."""

    key: str
    modifiers: frozenset[str] = field(default_factory=frozenset)

    def to_dict(self) -> dict[str, Any]:
        return {"key": self.key, "modifiers": [m for m in MODIFIERS if m in self]}

    def __contains__(self, modifier: str) -> bool:
        return modifier in self.modifiers

    @classmethod
    def from_dict(cls, data: Any) -> Shortcut:
        key = data["key"]
        modifiers = frozenset(data.get("modifiers", []))
        if not isinstance(key, str) or not key or not modifiers <= set(MODIFIERS):
            raise ValueError(f"invalid shortcut: {data!r}")
        return cls(key, modifiers)


DEFAULT_SHORTCUT = Shortcut("4", frozenset({"shift", "command"}))
DEFAULT_JPEG_QUALITY = 85


@dataclass(frozen=True)
class Settings:
    save_dir: Path
    file_format: FileFormat = FileFormat.PNG
    jpeg_quality: int = DEFAULT_JPEG_QUALITY  # 1 to 100
    shortcut: Shortcut = DEFAULT_SHORTCUT
    # Every capture starts with this tool; it can be switched during a capture.
    default_tool: Tool = Tool.RECTANGLE_COMMENT
    # The last used color, remembered for the next capture.
    color: Color = Color.RED

    def with_changes(self, **changes: Any) -> Settings:
        return replace(self, **changes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "save_dir": str(self.save_dir),
            "file_format": self.file_format.value,
            "jpeg_quality": self.jpeg_quality,
            "shortcut": self.shortcut.to_dict(),
            "default_tool": self.default_tool.value,
            "color": self.color.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any], default_save_dir: Path) -> Settings:
        """Read settings, keeping the default for anything missing or invalid."""
        settings = cls(save_dir=default_save_dir)
        readers = {
            "save_dir": lambda v: Path(v).expanduser() if isinstance(v, str) else None,
            "file_format": FileFormat,
            "jpeg_quality": lambda v: min(max(int(v), 1), 100),
            "shortcut": Shortcut.from_dict,
            "default_tool": Tool,
            "color": Color,
        }
        changes = {}
        for name, read in readers.items():
            if name not in data:
                continue
            try:
                value = read(data[name])
            except ValueError, TypeError, KeyError, AttributeError:
                continue
            if value is not None:
                changes[name] = value
        return settings.with_changes(**changes)


class SettingsStore:
    """Loads and saves Settings as JSON in a file."""

    def __init__(self, path: Path, default_save_dir: Path) -> None:
        self.path = path
        self.default_save_dir = default_save_dir

    def exists(self) -> bool:
        return self.path.exists()

    def load(self) -> Settings:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except OSError, ValueError:
            data = None
        if not isinstance(data, dict):
            return Settings(save_dir=self.default_save_dir)
        return Settings.from_dict(data, self.default_save_dir)

    def save(self, settings: Settings) -> None:
        """Write atomically, so a crash never leaves a half-written file."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(settings.to_dict(), indent=2) + "\n"
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
