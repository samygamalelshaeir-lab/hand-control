"""Gesture recognition for Hand Control.

All of it works on MediaPipe's 21 hand landmarks and plain geometry, so the
same code runs on a camera feed and on scripted landmarks in the tests.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

WRIST = 0
THUMB_CMC, THUMB_MCP, THUMB_IP, THUMB_TIP = 1, 2, 3, 4
INDEX_MCP, INDEX_PIP, INDEX_DIP, INDEX_TIP = 5, 6, 7, 8
MIDDLE_MCP, MIDDLE_PIP, MIDDLE_DIP, MIDDLE_TIP = 9, 10, 11, 12
RING_MCP, RING_PIP, RING_DIP, RING_TIP = 13, 14, 15, 16
PINKY_MCP, PINKY_PIP, PINKY_DIP, PINKY_TIP = 17, 18, 19, 20

FINGERS = {
    "index": (INDEX_PIP, INDEX_TIP),
    "middle": (MIDDLE_PIP, MIDDLE_TIP),
    "ring": (RING_PIP, RING_TIP),
    "pinky": (PINKY_PIP, PINKY_TIP),
}


@dataclass(frozen=True)
class Gesture:
    """One pose and the action it fires."""

    name: str
    action: str
    label_en: str
    label_ar: str
    mode: str  # "move", "drag", "once" or "repeat"


GESTURES: tuple[Gesture, ...] = (
    Gesture("palm", "move_cursor", "Open palm - move the cursor",
            "كف مفتوح - تحريك المؤشر", "move"),
    Gesture("fist", "left_click", "Closed fist - left click",
            "قبضة - كليك شمال", "once"),
    Gesture("pinch", "drag", "Pinch - grab and drag (hold, then release)",
            "قرصة - سحب وإفلات (امسك ثم سيب)", "drag"),
    Gesture("two_fingers", "right_click", "Two fingers - right click",
            "صبعين - كليك يمين", "once"),
    Gesture("three_fingers", "double_click", "Three fingers - double click",
            "تلات صوابع - دبل كليك", "once"),
    Gesture("three_left", "back", "Three fingers pointing left - back",
            "تلات صوابع للشمال - رجوع", "once"),
    Gesture("three_right", "forward", "Three fingers pointing right - forward",
            "تلات صوابع لليمين - تقدّم", "once"),
    Gesture("four_fingers", "alt_tab", "Four fingers - switch window (alt+tab)",
            "أربع صوابع - تبديل النوافذ", "once"),
    Gesture("index_up", "scroll_up", "One finger up - scroll up",
            "صبع واحد لفوق - سكرول فوق", "repeat"),
    Gesture("index_down", "scroll_down", "One finger down - scroll down",
            "صبع واحد تحت - سكرول تحت", "repeat"),
    Gesture("index_right", "arrow_right", "One finger right - right arrow",
            "صبع واحد لليمين - سهم يمين", "repeat"),
    Gesture("index_left", "arrow_left", "One finger left - left arrow",
            "صبع واحد للشمال - سهم شمال", "repeat"),
    Gesture("thumb_up", "volume_up", "Thumbs up - volume up",
            "إبهام لفوق - صوت أعلى", "repeat"),
    Gesture("thumb_down", "volume_down", "Thumbs down - volume down",
            "إبهام لتحت - صوت أوطى", "repeat"),
    Gesture("thumb_right", "next_track", "Thumb right - next track",
            "إبهام لليمين - المقطع اللي بعده", "once"),
    Gesture("thumb_left", "prev_track", "Thumb left - previous track",
            "إبهام للشمال - المقطع اللي قبله", "once"),
    Gesture("rock", "play_pause", "Index and pinky - play / pause",
            "صبعين مفرودين (روك) - تشغيل / إيقاف", "once"),
    Gesture("pinky", "mute", "Pinky only - mute",
            "خنصر بس - كتم الصوت", "once"),
    Gesture("gun_up", "zoom_in", "L shape, thumb up - zoom in",
            "شكل L والإبهام لفوق - تكبير", "repeat"),
    Gesture("gun_down", "zoom_out", "L shape, thumb down - zoom out",
            "شكل L والإبهام لتحت - تصغير", "repeat"),
)

BY_NAME: dict[str, Gesture] = {gesture.name: gesture for gesture in GESTURES}


@dataclass
class Detection:
    """What the detector saw in one frame."""

    name: Optional[str]
    pinch_ratio: float
    extended: dict[str, bool]
    thumb_extended: bool
    thumb_distance: float
    thumb_outside: bool
    thumb_direction: Optional[str]
    index_direction: Optional[str]

    @property
    def gesture(self) -> Optional[Gesture]:
        return BY_NAME.get(self.name) if self.name else None


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _direction(dx: float, dy: float, minimum: float) -> Optional[str]:
    length = math.hypot(dx, dy)
    if length == 0 or length < minimum:
        return None
    if abs(dx) >= abs(dy):
        return "right" if dx > 0 else "left"
    return "down" if dy > 0 else "up"


def detect(landmarks: Sequence, width: int, height: int, settings: dict) -> Detection:
    """Classify one frame's landmarks.

    Returns a Detection whose ``name`` is one of GESTURES or None when the
    hand is in a pose the app does not use.
    """

    def pt(index: int) -> tuple[float, float]:
        point = landmarks[index]
        return point.x * width, point.y * height

    wrist = pt(WRIST)
    size = _dist(wrist, pt(MIDDLE_MCP))
    empty = Detection(None, 0.0, {}, False, 0.0, False, None, None)
    if size <= 0:
        return empty

    extended_ratio = float(settings.get("extended_ratio", 1.08))
    folded_ratio = float(settings.get("folded_ratio", 0.90))
    thumb_ratio = float(settings.get("thumb_extended_ratio", 0.42))
    pinch_threshold = float(settings.get("pinch_threshold", 0.35))
    min_point = float(settings.get("point_min_length", 0.45)) * size

    extended: dict[str, bool] = {}
    folded: dict[str, bool] = {}
    for name, (pip, tip) in FINGERS.items():
        tip_distance = _dist(wrist, pt(tip))
        pip_distance = _dist(wrist, pt(pip))
        extended[name] = tip_distance > pip_distance * extended_ratio
        folded[name] = tip_distance <= pip_distance * folded_ratio

    thumb_tip = pt(THUMB_TIP)
    thumb_base = pt(THUMB_MCP)
    # How far the thumb tip sits from the middle of the palm tells an open thumb
    # apart from one tucked across the palm (a fist), whatever direction it points.
    palm_center = ((pt(INDEX_MCP)[0] + pt(PINKY_MCP)[0]) / 2.0,
                   (pt(INDEX_MCP)[1] + pt(PINKY_MCP)[1]) / 2.0)
    thumb_distance = _dist(thumb_tip, palm_center) / size
    thumb_extended = thumb_distance > thumb_ratio
    thumb_tucked = thumb_distance < float(settings.get("thumb_tucked_ratio", 0.32))
    # A thumb lying against the closed fingers stays inside the knuckles. A thumb
    # held out for thumbs up / down / left / right reaches well past them. This is
    # what tells a fist with a resting thumb apart from a thumb gesture, and it
    # does not care which way round the hand is or how big it is.
    knuckle_distance = _dist(pt(INDEX_MCP), palm_center) / size
    thumb_outside = (knuckle_distance > 0 and thumb_distance >
                     knuckle_distance * float(settings.get("thumb_out_ratio", 1.8)))
    thumb_vector = (thumb_tip[0] - thumb_base[0], thumb_tip[1] - thumb_base[1])
    thumb_direction = _direction(
        thumb_vector[0], thumb_vector[1],
        float(settings.get("thumb_min_length", 0.30)) * size,
    )

    index_vector = (pt(INDEX_TIP)[0] - pt(INDEX_MCP)[0], pt(INDEX_TIP)[1] - pt(INDEX_MCP)[1])
    index_direction = _direction(index_vector[0], index_vector[1], min_point)

    pinch_ratio = _dist(thumb_tip, pt(INDEX_TIP)) / size

    result = Detection(None, pinch_ratio, extended, thumb_extended, thumb_distance,
                       thumb_outside, thumb_direction, index_direction)

    def only(*wanted: str) -> bool:
        return all(extended[f] == (f in wanted) for f in FINGERS)

    # 1) Pinch: thumb tip touching the index tip, index not folded into the palm.
    if pinch_ratio < pinch_threshold and not folded["index"]:
        result.name = "pinch"
        return result

    # 2) Open hand: the cursor follows it. A thumb tucked hard across the palm
    #    turns the same open hand into the window switcher, and everything else
    #    stays the cursor so a lazy thumb never switches windows by accident.
    if only("index", "middle", "ring", "pinky"):
        result.name = "four_fingers" if thumb_tucked else "palm"
        return result

    # 4) Three fingers: double click, or back / forward when pointing sideways.
    if only("index", "middle", "ring"):
        if index_direction == "left":
            result.name = "three_left"
        elif index_direction == "right":
            result.name = "three_right"
        else:
            result.name = "three_fingers"
        return result

    # 5) Two fingers: right click.
    if only("index", "middle"):
        result.name = "two_fingers"
        return result

    # 6) Index and pinky: play / pause.
    if only("index", "pinky"):
        result.name = "rock"
        return result

    # 7) One finger.
    if only("index"):
        if thumb_extended:
            if thumb_direction == "up":
                result.name = "gun_up"
            elif thumb_direction == "down":
                result.name = "gun_down"
            return result
        if index_direction == "up":
            result.name = "index_up"
        elif index_direction == "down":
            result.name = "index_down"
        elif index_direction == "right":
            result.name = "index_right"
        elif index_direction == "left":
            result.name = "index_left"
        return result

    # 8) Pinky only: mute.
    if only("pinky"):
        result.name = "pinky"
        return result

    # 9) No fingers and the thumb held out past the knuckles: volume and track
    #    control by thumb direction. A closed hand whose thumb only rests against
    #    the fingers falls through to the fist below, because that is the hand
    #    everyone makes when they mean to click.
    if only() and thumb_extended and thumb_outside:
        result.name = {
            "up": "thumb_up",
            "down": "thumb_down",
            "right": "thumb_right",
            "left": "thumb_left",
        }.get(thumb_direction or "")
        return result

    # 10) Closed fist: left click.
    if only() and folded["index"] and folded["middle"] and folded["ring"] and folded["pinky"]:
        result.name = "fist"
        return result

    return result


def palm_point(landmarks: Sequence, width: int, height: int) -> tuple[float, float]:
    """Middle finger base: a steady point in the middle of the hand."""
    point = landmarks[MIDDLE_MCP]
    return point.x * width, point.y * height


def map_to_screen(px: float, py: float, width: int, height: int,
                  screen_width: int, screen_height: int, settings: dict) -> tuple[float, float]:
    """Map a point in the camera frame to a point on the screen.

    The outer ``mouse_margin`` of the frame is ignored so the cursor can reach
    the screen edges without the hand leaving the picture.
    """
    margin = float(settings.get("mouse_margin", 0.15))
    span = 1.0 - 2.0 * margin
    nx = (px / width - margin) / span if span > 0 else 0.5
    ny = (py / height - margin) / span if span > 0 else 0.5
    nx = min(max(nx, 0.0), 1.0)
    ny = min(max(ny, 0.0), 1.0)

    sensitivity = float(settings.get("mouse_sensitivity", 1.0))
    if sensitivity != 1.0:
        nx = min(max(0.5 + (nx - 0.5) * sensitivity, 0.0), 1.0)
        ny = min(max(0.5 + (ny - 0.5) * sensitivity, 0.0), 1.0)

    return nx * (screen_width - 1), ny * (screen_height - 1)
