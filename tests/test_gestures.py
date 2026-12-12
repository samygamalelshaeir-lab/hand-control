"""Tests for gesture recognition: every pose is read correctly, and stays
correct at different hand sizes, positions, tilts and with landmark jitter."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hc.config import DEFAULTS
from hc.gestures import detect, map_to_screen, palm_point
from tests.hand_geometry import POSES, landmarks
from tests.real_landmarks import SAMPLES

EXPECTED = {
    "palm": "palm",
    "fist": "fist",
    "fist_rest": "fist",
    "pinch": "pinch",
    "two_fingers": "two_fingers",
    "three_fingers": "three_fingers",
    "three_left": "three_left",
    "three_right": "three_right",
    "four_fingers": "four_fingers",
    "index_up": "index_up",
    "index_down": "index_down",
    "index_right": "index_right",
    "index_left": "index_left",
    "thumb_up": "thumb_up",
    "thumb_down": "thumb_down",
    "thumb_right": "thumb_right",
    "thumb_left": "thumb_left",
    "rock": "rock",
    "pinky": "pinky",
    "gun_up": "gun_up",
    "gun_down": "gun_down",
    "index_ring": None,
}


def name_for(pose: str, **kwargs) -> str | None:
    return detect(landmarks(pose, **kwargs), kwargs.get("width", 640),
                  kwargs.get("height", 480), DEFAULTS).name


def test_every_pose_is_recognised():
    wrong = []
    for pose, expected in EXPECTED.items():
        found = name_for(pose)
        if found != expected:
            wrong.append(f"{pose}: expected {expected}, got {found}")
    assert not wrong, "misread poses: " + "; ".join(wrong)


def test_poses_survive_distance_and_position():
    wrong = []
    for pose, expected in EXPECTED.items():
        for size in (80.0, 120.0, 180.0, 240.0):
            for center in ((320.0, 300.0), (200.0, 220.0), (430.0, 340.0)):
                found = name_for(pose, size=size, center=center)
                if found != expected:
                    wrong.append(f"{pose} size={size} center={center}: got {found}")
    assert not wrong, "misread poses: " + "; ".join(wrong)


def test_poses_survive_a_tilted_hand():
    wrong = []
    for pose, expected in EXPECTED.items():
        base = POSES[pose][2]
        for offset in (-20.0, -10.0, 0.0, 10.0, 20.0):
            found = name_for(pose, rotation=base + offset)
            if found != expected:
                wrong.append(f"{pose} tilt={base + offset}: got {found}")
    assert not wrong, "misread poses: " + "; ".join(wrong)


def test_poses_survive_landmark_jitter():
    wrong = []
    for pose, expected in EXPECTED.items():
        for seed in range(4):
            found = name_for(pose, jitter=0.012, seed=seed)
            if found != expected:
                wrong.append(f"{pose} seed={seed}: got {found}")
    assert not wrong, "misread poses: " + "; ".join(wrong)


def test_pinch_ratio_separates_pinch_from_open_hand():
    pinch = detect(landmarks("pinch"), 640, 480, DEFAULTS)
    palm = detect(landmarks("palm"), 640, 480, DEFAULTS)
    assert pinch.pinch_ratio < 0.2
    assert palm.pinch_ratio > 0.6


def test_a_fist_is_never_a_pinch():
    for seed in range(5):
        result = detect(landmarks("fist", jitter=0.02, seed=seed), 640, 480, DEFAULTS)
        assert result.name == "fist", f"fist read as {result.name}"


def test_a_fist_with_the_thumb_resting_outside_still_clicks():
    """A closed hand is a left click wherever the thumb happens to rest."""
    for seed in range(5):
        result = detect(landmarks("fist_rest", jitter=0.012, seed=seed), 640, 480, DEFAULTS)
        assert result.name == "fist", f"a fist with the thumb alongside read as {result.name}"


def test_a_thumb_gesture_needs_the_thumb_past_the_knuckles():
    """The same closed hand is a click with the thumb on it and a thumb gesture
    with the thumb held out, so the four thumb gestures keep working."""
    assert name_for("fist_rest") == "fist"
    for pose in ("thumb_up", "thumb_down", "thumb_left", "thumb_right"):
        assert name_for(pose) == pose, f"{pose} read as {name_for(pose)}"


def test_real_photograph_landmarks():
    """Landmarks from real photos, in both orientations: the app mirrors frames."""
    problems = []
    for sample in SAMPLES:
        for mirrored in (False, True):
            points = [SimpleNamespace(x=(1.0 - x if mirrored else x), y=y, z=0.0)
                      for x, y in sample.points]
            found = detect(points, sample.width, sample.height, DEFAULTS).name
            if found != sample.expected:
                problems.append(f"{sample.photo} (mirrored={mirrored}): "
                                f"expected {sample.expected}, got {found}")
    assert not problems, "; ".join(problems)


def test_palm_point_is_the_middle_knuckle():
    points = landmarks("palm", center=(320.0, 300.0), size=120.0)
    x, y = palm_point(points, 640, 480)
    assert abs(x - (320.0 + 0.0 * 120.0)) < 1.0
    assert abs(y - (300.0 - 1.0 * 120.0)) < 1.0


def test_map_to_screen_reaches_every_corner():
    settings = dict(DEFAULTS)
    left, top = map_to_screen(0, 0, 640, 480, 1920, 1080, settings)
    right, bottom = map_to_screen(640, 480, 640, 480, 1920, 1080, settings)
    assert (round(left), round(top)) == (0, 0)
    assert (round(right), round(bottom)) == (1919, 1079)
    middle_x, middle_y = map_to_screen(320, 240, 640, 480, 1920, 1080, settings)
    assert abs(middle_x - 959.5) < 1.0 and abs(middle_y - 539.5) < 1.0


def test_sensitivity_widens_the_reach():
    plain = map_to_screen(400, 300, 640, 480, 1920, 1080, dict(DEFAULTS))
    wide = map_to_screen(400, 300, 640, 480, 1920, 1080,
                         dict(DEFAULTS, mouse_sensitivity=2.0))
    assert wide[0] > plain[0] and wide[1] > plain[1]
