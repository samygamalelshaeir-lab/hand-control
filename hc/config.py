"""Settings for Hand Control.

Everything the user may want to tune lives in a JSON file
(`hand_control_config.json`) that is created next to the app on first run, so
thresholds can be changed without touching the code.

Unknown keys are kept when the file is saved, so a hand-edited file never
loses anything.
"""

from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

CONFIG_NAME = "hand_control_config.json"

DEFAULTS: dict = {
    "camera_index": 0,
    "mirror": True,
    "language": "both",  # "ar", "en" or "both" for console messages

    # --- recognition ---
    "stable_frames": 3,          # frames a pose must hold before it counts
    "pinch_threshold": 0.35,     # thumb-tip to index-tip distance / hand size
    "point_min_length": 0.45,    # finger length (of hand size) to count as pointing
    "folded_ratio": 0.90,        # tip this close to the wrist (vs its PIP joint) = folded
    "extended_ratio": 1.08,      # tip this far from the wrist (vs its PIP joint) = extended
    "thumb_extended_ratio": 0.42,  # thumb tip distance from the palm centre / hand size
    "thumb_tucked_ratio": 0.32,    # thumb this close to the palm centre = tucked in
    "thumb_out_ratio": 1.8,       # thumb this far past the knuckles = a thumb gesture, not a fist
    "thumb_min_length": 0.30,      # thumb length (of hand size) to read its direction

    # --- cursor ---
    "mouse_margin": 0.15,        # frame edge ignored when mapping the hand to the screen
    "mouse_smoothing": 0.35,     # 0..1, higher follows the hand faster
    "drag_smoothing": 0.50,      # 0..1, smoothing while dragging
    "mouse_sensitivity": 1.0,    # >1 covers more screen per hand movement

    # --- timing ---
    "cooldown_seconds": 0.35,    # one-shot gestures cannot fire faster than this
    "scroll_interval": 0.09,     # seconds between scroll steps while holding
    "scroll_step": 2,            # wheel steps per scroll tick
    "volume_interval": 0.12,
    "arrow_interval": 0.45,
    "zoom_interval": 0.30,

    # --- shortcuts ---
    "shortcuts": {
        "back": "alt+left",
        "forward": "alt+right",
        "alt_tab": "alt+tab",
        "zoom_in": "ctrl+=",
        "zoom_out": "ctrl+-",
    },

    # --- interface ---
    "hud": True,
    "show_fps": True,
    "help_seconds": 8,           # the gesture card shows itself for this long at start-up
    "hotkeys": {"toggle": "space", "quit": "q", "hud": "h", "reload": "r", "help": "g"},
}


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):  # PyInstaller one-file build
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def default_path() -> Path:
    """Config file next to the app, or in the home folder if that is read-only."""
    base = _base_dir()
    candidate = base / CONFIG_NAME
    try:
        if candidate.exists() or os.access(base, os.W_OK):
            return candidate
    except OSError:
        pass
    return Path.home() / CONFIG_NAME


def merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def load(path: str | os.PathLike | None = None) -> tuple[dict, Path, list[str]]:
    """Return (settings, path, notes). Notes are printed once at start-up."""
    notes: list[str] = []
    target = Path(path) if path else default_path()
    raw: dict = {}
    if target.exists():
        try:
            with open(target, "r", encoding="utf-8") as handle:
                raw = json.load(handle)
            if not isinstance(raw, dict):
                notes.append(f"{target} does not contain a JSON object; using defaults.")
                raw = {}
        except (OSError, json.JSONDecodeError) as exc:
            notes.append(f"Could not read {target} ({exc}); using defaults.")
            raw = {}
    else:
        try:
            save(DEFAULTS, target)
            notes.append(f"Created a new settings file: {target}")
        except OSError as exc:
            notes.append(f"Could not create {target} ({exc}); using defaults in memory.")
    return merge(DEFAULTS, raw), target, notes


def save(settings: dict, path: str | os.PathLike) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(settings, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace(tmp, target)
    return target
