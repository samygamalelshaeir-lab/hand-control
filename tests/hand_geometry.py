"""Synthetic MediaPipe hand landmarks.

The app reads 21 landmarks per frame; these helpers build them for any pose so
the real detector and the real action engine can be tested, and the demo video
can be recorded, without a camera or a physical hand.

Coordinates are built in pixels (one "hand size" = wrist to middle-finger
base) and then normalised the same way MediaPipe reports them, so the detector
sees exactly the numbers it would see from a real camera.
"""

from __future__ import annotations

import math
import random
from types import SimpleNamespace

# Landmark layout: wrist, thumb (1-4), index (5-8), middle (9-12), ring (13-16),
# pinky (17-20). Local units: wrist at (0, 0), middle-finger base at (0, -1),
# so one unit is one hand size and "up" is -y.
WRIST = (0.0, 0.0)
THUMB_CMC = (-0.32, -0.22)
THUMB_SEGMENTS = (0.26, 0.24, 0.24)

MCP = {
    "index": (-0.18, -0.92),
    "middle": (0.00, -1.00),
    "ring": (0.16, -0.95),
    "pinky": (0.30, -0.85),
}
SPLAY = {"index": -0.06, "middle": 0.0, "ring": 0.05, "pinky": 0.12}
SEGMENTS = {
    "index": (0.30, 0.16, 0.13),
    "middle": (0.33, 0.17, 0.14),
    "ring": (0.29, 0.15, 0.12),
    "pinky": (0.23, 0.12, 0.10),
}
ORDER = ("index", "middle", "ring", "pinky")

THUMB_DIRECTIONS = {
    "out": (-0.85, -0.53),
    "up": (-0.25, -0.97),
    "down": (0.25, 0.97),
    "left": (-0.97, -0.25),
    "right": (0.97, -0.25),
}

#: pose name -> (extended fingers, thumb, rotation in degrees)
POSES: dict[str, tuple[tuple[str, ...], str, float]] = {
    "palm": (ORDER, "out", 0.0),
    "fist": ((), "tuck", 0.0),
    "fist_rest": ((), "rest", 0.0),
    "pinch": (("index",), "pinch", 0.0),
    "two_fingers": (("index", "middle"), "tuck", 0.0),
    "three_fingers": (("index", "middle", "ring"), "tuck", 0.0),
    "three_left": (("index", "middle", "ring"), "tuck", -90.0),
    "three_right": (("index", "middle", "ring"), "tuck", 90.0),
    "four_fingers": (ORDER, "tuck", 0.0),
    "index_up": (("index",), "tuck", 0.0),
    "index_down": (("index",), "tuck", 180.0),
    "index_right": (("index",), "tuck", 90.0),
    "index_left": (("index",), "tuck", -90.0),
    "thumb_up": ((), "up", 0.0),
    "thumb_down": ((), "down", 0.0),
    "thumb_right": ((), "right", 0.0),
    "thumb_left": ((), "left", 0.0),
    "rock": (("index", "pinky"), "tuck", 0.0),
    "pinky": (("pinky",), "tuck", 0.0),
    "gun_up": (("index",), "up", 0.0),
    "gun_down": (("index",), "down", 0.0),
    # A pose the app must ignore: index and ring out, which is nothing.
    "index_ring": (("index", "ring"), "tuck", 0.0),
}


def _unit(x: float, y: float) -> tuple[float, float]:
    length = math.hypot(x, y) or 1.0
    return x / length, y / length


def _rotate(x: float, y: float, degrees: float) -> tuple[float, float]:
    radians = math.radians(degrees)
    cos, sin = math.cos(radians), math.sin(radians)
    return x * cos - y * sin, x * sin + y * cos


def _finger(name: str, extended: bool) -> list[tuple[float, float]]:
    """Three points (PIP, DIP, TIP) for one finger."""
    base_x, base_y = MCP[name]
    if extended:
        direction = _unit(SPLAY[name], -1.0)
        lengths = SEGMENTS[name]
        points = []
        x, y = base_x, base_y
        for length in lengths:
            x += direction[0] * length
            y += direction[1] * length
            points.append((x, y))
        return points
    # Curled: the joints stay near the knuckle and the tip folds back toward the
    # palm, which is what MediaPipe reports for a closed finger.
    return [
        (base_x, base_y - 0.28),
        (base_x, base_y - 0.20),
        (base_x + 0.02, base_y - 0.02),
    ]


def local_points(pose: str) -> list[tuple[float, float]]:
    """All 21 points of a pose, in hand units, hand upright, wrist at (0, 0)."""
    fingers, thumb, _rotation = POSES[pose]
    points: list[tuple[float, float]] = [WRIST]

    index_tip = None
    if thumb == "pinch":
        index_tip = _finger("index", True)[-1]

    if thumb == "pinch":
        target = (index_tip[0] - 0.02, index_tip[1] + 0.03)
        direction = _unit(target[0] - THUMB_CMC[0], target[1] - THUMB_CMC[1])
        points.append(THUMB_CMC)
        x, y = THUMB_CMC
        for step in (0.26, 0.24):
            x += direction[0] * step
            y += direction[1] * step
            points.append((x, y))
        points.append(target)
    elif thumb == "tuck":
        points.extend([
            THUMB_CMC,
            (THUMB_CMC[0] - 0.06, THUMB_CMC[1] - 0.08),
            (-0.30, -0.55),
            (-0.15, -0.80),
        ])
    elif thumb == "rest":
        # The thumb lying along the outside of the closed fingers, which is how
        # most people make a fist without thinking about where the thumb goes.
        points.extend([
            THUMB_CMC,
            (-0.34, -0.42),
            (-0.32, -0.60),
            (-0.28, -0.74),
        ])
    else:
        direction = _unit(*THUMB_DIRECTIONS[thumb])
        points.append(THUMB_CMC)
        x, y = THUMB_CMC
        for step in THUMB_SEGMENTS:
            x += direction[0] * step
            y += direction[1] * step
            points.append((x, y))

    for name in ORDER:
        points.append(MCP[name])  # knuckle
        points.extend(_finger(name, name in fingers))
    return points


def landmarks(pose: str, *, size: float = 120.0, center: tuple[float, float] = (320.0, 300.0),
              width: int = 640, height: int = 480, rotation: float | None = None,
              jitter: float = 0.0, seed: int = 0) -> list[SimpleNamespace]:
    """Landmarks in the normalised 0..1 form MediaPipe returns."""
    _fingers, _thumb, default_rotation = POSES[pose]
    angle = default_rotation if rotation is None else rotation
    rng = random.Random(seed)
    out = []
    for x, y in local_points(pose):
        rx, ry = _rotate(x, y, angle)
        px = center[0] + rx * size
        py = center[1] + ry * size
        if jitter:
            px += rng.uniform(-jitter, jitter) * size
            py += rng.uniform(-jitter, jitter) * size
        out.append(SimpleNamespace(x=px / width, y=py / height, z=0.0))
    return out


def shifted(pose: str, dx: float, dy: float, **kwargs) -> list[SimpleNamespace]:
    """The same pose moved by (dx, dy) in hand units (used to move the cursor)."""
    center = kwargs.pop("center", (320.0, 300.0))
    size = kwargs.pop("size", 120.0)
    return landmarks(pose, center=(center[0] + dx * size, center[1] + dy * size),
                     size=size, **kwargs)
