import json
from datetime import datetime
from pathlib import Path

from context_shot.core.annotations import Color, Tool
from context_shot.core.naming import capture_filename, unique_path
from context_shot.core.settings import (
    DEFAULT_SHORTCUT,
    FileFormat,
    Settings,
    SettingsStore,
    Shortcut,
)


def test_defaults_from_prd(tmp_path: Path):
    settings = SettingsStore(tmp_path / "s.json", tmp_path / "Desktop").load()
    assert settings.save_dir == tmp_path / "Desktop"
    assert settings.file_format is FileFormat.PNG
    assert settings.shortcut == Shortcut("4", frozenset({"shift", "command"}))
    assert settings.default_tool is Tool.RECTANGLE_COMMENT
    assert settings.color is Color.RED


def test_round_trip(tmp_path: Path):
    store = SettingsStore(tmp_path / "dir" / "s.json", tmp_path)
    settings = Settings(
        save_dir=tmp_path / "shots",
        file_format=FileFormat.JPEG,
        jpeg_quality=70,
        shortcut=Shortcut("F5", frozenset({"control", "option"})),
        default_tool=Tool.CIRCLE,
        color=Color.BLUE,
    )
    store.save(settings)
    assert store.exists()
    assert store.load() == settings
    saved = json.loads(store.path.read_text())
    assert saved["shortcut"] == {"key": "F5", "modifiers": ["control", "option"]}


def test_invalid_values_fall_back_to_defaults(tmp_path: Path):
    path = tmp_path / "s.json"
    path.write_text(
        json.dumps(
            {
                "file_format": "gif",
                "jpeg_quality": 500,
                "shortcut": {"key": "4", "modifiers": ["hyper"]},
                "color": "blue",
            }
        )
    )
    settings = SettingsStore(path, tmp_path).load()
    assert settings.file_format is FileFormat.PNG
    assert settings.jpeg_quality == 100
    assert settings.shortcut == DEFAULT_SHORTCUT
    assert settings.color is Color.BLUE


def test_corrupt_file_gives_defaults(tmp_path: Path):
    path = tmp_path / "s.json"
    path.write_text("{not json")
    assert SettingsStore(path, tmp_path).load() == Settings(save_dir=tmp_path)


def test_capture_filename_sorts_by_time():
    when = datetime(2026, 12, 10, 21, 4, 5)
    assert capture_filename(when, "png") == "Context Shot 2026-12-10 at 21.04.05.png"
    assert FileFormat.JPEG.extension == "jpg"


def test_unique_path(tmp_path: Path):
    assert unique_path(tmp_path, "a.png") == tmp_path / "a.png"
    (tmp_path / "a.png").touch()
    (tmp_path / "a (2).png").touch()
    assert unique_path(tmp_path, "a.png") == tmp_path / "a (3).png"


def test_old_shape_setting_is_ignored(tmp_path: Path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"shape": "circle", "color": "green"}))
    settings = SettingsStore(path, tmp_path).load()
    assert settings.default_tool is Tool.RECTANGLE_COMMENT
    assert settings.color is Color.GREEN
