"""Runs the real app loop without a camera.

The camera, MediaPipe and pyautogui are replaced by scripted stand-ins, but
everything else is the app itself: `hand_control.main()`, the real
`detect()`, the real `GestureEngine`, the real HUD drawing. Used by the
end-to-end test and by the demo recorder.
"""

from __future__ import annotations

import sys
import types
from dataclasses import dataclass, field
from pathlib import Path

import cv2 as real_cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.hand_geometry import landmarks as build_landmarks  # noqa: E402

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]

FPS = 25.0


class VirtualClock:
    """Time that only moves when the app asks for a frame."""

    def __init__(self, start: float = 1_000.0, fps: float = FPS) -> None:
        self.now = start
        self.step = 1.0 / fps

    def __call__(self) -> float:
        return self.now

    def tick(self) -> None:
        self.now += self.step


@dataclass
class Segment:
    """One gesture held for a number of frames."""

    gesture: str | None
    frames: int
    motion: str = "still"     # "still", "sweep" or "drag"
    title: str = ""           # banner headline, English
    detail: str = ""          # banner subtitle


@dataclass
class Scenario:
    segments: list[Segment] = field(default_factory=list)
    width: int = 640
    height: int = 480
    frame_index: int = 0

    def __post_init__(self) -> None:
        self.starts: list[int] = []
        total = 0
        for segment in self.segments:
            self.starts.append(total)
            total += segment.frames
        self.total_frames = total

    def segment_at(self, index: int) -> Segment | None:
        for start, segment in zip(self.starts, self.segments):
            if start <= index < start + segment.frames:
                return segment
        return None

    def landmarks(self, index: int):
        segment = self.segment_at(index)
        if segment is None or segment.gesture is None:
            return None
        local = index - self.starts[self.segments.index(segment)]
        progress = local / max(1, segment.frames - 1)
        # The app steers with the middle knuckle, one hand size above the wrist,
        # so the wrist sits below the frame centre to put that knuckle at it.
        center = [self.width / 2.0, self.height / 2.0 + 115.0]
        if segment.motion == "sweep":
            # Left edge to the middle: the cursor ends up over the button.
            center[0] = 110.0 + progress * 220.0
            center[1] = self.height / 2.0 + 115.0 + 55.0 * np.sin(progress * 6.283)
        elif segment.motion == "drag":
            # From the middle to the right edge: grab the window, slide it right.
            center[0] = 300.0 + progress * 300.0
            center[1] = self.height / 2.0 + 115.0 + progress * 130.0
        return build_landmarks(
            segment.gesture, center=(center[0], center[1]), size=115.0,
            width=self.width, height=self.height, jitter=0.003, seed=index,
        )


class RecordingBackend:
    """Stands in for pyautogui: records every call, keeps a virtual cursor."""

    def __init__(self, screen: tuple[int, int] = (880, 720)) -> None:
        self.screen = screen
        self.cursor = (440.0, 360.0)
        self.calls: list[tuple] = []
        self.listeners: list = []

    def _record(self, *call) -> None:
        self.calls.append(call)
        for listener in self.listeners:
            listener(*call)

    # pyautogui surface ---------------------------------------------------
    def size(self):
        return self.screen

    def position(self):
        return (int(self.cursor[0]), int(self.cursor[1]))

    def moveTo(self, x, y, **kwargs):
        self.cursor = (float(x), float(y))
        self._record("move_to", int(x), int(y))

    def click(self, button="left", **kwargs):
        self._record("click", button)

    def doubleClick(self, **kwargs):
        self._record("double_click")

    def scroll(self, steps, **kwargs):
        self._record("scroll", int(steps))

    def mouseDown(self, button="left", **kwargs):
        self._record("mouse_down", button)

    def mouseUp(self, button="left", **kwargs):
        self._record("mouse_up", button)

    def press(self, key, **kwargs):
        self._record("press", key)

    def hotkey(self, *keys, **kwargs):
        self._record("hotkey", *keys)

    # helpers -------------------------------------------------------------
    def actions(self) -> list[tuple]:
        return [call for call in self.calls if call[0] != "move_to"]

    def reset(self) -> None:
        self.calls.clear()


class _FakeCapture:
    def __init__(self, scenario: Scenario, background: np.ndarray) -> None:
        self.scenario = scenario
        self.background = background
        self.opened = True

    def isOpened(self) -> bool:
        return self.opened

    def read(self):
        index = self.scenario.frame_index
        if index >= self.scenario.total_frames:
            return False, None
        self.scenario.frame_index = index + 1
        return True, self.background.copy()

    def release(self) -> None:
        self.opened = False


