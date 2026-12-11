"""Test doubles: a backend that records what the app sends, and a fake clock."""

from __future__ import annotations


class RecordingBackend:
    """Stands in for pyautogui and keeps every call, in order."""

    def __init__(self, screen: tuple[int, int] = (1280, 720),
                 cursor: tuple[int, int] = (640, 360)) -> None:
        self.screen = screen
        self.cursor = cursor
        self.calls: list[tuple] = []

    # -- backend interface -------------------------------------------------
    def size(self) -> tuple[int, int]:
        return self.screen

    def position(self) -> tuple[int, int]:
        return self.cursor

    def move_to(self, x: int, y: int) -> None:
        self.cursor = (x, y)
        self.calls.append(("move_to", x, y))

    def click(self, button: str = "left") -> None:
        self.calls.append(("click", button))

    def double_click(self) -> None:
        self.calls.append(("double_click",))

    def scroll(self, steps: int) -> None:
        self.calls.append(("scroll", steps))

    def mouse_down(self, button: str = "left") -> None:
        self.calls.append(("mouse_down", button))

    def mouse_up(self, button: str = "left") -> None:
        self.calls.append(("mouse_up", button))

    def press(self, key: str) -> None:
        self.calls.append(("press", key))

    def hotkey(self, *keys: str) -> None:
        self.calls.append(("hotkey",) + tuple(keys))

    # -- helpers -----------------------------------------------------------
    def actions(self) -> list[tuple]:
        """Every call except cursor movement."""
        return [call for call in self.calls if call[0] != "move_to"]

    def moves(self) -> list[tuple]:
        return [call for call in self.calls if call[0] == "move_to"]

    def clear(self) -> None:
        self.calls.clear()


class FakeClock:
    def __init__(self, start: float = 0.0, step: float = 1.0 / 25.0) -> None:
        self.t = start
        self.step = step

    def __call__(self) -> float:
        return self.t

    def advance(self, steps: int = 1) -> None:
        self.t += self.step * steps
