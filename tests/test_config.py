"""Tests for the settings file."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hc import config


def test_first_run_creates_the_file_with_every_default():
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "settings.json"
        settings, path, notes = config.load(target)
        assert path == target and target.exists()
        assert notes, "the user should be told the file was created"
        saved = json.loads(target.read_text())
        assert saved["pinch_threshold"] == settings["pinch_threshold"]
        assert "shortcuts" in saved and "alt_tab" in saved["shortcuts"]


def test_values_from_the_file_win_and_missing_ones_are_filled_in():
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "settings.json"
        target.write_text(json.dumps({"mouse_smoothing": 0.9, "camera_index": 2}))
        settings, _path, _notes = config.load(target)
        assert settings["mouse_smoothing"] == 0.9
        assert settings["camera_index"] == 2
        assert settings["stable_frames"] == config.DEFAULTS["stable_frames"]


def test_nested_settings_merge_instead_of_replacing():
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "settings.json"
        target.write_text(json.dumps({"shortcuts": {"back": "alt+Left"}}))
        settings, _path, _notes = config.load(target)
        assert settings["shortcuts"]["back"] == "alt+Left"
        assert settings["shortcuts"]["alt_tab"] == "alt+tab"


def test_unknown_keys_survive_a_save():
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "settings.json"
        target.write_text(json.dumps({"my_own_note": "hello"}))
        settings, path, _notes = config.load(target)
        config.save(settings, path)
        assert json.loads(path.read_text())["my_own_note"] == "hello"


def test_a_broken_file_falls_back_to_defaults_with_a_note():
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "settings.json"
        target.write_text("{ not json")
        settings, _path, notes = config.load(target)
        assert settings["stable_frames"] == config.DEFAULTS["stable_frames"]
        assert notes, "the user should be told the file could not be read"
