"""The on-screen HUD.

English only: OpenCV's text renderer cannot draw Arabic letters, so the HUD
keeps short English labels and the Arabic explanations live in the console,
the log file and the README.
"""

from __future__ import annotations

import time

import cv2
import numpy as np

from .gestures import BY_NAME

GREEN = (80, 220, 120)
AMBER = (60, 190, 255)
RED = (90, 90, 235)
WHITE = (245, 245, 245)
GREY = (150, 150, 150)
DARK = (28, 30, 34)


def _text(frame, text, org, scale=0.6, color=WHITE, thickness=1):
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness,
                cv2.LINE_AA)


def _panel(frame, x, y, width, height, color=DARK, alpha=0.7):
    """A translucent dark box, clipped to the frame."""
    top = max(int(y), 0)
    left = max(int(x), 0)
    bottom = min(int(y + height), frame.shape[0])
    right = min(int(x + width), frame.shape[1])
    if bottom <= top or right <= left:
        return
    roi = frame[top:bottom, left:right]
    patch = np.empty_like(roi)
    patch[:] = color
    cv2.addWeighted(roi, 1.0 - alpha, patch, alpha, 0, roi)


class Hud:
    def __init__(self, settings: dict) -> None:
        self.settings = settings
        self.enabled = bool(settings.get("hud", True))
        self.flash_until = 0.0
        self.last_label = ""
        self.fps = 0.0
        self._frames = 0
        self._started = time.time()
        # The gesture card opens by itself for the first few seconds, so a new
        # user can start without reading anything, and stays available on 'g'.
        self.help_until = self._started + float(settings.get("help_seconds", 8))

    def toggle_help(self) -> bool:
        if time.time() < self.help_until:
            self.help_until = 0.0
            return False
        self.help_until = time.time() + 60.0
        return True

    def flash(self) -> None:
        self.flash_until = time.time() + 0.35

    def draw(self, frame, result, detection, now: float, dragging: bool = False):
        self._frames += 1
        elapsed = max(now - self._started, 1e-6)
        if self._frames % 10 == 0:
            self.fps = self._frames / elapsed

        height, width = frame.shape[:2]
        border_color = GREEN if result.active else GREY
        if now < self.flash_until:
            border_color = AMBER
        cv2.rectangle(frame, (0, 0), (width - 1, height - 1), border_color, 3)

        if not self.enabled:
            return frame

        if now < self.help_until:
            return self._draw_help(frame, width, height)

        _panel(frame, 12, 12, 132, 30)
        status = "PAUSED" if result.paused else "ACTIVE"
        _text(frame, status, (22, 33), 0.55, RED if result.paused else GREEN, 2)

        spec = BY_NAME.get(result.active or "")
        if spec:
            name, action = spec.label_en.split(" - ", 1)
        else:
            name, action = "No gesture", ""
        _panel(frame, 12, 48, min(width - 24, 40 + 13 * len(name)), 34)
        _text(frame, name, (22, 72), 0.72, WHITE, 2)
        if action:
            _panel(frame, 12, 88, min(width - 24, 30 + 11 * len(action)), 30, alpha=0.6)
            _text(frame, f"-> {action}", (22, 109), 0.6, AMBER, 2)

        if dragging:
            _panel(frame, width - 152, 46, 140, 28, alpha=0.6)
            _text(frame, "DRAGGING", (width - 144, 66), 0.55, AMBER, 2)

        if detection is not None:
            _text(frame, f"pinch {detection.pinch_ratio:.2f}", (width - 150, height - 14),
                  0.5, GREY, 1)

        events = list(result.fired)
        if events:
            self.last_label = events[-1][1]
        _panel(frame, 12, height - 92, min(width - 24, 260), 80, alpha=0.55)
        _text(frame, "last actions", (20, height - 70), 0.45, GREY, 1)
        shown = events[-3:][::-1] or ([(None, self.last_label)] if self.last_label else [])
        for index, (_action, label) in enumerate(shown):
            _text(frame, f"- {label}", (20, height - 50 + index * 18), 0.45, WHITE, 1)

        if self.settings.get("show_fps", True):
            _text(frame, f"{self.fps:4.1f} fps", (width - 110, 33), 0.5, GREY, 1)

        return frame

    def _draw_help(self, frame, width: int, height: int):
        """The whole gesture map on screen, two columns, no manual needed."""
        _panel(frame, 0, 0, width, height, DARK, 0.86)
        _text(frame, "HAND CONTROL - gestures", (16, 30), 0.62, WHITE, 2)
        _text(frame, "press g to hide this card", (16, 52), 0.42, GREY, 1)
        rows = [(spec.label_en.split(" - ")[0], spec.label_en.split(" - ")[-1])
                for spec in BY_NAME.values()]
        half = (len(rows) + 1) // 2
        for column in range(2):
            x = 16 + column * (width // 2)
            for index, (name, action) in enumerate(rows[column * half:(column + 1) * half]):
                y = 82 + index * 22
                _text(frame, name, (x, y), 0.44, AMBER, 1)
                _text(frame, action, (x + 128, y), 0.42, WHITE, 1)
        _text(frame, "space pause | h hide hud | r reload settings | q quit",
              (16, height - 14), 0.42, GREY, 1)
        return frame
