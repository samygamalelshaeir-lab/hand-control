"""The gesture state machine.

It takes the pose recognised in each frame and decides when to fire an action:

* a pose must stay the same for a few frames before it counts (no twitches),
* one-shot gestures fire once per pose and re-arm only after the hand moves,
* repeat gestures (volume, scroll, arrows, zoom) fire, then again on an interval,
* the open palm and the pinch move the cursor every frame,
* a pinch presses the mouse button down and releasing it lets go (drag and drop).
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Optional

from .actions import ActionController
from .gestures import BY_NAME, map_to_screen

#: Which setting holds the repeat interval for an action.
REPEAT_INTERVALS = {
    "scroll_up": "scroll_interval",
    "scroll_down": "scroll_interval",
    "volume_up": "volume_interval",
    "volume_down": "volume_interval",
    "arrow_left": "arrow_interval",
    "arrow_right": "arrow_interval",
    "zoom_in": "zoom_interval",
    "zoom_out": "zoom_interval",
}


@dataclass
class FrameResult:
    """What the engine did with one frame."""

    active: Optional[str] = None
    fired: list[tuple[str, str]] = field(default_factory=list)
    dragging: bool = False
    cursor: Optional[tuple[float, float]] = None
    paused: bool = False

    @property
    def fired_actions(self) -> list[str]:
        return [action for action, _ in self.fired]


class GestureEngine:
    def __init__(self, controller: ActionController, settings: dict,
                 clock=time.monotonic) -> None:
        self.controller = controller
        self.settings = settings
        self.clock = clock
        self.screen_width, self.screen_height = controller.backend.size()

        self.paused = False
        self.candidate: Optional[str] = None
        self.stable = 0
        self.active: Optional[str] = None
        self.latched: set[str] = set()
        self.last_once = float("-inf")
        self.last_repeat: dict[str, float] = {}
        self.dragging = False
        self.smooth: Optional[list[float]] = None
        self.events: deque[tuple[float, str]] = deque(maxlen=5)
        self.cursor: Optional[tuple[float, float]] = None
        self.frame_count = 0

    # ---------------------------------------------------------------- helpers
    def _emit(self, result: FrameResult, action: str) -> None:
        label = self.controller.fire(action)
        result.fired.append((action, label))
        self.events.appendleft((self.clock(), label))

    def _move_cursor(self, palm_xy, frame_width: int, frame_height: int,
                     smoothing_key: str) -> None:
        if palm_xy is None:
            return
        target_x, target_y = map_to_screen(
            palm_xy[0], palm_xy[1], frame_width, frame_height,
            self.screen_width, self.screen_height, self.settings,
        )
        if self.smooth is None:
            # Start from the real cursor so the first move glides instead of jumping.
            position = self.controller.backend.position()
            self.smooth = [float(position[0]), float(position[1])]
        smoothing = float(self.settings.get(smoothing_key, 0.35))
        smoothing = min(max(smoothing, 0.02), 1.0)
        self.smooth[0] += (target_x - self.smooth[0]) * smoothing
        self.smooth[1] += (target_y - self.smooth[1]) * smoothing
        x, y = int(round(self.smooth[0])), int(round(self.smooth[1]))
        self.controller.backend.move_to(x, y)
        self.cursor = (x, y)

    def toggle_pause(self) -> bool:
        self.paused = not self.paused
        if self.paused and self.dragging:
            self.dragging = False
            self.controller.fire("drag_end")
        self.smooth = None
        return self.paused

    def reset(self) -> None:
        """Forget the current pose, e.g. after reloading the settings."""
        self.candidate = None
        self.stable = 0
        self.active = None
        self.latched.clear()
        self.last_repeat.clear()
        self.smooth = None

    # ----------------------------------------------------------------- update
    def update(self, name: Optional[str], palm_xy=None,
               frame_width: int = 640, frame_height: int = 480) -> FrameResult:
        self.frame_count += 1
        result = FrameResult(paused=self.paused)
        now = self.clock()

        if self.paused:
            if self.dragging:
                self.dragging = False
                result.dragging = False
            return result

        # Debounce: the pose has to hold for a few frames before it counts.
        if name != self.candidate:
            self.candidate = name
            self.stable = 1
            self.active = None
            self.latched.clear()
            self.last_repeat.clear()
        else:
            self.stable += 1

        if self.stable >= max(1, int(self.settings.get("stable_frames", 3))):
            self.active = self.candidate

        gesture = self.active
        result.active = gesture

        # A drag ends as soon as the hand leaves the pinch.
        if self.dragging and gesture != "pinch":
            self.dragging = False
            self._emit(result, "drag_end")

        if gesture == "palm":
            self._move_cursor(palm_xy, frame_width, frame_height, "mouse_smoothing")
        elif gesture == "pinch":
            if not self.dragging:
                self.dragging = True
                self.smooth = None
                self._emit(result, "drag_start")
            self._move_cursor(palm_xy, frame_width, frame_height, "drag_smoothing")
        else:
            self.smooth = None
            spec = BY_NAME.get(gesture or "")
            if spec is None:
                result.dragging = self.dragging
                return result

            if spec.mode == "once":
                if (gesture not in self.latched
                        and now - self.last_once >= float(self.settings.get("cooldown_seconds", 0.35))):
                    self._emit(result, spec.action)
                    self.latched.add(gesture)
                    self.last_once = now
            elif spec.mode == "repeat":
                interval = float(self.settings.get(REPEAT_INTERVALS.get(spec.action, ""), 0.12))
                last = self.last_repeat.get(gesture)
                if last is None or now - last >= interval:
                    self._emit(result, spec.action)
                    self.last_repeat[gesture] = now

        result.dragging = self.dragging
        result.cursor = self.cursor
        return result
