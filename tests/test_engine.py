"""Tests for the action engine: each gesture fires the right action, exactly
once where it should, on an interval where it should, and a drag really presses
and releases the mouse button around real cursor movement."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hc.actions import ActionController, parse_shortcut
from hc.config import DEFAULTS, merge
from hc.engine import GestureEngine
from tests.fakes import FakeClock, RecordingBackend

#: gesture -> the backend call that must happen first
EXPECTED_CALLS = {
    "fist": ("click", "left"),
    "two_fingers": ("click", "right"),
    "three_fingers": ("double_click",),
    "three_left": ("hotkey", "alt", "left"),
    "three_right": ("hotkey", "alt", "right"),
    "four_fingers": ("hotkey", "alt", "tab"),
    "index_up": ("scroll", 2),
    "index_down": ("scroll", -2),
    "index_right": ("press", "right"),
    "index_left": ("press", "left"),
    "thumb_up": ("press", "volumeup"),
    "thumb_down": ("press", "volumedown"),
    "thumb_right": ("press", "nexttrack"),
    "thumb_left": ("press", "prevtrack"),
    "rock": ("press", "playpause"),
    "pinky": ("press", "volumemute"),
    "gun_up": ("hotkey", "ctrl", "="),
    "gun_down": ("hotkey", "ctrl", "-"),
}


def make_engine(**overrides):
    settings = merge(DEFAULTS, overrides)
    backend = RecordingBackend()
    controller = ActionController(backend, settings)
    clock = FakeClock()
    engine = GestureEngine(controller, settings, clock=clock)
    return engine, backend, clock


def feed(engine, clock, gesture, frames, palm=(320.0, 300.0), width=640, height=480):
    results = []
    for _ in range(frames):
        results.append(engine.update(gesture, palm, width, height))
        clock.advance()
    return results


def test_every_gesture_fires_its_action():
    problems = []
    for gesture, expected in EXPECTED_CALLS.items():
        engine, backend, clock = make_engine()
        feed(engine, clock, gesture, 6)
        actions = backend.actions()
        if not actions or actions[0] != expected:
            problems.append(f"{gesture}: expected {expected}, got {actions[:2]}")
    assert not problems, "; ".join(problems)


def test_one_shot_gestures_fire_once_per_pose():
    problems = []
    for gesture in ("fist", "two_fingers", "three_fingers", "rock", "pinky",
                    "four_fingers", "three_left", "three_right", "thumb_right"):
        engine, backend, clock = make_engine()
        feed(engine, clock, gesture, 40)  # held for 1.6 seconds
        if len(backend.actions()) != 1:
            problems.append(f"{gesture}: fired {len(backend.actions())} times")
    assert not problems, "; ".join(problems)


def test_a_gesture_rearms_after_the_hand_changes():
    engine, backend, clock = make_engine()
    feed(engine, clock, "fist", 6)
    feed(engine, clock, None, 4)
    feed(engine, clock, "fist", 6)
    assert backend.actions() == [("click", "left"), ("click", "left")]


def test_cooldown_stops_a_flapping_hand_from_double_firing():
    engine, backend, clock = make_engine()
    feed(engine, clock, "fist", 4)
    feed(engine, clock, None, 1)
    feed(engine, clock, "fist", 4)
    assert backend.actions() == [("click", "left")]


def test_repeat_gestures_keep_firing_on_their_interval():
    engine, backend, clock = make_engine()
    feed(engine, clock, "thumb_up", 26)  # just over one second at 25 fps
    presses = backend.actions()
    assert all(call == ("press", "volumeup") for call in presses)
    assert len(presses) >= 6, f"only {len(presses)} volume steps in a second"
    assert len(presses) <= 12, f"{len(presses)} volume steps in a second is too many"


def test_repeat_stops_when_the_hand_changes():
    engine, backend, clock = make_engine()
    feed(engine, clock, "index_up", 10)
    count = len(backend.actions())
    feed(engine, clock, None, 20)
    assert len(backend.actions()) == count


def test_scroll_direction_matches_the_finger():
    engine, backend, clock = make_engine()
    feed(engine, clock, "index_up", 6)
    assert backend.actions()[0] == ("scroll", 2)
    engine, backend, clock = make_engine()
    feed(engine, clock, "index_down", 6)
    assert backend.actions()[0] == ("scroll", -2)


def test_palm_moves_the_cursor_smoothly():
    engine, backend, clock = make_engine()
    feed(engine, clock, "palm", 1)
    moves = []
    for step in range(24):
        engine.update("palm", (240.0 + step * 6.0, 300.0), 640, 480)
        clock.advance()
        moves = backend.moves()
    assert len(moves) >= 20, f"only {len(moves)} cursor moves"
    assert moves[-1][1] > moves[0][1], "the cursor never moved right"
    steps = [b[1] - a[1] for a, b in zip(moves, moves[1:])]
    assert max(abs(s) for s in steps) < 200, "the cursor jumped instead of gliding"


def test_pinch_drags_and_drops():
    engine, backend, clock = make_engine()
    for step in range(14):
        engine.update("pinch", (300.0 + step * 12.0, 250.0), 640, 480)
        clock.advance()
    actions = backend.actions()
    assert actions == [("mouse_down", "left")], actions
    moves = backend.moves()
    assert len(moves) >= 10, "the cursor did not follow the dragging hand"
    assert moves[-1][1] > moves[0][1] + 20, "the cursor barely moved while dragging"

    feed(engine, clock, "palm", 6, palm=(500.0, 250.0))
    assert backend.actions() == [("mouse_down", "left"), ("mouse_up", "left")]


def test_a_second_pinch_is_a_second_drag():
    engine, backend, clock = make_engine()
    feed(engine, clock, "pinch", 6)
    feed(engine, clock, None, 4)
    feed(engine, clock, "pinch", 6)
    feed(engine, clock, None, 4)
    assert backend.actions() == [
        ("mouse_down", "left"), ("mouse_up", "left"),
        ("mouse_down", "left"), ("mouse_up", "left"),
    ]


def test_pause_stops_everything_and_releases_a_drag():
    engine, backend, clock = make_engine()
    feed(engine, clock, "pinch", 6)
    assert engine.toggle_pause() is True
    feed(engine, clock, "fist", 10)
    assert backend.actions() == [("mouse_down", "left"), ("mouse_up", "left")]
    assert engine.toggle_pause() is False
    feed(engine, clock, "fist", 6)
    assert backend.actions()[-1] == ("click", "left")


def test_no_gesture_does_nothing():
    engine, backend, clock = make_engine()
    feed(engine, clock, None, 30)
    assert backend.actions() == []
    assert backend.moves() == []


def test_a_pose_must_hold_before_it_counts():
    engine, backend, clock = make_engine()
    for _ in range(2):  # two frames of a fist, then the hand moves away
        engine.update("fist", (320.0, 300.0), 640, 480)
        clock.advance()
    engine.update(None, None, 640, 480)
    clock.advance()
    assert backend.actions() == []


def test_stable_frames_setting_is_honoured():
    engine, backend, clock = make_engine(stable_frames=6)
    feed(engine, clock, "fist", 4)
    assert backend.actions() == []
    feed(engine, clock, "fist", 4)
    assert backend.actions() == [("click", "left")]


def test_shortcuts_come_from_the_settings_file():
    engine, backend, clock = make_engine(
        shortcuts={"back": "alt+Left", "forward": "browserforward",
                   "alt_tab": "ctrl+tab", "zoom_in": "ctrl+plus", "zoom_out": "ctrl+minus"})
    feed(engine, clock, "three_left", 6)
    feed(engine, clock, "four_fingers", 6)
    assert backend.actions() == [("hotkey", "alt", "Left"), ("hotkey", "ctrl", "tab")]


def test_parse_shortcut():
    assert parse_shortcut("ctrl+=") == ["ctrl", "="]
    assert parse_shortcut("alt + left") == ["alt", "left"]
    assert parse_shortcut("") == []


def test_engine_history_is_capped():
    engine, backend, clock = make_engine()
    for _ in range(40):
        feed(engine, clock, "fist", 6)
        feed(engine, clock, None, 4)
    assert len(engine.controller.history) <= 20
