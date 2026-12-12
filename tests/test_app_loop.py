"""End-to-end test: the real app loop, from scripted camera frames to the mouse
and keyboard calls it makes.

This runs `hand_control.main()` itself with a scripted camera, scripted
MediaPipe output and a recording pyautogui, so a gesture has to survive the
whole path - frame, detection, debounce, engine, controller, backend - before
it counts as working.
"""

from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.app_harness import AppHarness, RecordingBackend, Scenario, Segment

#: gesture -> the backend call the app must make for it
EXPECTED = {
    "palm": ("move_to",),
    "fist": ("click", "left"),
    "pinch": ("mouse_down", "left"),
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

MOTION = {"palm": "sweep", "pinch": "drag"}


def build_scenario(frames: int = 10) -> Scenario:
    segments: list[Segment] = []
    for gesture in EXPECTED:
        segments.append(Segment(gesture, frames, motion=MOTION.get(gesture, "still")))
        segments.append(Segment(None, 3))  # a moment with no hand, to re-arm
    return Scenario(segments)


def run_scenario(frames: int = 10):
    scenario = build_scenario(frames)
    backend = RecordingBackend()
    harness = AppHarness(scenario, backend)
    with tempfile.TemporaryDirectory() as folder:
        previous = os.getcwd()
        os.chdir(folder)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                code = harness.run(Path(folder) / "settings.json")
        finally:
            os.chdir(previous)
    return code, backend, harness


def test_app_runs_and_quits_cleanly():
    code, backend, harness = run_scenario()
    assert code == 0, f"the app exited with {code}"
    assert harness.frames, "the app never drew a frame"


def test_every_gesture_reaches_the_mouse_and_keyboard():
    _code, backend, _harness = run_scenario()
    calls = backend.calls
    missing = []
    for gesture, expected in EXPECTED.items():
        if not any(call[:len(expected)] == expected for call in calls):
            missing.append(f"{gesture} -> {expected}")
    assert not missing, "never reached the backend: " + "; ".join(missing)


def test_one_shot_gestures_fire_once_in_the_real_loop():
    _code, backend, _harness = run_scenario(frames=25)
    calls = backend.calls
    counts = {
        "left": calls.count(("click", "left")),
        "right": calls.count(("click", "right")),
        "double": calls.count(("double_click",)),
        "alt_tab": calls.count(("hotkey", "alt", "tab")),
        "mute": calls.count(("press", "volumemute")),
        "play": calls.count(("press", "playpause")),
    }
    wrong = {name: count for name, count in counts.items() if count != 1}
    assert not wrong, f"one-shot gestures fired the wrong number of times: {wrong}"


def test_the_drag_presses_and_releases_exactly_once():
    _code, backend, _harness = run_scenario(frames=25)
    calls = backend.calls
    downs = calls.count(("mouse_down", "left"))
    ups = calls.count(("mouse_up", "left"))
    assert downs == 1 and ups == 1, f"{downs} presses and {ups} releases"
    first_down = calls.index(("mouse_down", "left"))
    last_up = len(calls) - 1 - calls[::-1].index(("mouse_up", "left"))
    between = [call for call in calls[first_down:last_up] if call[0] == "move_to"]
    assert len(between) > 10, "the cursor did not follow the hand while dragging"


def test_repeat_gestures_repeat_but_not_too_fast():
    _code, backend, _harness = run_scenario(frames=25)  # one second per gesture
    calls = backend.calls
    volume = calls.count(("press", "volumeup"))
    scroll = calls.count(("scroll", 2))
    zoom = calls.count(("hotkey", "ctrl", "="))
    assert 6 <= volume <= 12, f"{volume} volume steps in a second"
    assert 6 <= scroll <= 15, f"{scroll} scroll steps in a second"
    assert 2 <= zoom <= 6, f"{zoom} zoom steps in a second"


def test_a_fist_with_the_thumb_outside_clicks_in_the_real_loop():
    """The everyday fist, thumb resting along the fingers, must click.

    The synthetic fist in hand_geometry.py tucks the thumb across the palm,
    which hid a real bug: a fist with the thumb alongside was read as a thumb
    gesture and fired a media key instead of a click.
    """
    scenario = Scenario([Segment(None, 4), Segment("fist_rest", 12), Segment(None, 4)])
    backend = RecordingBackend()
    harness = AppHarness(scenario, backend)
    with tempfile.TemporaryDirectory() as folder:
        previous = os.getcwd()
        os.chdir(folder)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                code = harness.run(Path(folder) / "settings.json")
        finally:
            os.chdir(previous)
    assert code == 0, f"the app exited with {code}"
    actions = backend.actions()
    assert actions == [("click", "left")], f"a fist with the thumb outside sent {actions}"
