"""Turning gestures into real mouse and keyboard actions.

The controller talks to a small backend interface, so the tests (and the demo
recorder) can swap pyautogui for a recorder that checks exactly what was sent.
"""

from __future__ import annotations

from typing import Protocol, Sequence


class Backend(Protocol):
    def size(self) -> tuple[int, int]: ...
    def position(self) -> tuple[int, int]: ...
    def move_to(self, x: int, y: int) -> None: ...
    def click(self, button: str = "left") -> None: ...
    def double_click(self) -> None: ...
    def scroll(self, steps: int) -> None: ...
    def mouse_down(self, button: str = "left") -> None: ...
    def mouse_up(self, button: str = "left") -> None: ...
    def press(self, key: str) -> None: ...
    def hotkey(self, *keys: str) -> None: ...


class PyAutoGuiBackend:
    """The real thing: pyautogui, with the failsafe corner disabled."""

    def __init__(self) -> None:
        import pyautogui

        pyautogui.PAUSE = 0
        pyautogui.FAILSAFE = False
        self._gui = pyautogui

    def size(self) -> tuple[int, int]:
        return tuple(self._gui.size())

    def position(self) -> tuple[int, int]:
        point = self._gui.position()
        return int(point[0]), int(point[1])

    def move_to(self, x: int, y: int) -> None:
        self._gui.moveTo(x, y, _pause=False)

    def click(self, button: str = "left") -> None:
        self._gui.click(button=button)

    def double_click(self) -> None:
        self._gui.doubleClick()

    def scroll(self, steps: int) -> None:
        self._gui.scroll(steps)

    def mouse_down(self, button: str = "left") -> None:
        self._gui.mouseDown(button=button)

    def mouse_up(self, button: str = "left") -> None:
        self._gui.mouseUp(button=button)

    def press(self, key: str) -> None:
        self._gui.press(key)

    def hotkey(self, *keys: str) -> None:
        self._gui.hotkey(*keys)


def parse_shortcut(spec: str) -> list[str]:
    """'ctrl+=' -> ['ctrl', '=']; 'alt+tab' -> ['alt', 'tab']."""
    return [part.strip() for part in str(spec).split("+") if part.strip()]


class ActionController:
    """Fires named actions through the backend and reports a short label."""

    #: Actions that are a plain key press.
    KEYS = {
        "volume_up": "volumeup",
        "volume_down": "volumedown",
        "play_pause": "playpause",
        "next_track": "nexttrack",
        "prev_track": "prevtrack",
        "mute": "volumemute",
        "arrow_left": "left",
        "arrow_right": "right",
    }

    #: Actions that are a key combination, configured in settings["shortcuts"].
    COMBOS = ("back", "forward", "alt_tab", "zoom_in", "zoom_out")

    LABELS = {
        "left_click": "Left click",
        "right_click": "Right click",
        "double_click": "Double click",
        "drag_start": "Drag - mouse down",
        "drag_end": "Drop - mouse up",
        "scroll_up": "Scroll up",
        "scroll_down": "Scroll down",
        "volume_up": "Volume up",
        "volume_down": "Volume down",
        "play_pause": "Play / pause",
        "next_track": "Next track",
        "prev_track": "Previous track",
        "mute": "Mute",
        "arrow_left": "Left arrow",
        "arrow_right": "Right arrow",
        "back": "Back",
        "forward": "Forward",
        "alt_tab": "Switch window",
        "zoom_in": "Zoom in",
        "zoom_out": "Zoom out",
    }

    def __init__(self, backend: Backend, settings: dict) -> None:
        self.backend = backend
        self.settings = settings
        self.history: list[str] = []

    def label(self, action: str) -> str:
        return self.LABELS.get(action, action.replace("_", " ").title())

    def fire(self, action: str) -> str:
        """Send the action. Returns the label shown in the HUD."""
        shortcuts = self.settings.get("shortcuts", {})
        scroll_step = int(self.settings.get("scroll_step", 2))

        if action == "left_click":
            self.backend.click("left")
        elif action == "right_click":
            self.backend.click("right")
        elif action == "double_click":
            self.backend.double_click()
        elif action == "drag_start":
            self.backend.mouse_down("left")
        elif action == "drag_end":
            self.backend.mouse_up("left")
        elif action == "scroll_up":
            self.backend.scroll(abs(scroll_step))
        elif action == "scroll_down":
            self.backend.scroll(-abs(scroll_step))
        elif action in self.KEYS:
            self.backend.press(self.KEYS[action])
        elif action in self.COMBOS:
            keys: Sequence[str] = parse_shortcut(shortcuts.get(action, ""))
            if keys:
                self.backend.hotkey(*keys)
        else:
            raise ValueError(f"Unknown action: {action}")

        label = self.label(action)
        self.history.append(action)
        del self.history[:-20]
        return label