class _FakeHands:
    def __init__(self, scenario: Scenario) -> None:
        self.scenario = scenario

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def process(self, _rgb):
        index = max(0, self.scenario.frame_index - 1)
        points = self.scenario.landmarks(index)
        if not points:
            return types.SimpleNamespace(multi_hand_landmarks=None)
        hand = types.SimpleNamespace(landmark=points)
        return types.SimpleNamespace(multi_hand_landmarks=[hand])


def _draw_landmarks(frame, hand, connections, *_args, **_kwargs):
    height, width = frame.shape[:2]
    points = [(int(point.x * width), int(point.y * height)) for point in hand.landmark]
    for start, end in connections:
        real_cv2.line(frame, points[start], points[end], (120, 200, 255), 2, real_cv2.LINE_AA)
    for x, y in points:
        real_cv2.circle(frame, (x, y), 4, (255, 255, 255), -1, real_cv2.LINE_AA)
        real_cv2.circle(frame, (x, y), 4, (40, 120, 200), 1, real_cv2.LINE_AA)


def camera_background(width: int, height: int) -> np.ndarray:
    """A plain backdrop that reads as a camera feed, clearly marked simulated."""
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    for y in range(height):
        shade = 34 + int(26 * (y / height))
        frame[y, :] = (shade, shade + 4, shade + 10)
    for x in range(0, width, 40):
        real_cv2.line(frame, (x, 0), (x, height), (46, 50, 58), 1)
    for y in range(0, height, 40):
        real_cv2.line(frame, (0, y), (width, y), (46, 50, 58), 1)

    return frame


class AppHarness:
    """Installs the stand-ins and runs the app loop."""

    def __init__(self, scenario: Scenario, backend: RecordingBackend | None = None) -> None:
        self.scenario = scenario
        self.backend = backend or RecordingBackend()
        self.clock = VirtualClock()
        self.frames: list[np.ndarray] = []
        self.background = camera_background(scenario.width, scenario.height)
        self.on_frame = None
        self.printed: list[str] = []
        self.exit_code: int | None = None

    # -- stubs ------------------------------------------------------------
    def _install(self) -> None:
        cv2_stub = types.ModuleType("cv2")
        for name in dir(real_cv2):
            if not name.startswith("__"):
                setattr(cv2_stub, name, getattr(real_cv2, name))
        cv2_stub.VideoCapture = lambda *a, **k: _FakeCapture(self.scenario, self.background)
        cv2_stub.imshow = self._imshow
        cv2_stub.waitKey = lambda delay=0: (
            ord("q") if self.scenario.frame_index >= self.scenario.total_frames else 255)
        cv2_stub.getWindowProperty = lambda *a, **k: 1.0
        cv2_stub.destroyAllWindows = lambda: None
        sys.modules["cv2"] = cv2_stub

        mediapipe_stub = types.ModuleType("mediapipe")
        solutions = types.ModuleType("mediapipe.solutions")
        hands = types.ModuleType("mediapipe.solutions.hands")
        hands.Hands = lambda *a, **k: _FakeHands(self.scenario)
        hands.HAND_CONNECTIONS = HAND_CONNECTIONS
        drawing = types.ModuleType("mediapipe.solutions.drawing_utils")
        drawing.draw_landmarks = _draw_landmarks
        solutions.hands = hands
        solutions.drawing_utils = drawing
        mediapipe_stub.solutions = solutions
        sys.modules["mediapipe"] = mediapipe_stub
        sys.modules["mediapipe.solutions"] = solutions
        sys.modules["mediapipe.solutions.hands"] = hands
        sys.modules["mediapipe.solutions.drawing_utils"] = drawing

        gui = types.ModuleType("pyautogui")
        gui.PAUSE = 0
        gui.FAILSAFE = False
        for name in ("size", "position", "moveTo", "click", "doubleClick", "scroll",
                     "mouseDown", "mouseUp", "press", "hotkey"):
            setattr(gui, name, getattr(self.backend, name))
        sys.modules["pyautogui"] = gui

        # A virtual clock so the whole run is deterministic and instant.
        import time as time_module

        self._time_module = time_module
        self._real_time = time_module.time
        self._real_monotonic = time_module.monotonic
        time_module.monotonic = self.clock
        time_module.time = self.clock

    def _imshow(self, _name, frame) -> None:
        self.frames.append(frame.copy())
        if self.on_frame is not None:
            self.on_frame(frame, self.scenario.frame_index)
        self.clock.tick()

    # -- run --------------------------------------------------------------
    def run(self, config_path: str | Path) -> int:
        self._install()
        for name in [n for n in list(sys.modules) if n.startswith("hc.") or n == "hc"]:
            del sys.modules[name]
        sys.modules.pop("hand_control", None)
        import hand_control

        try:
            self.exit_code = hand_control.main(["--config", str(config_path)])
        finally:
            self._time_module.time = self._real_time
            self._time_module.monotonic = self._real_monotonic
        return self.exit_code
