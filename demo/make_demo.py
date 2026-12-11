#!/usr/bin/env python3
"""Record the Hand Control demo video.

The app itself runs: `hand_control.main()`, the real detector, the real engine,
the real HUD. Only the camera, MediaPipe's hand detection and pyautogui are
scripted (see tests/app_harness.py), because there is no camera here and the
hand is simulated. Every click, scroll, key press and drag in the video comes
from the app's own code reacting to the scripted landmarks.

    python demo/make_demo.py --out /downloads/hand-control-demo-v2.mp4
"""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests.app_harness import AppHarness, RecordingBackend, Scenario, Segment  # noqa: E402

CANVAS_W, CANVAS_H = 1280, 720
DESKTOP_W = 880
FPS = 25

BG = (26, 28, 33)
PANEL = (38, 41, 48)
PANEL_HI = (52, 56, 64)
LINE = (66, 70, 80)
TEXT = (238, 240, 244)
DIM = (150, 155, 165)
ACCENT = (90, 200, 255)
GREEN = (110, 220, 140)
AMBER = (70, 190, 255)

#: gesture order in the video, with the frames held for each
ORDER = [
    ("palm", 62), ("fist", 46), ("two_fingers", 48), ("three_fingers", 48),
    ("pinch", 74), ("index_up", 52), ("index_down", 52),
    ("index_right", 44), ("index_left", 44),
    ("three_right", 46), ("three_left", 46), ("four_fingers", 48),
    ("thumb_up", 52), ("thumb_down", 52),
    ("thumb_right", 44), ("thumb_left", 44),
    ("rock", 46), ("pinky", 46), ("gun_up", 48), ("gun_down", 48),
]

MOTION = {"palm": "sweep", "pinch": "drag"}


def text(canvas, message, org, scale=0.5, color=TEXT, thickness=1, font=cv2.FONT_HERSHEY_SIMPLEX):
    cv2.putText(canvas, message, org, font, scale, color, thickness, cv2.LINE_AA)


def panel(canvas, x0, y0, x1, y1, color=PANEL, alpha=1.0, border=None):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    if x1 <= x0 or y1 <= y0:
        return
    roi = canvas[y0:y1, x0:x1]
    patch = np.empty_like(roi)
    patch[:] = color
    if alpha >= 1.0:
        roi[:] = patch
    else:
        cv2.addWeighted(roi, 1.0 - alpha, patch, alpha, 0, roi)
    if border:
        cv2.rectangle(canvas, (x0, y0), (x1 - 1, y1 - 1), border, 1)


class Desktop:
    """A mock desktop that reacts to the app's real mouse and keyboard calls."""

    WINDOW = [40, 150, 620, 540]
    ROWS = ["Report.pdf", "Photo.jpg", "Song.mp3", "Notes.txt",
            "Invoice.pdf", "Video.mp4", "Backup.zip", "Plan.docx",
            "Resume.pdf", "Budget.xlsx", "Logo.png", "Archive.zip"]

    def __init__(self) -> None:
        self.cursor = (440.0, 360.0)
        self.card = [365, 315, 515, 405]   # the draggable file card, centred on the cursor
        self.card_open = False
        self.frame = 0
        self.clicks = 0
        self.right_clicks = 0
        self.double_clicks = 0
        self.scroll = 3
        self.zoom = 100
        self.volume = 45
        self.muted = False
        self.playing = True
        self.track = 0
        self.seek = 40
        self.page = 1
        self.active_tab = 0
        self.dragging = False
        self.grab = (0, 0)
        self.context = None
        self.toasts: list[list] = []
        self.ripples: list[list] = []
        self.flash = 0
        self.opened_row = 0

    # -- reactions ---------------------------------------------------------
    def toast(self, message: str, color=ACCENT) -> None:
        self.toasts.append([message, self.frame, color])

    def apply(self, *call) -> None:
        kind = call[0]
        if kind == "move_to":
            self.cursor = (float(call[1]), float(call[2]))
            if self.dragging:
                width = self.card[2] - self.card[0]
                height = self.card[3] - self.card[1]
                left = min(max(self.cursor[0] - self.grab[0], 20), 868 - width - 8)
                top = min(max(self.cursor[1] - self.grab[1], 140), 700 - height - 8)
                self.card = [int(left), int(top), int(left + width), int(top + height)]
        elif kind == "click" and call[1] == "left":
            self.clicks += 1
            self.flash = self.frame
            self.context = None
            self.ripples.append([self.cursor[0], self.cursor[1], self.frame])
            self.card_open = False
            if self.inside_card(self.cursor):
                self.toast("Card selected", GREEN)
            else:
                self.toast("Left click")
        elif kind == "click" and call[1] == "right":
            self.right_clicks += 1
            self.context = (self.cursor[0], self.cursor[1], self.frame)
            self.ripples.append([self.cursor[0], self.cursor[1], self.frame])
            self.toast("Right click - context menu")
        elif kind == "double_click":
            self.double_clicks += 1
            self.opened_row = 2
            self.card_open = True
            self.ripples.append([self.cursor[0], self.cursor[1], self.frame])
            self.toast("Double click - card opened", GREEN)
        elif kind == "scroll":
            self.scroll = min(len(self.ROWS) - 4, max(0, self.scroll - call[1]))
            self.toast(f"Scroll {'up' if call[1] > 0 else 'down'}")
        elif kind == "mouse_down":
            self.dragging = True
            self.card_open = False
            self.grab = (self.cursor[0] - self.card[0], self.cursor[1] - self.card[1])
            self.toast("Grab - mouse button down", AMBER)
        elif kind == "mouse_up":
            self.dragging = False
            in_zone = self.card[0] > 620
            self.toast("Dropped in the album" if in_zone else "Dropped - mouse button up", GREEN)
        elif kind == "press":
            key = call[1]
            if key == "volumeup":
                self.volume = min(100, self.volume + 6)
                self.muted = False
                self.toast(f"Volume {self.volume}%")
            elif key == "volumedown":
                self.volume = max(0, self.volume - 6)
                self.toast(f"Volume {self.volume}%")
            elif key == "volumemute":
                self.muted = not self.muted
                self.toast("Muted" if self.muted else "Sound on")
            elif key == "playpause":
                self.playing = not self.playing
                self.toast("Playing" if self.playing else "Paused")
            elif key == "nexttrack":
                self.track = (self.track + 1) % 3
                self.toast("Next track")
            elif key == "prevtrack":
                self.track = (self.track - 1) % 3
                self.toast("Previous track")
            elif key == "right":
                self.seek = min(100, self.seek + 7)
                self.toast("Right arrow - seek forward")
            elif key == "left":
                self.seek = max(0, self.seek - 7)
                self.toast("Left arrow - seek back")
        elif kind == "hotkey":
            keys = call[1:]
            if keys == ("alt", "tab"):
                self.active_tab = (self.active_tab + 1) % 3
                self.toast(f"Window switched to {['Browser', 'Files', 'Editor'][self.active_tab]}")
            elif keys == ("alt", "left"):
                self.page = max(1, self.page - 1)
                self.toast("Back")
            elif keys == ("alt", "right"):
                self.page = min(3, self.page + 1)
                self.toast("Forward")
            elif keys == ("ctrl", "="):
                self.zoom = min(200, self.zoom + 10)
                self.toast(f"Zoom {self.zoom}%")
            elif keys == ("ctrl", "-"):
                self.zoom = max(60, self.zoom - 10)
                self.toast(f"Zoom {self.zoom}%")

    def inside_card(self, point) -> bool:
        x0, y0, x1, y1 = self.card
        return x0 <= point[0] <= x1 and y0 <= point[1] <= y1

    # -- drawing -----------------------------------------------------------
    def render(self, canvas) -> None:
        canvas[:] = BG
        for x in range(0, DESKTOP_W, 40):
            cv2.line(canvas, (x, 0), (x, CANVAS_H), (32, 34, 40), 1)
        for y in range(0, CANVAS_H, 40):
            cv2.line(canvas, (0, y), (DESKTOP_W, y), (32, 34, 40), 1)

        self._draw_tabs(canvas)
        self._draw_window(canvas)
        self._draw_media(canvas)
        self._draw_page(canvas)
        self._draw_card(canvas)
        self._draw_toasts(canvas)
        self._draw_context(canvas)
        self._draw_ripples(canvas)
        self._draw_cursor(canvas)

    def _draw_tabs(self, canvas) -> None:
        panel(canvas, 12, 84, 868, 132, PANEL, 1.0, LINE)
        labels = ["Browser", "Files", "Editor"]
        x = 26
        for index, label in enumerate(labels):
            active = index == self.active_tab
            width = 18 + 9 * len(label)
            panel(canvas, x, 92, x + width, 124, PANEL_HI if active else PANEL,
                  1.0, ACCENT if active else LINE)
            text(canvas, label, (x + 9, 113), 0.45, TEXT if active else DIM,
                 1)
            x += width + 8
        page_names = {1: "Home", 2: "Docs", 3: "Files"}
        text(canvas, f"page: {page_names[self.page]}", (300, 113), 0.45, DIM, 1)
        # back / forward arrows
        cv2.arrowedLine(canvas, (760, 108), (738, 108), ACCENT, 2, tipLength=0.4)
        cv2.arrowedLine(canvas, (782, 108), (804, 108), ACCENT, 2, tipLength=0.4)
        text(canvas, "alt+left / alt+right", (700, 128), 0.36, DIM, 1)

    def _draw_window(self, canvas) -> None:
        x0, y0, x1, y1 = (int(value) for value in self.WINDOW)
        panel(canvas, x0, y0, x1, y1, PANEL, 1.0, ACCENT if self.dragging else LINE)
        panel(canvas, x0, y0, x1, y0 + 32, PANEL_HI, 1.0, LINE)
        text(canvas, "Files - 12 items", (x0 + 12, y0 + 22), 0.45, TEXT, 1)
        for dot in range(3):
            cv2.circle(canvas, (x1 - 20 - dot * 16, y0 + 16), 4, (90, 94, 104), -1)

        rows = self.ROWS
        for index in range(4):
            row = index + self.scroll
            if row >= len(rows):
                break
            ry0 = y0 + 44 + index * 54
            opened = row == self.opened_row and self.opened_row == 2
            panel(canvas, x0 + 12, ry0, x0 + 268, ry0 + 44,
                  (60, 90, 70) if opened else (44, 47, 55), 1.0, LINE)
            text(canvas, rows[row], (x0 + 24, ry0 + 28), 0.45, TEXT if opened else DIM, 1)
            if opened:
                text(canvas, "open", (x0 + 220, ry0 + 28), 0.4, GREEN, 1)

        text(canvas, f"clicks: {self.clicks}   double: {self.double_clicks}",
             (56, 512), 0.42, DIM, 1)

    def _draw_media(self, canvas) -> None:
        panel(canvas, 636, 150, 868, 540, PANEL, 1.0, LINE)
        text(canvas, "Now playing", (648, 176), 0.42, DIM, 1)
        tracks = ["Neon Walk", "Slow Drive", "Night Bus"]
        text(canvas, tracks[self.track], (648, 202), 0.5, TEXT, 1)

        cx, cy = 752, 250
        cv2.circle(canvas, (cx, cy), 30, PANEL_HI, -1)
        cv2.circle(canvas, (cx, cy), 30, LINE, 1)
        if self.playing:
            cv2.rectangle(canvas, (cx - 9, cy - 12), (cx - 3, cy + 12), TEXT, -1)
            cv2.rectangle(canvas, (cx + 3, cy - 12), (cx + 9, cy + 12), TEXT, -1)
        else:
            cv2.fillPoly(canvas, [np.array([[cx - 8, cy - 13], [cx - 8, cy + 13],
                                            [cx + 13, cy]])], TEXT)

        text(canvas, "seek", (648, 306), 0.4, DIM, 1)
        panel(canvas, 648, 316, 856, 328, PANEL_HI, 1.0, LINE)
        panel(canvas, 648, 316, 648 + int(208 * self.seek / 100), 328, ACCENT, 1.0)
        text(canvas, f"{self.seek}%", (800, 306), 0.4, DIM, 1)

        text(canvas, "volume", (648, 366), 0.4, DIM, 1)
        panel(canvas, 648, 376, 856, 392, PANEL_HI, 1.0, LINE)
        filled = 0 if self.muted else int(208 * self.volume / 100)
        panel(canvas, 648, 376, 648 + filled, 392, GREEN, 1.0)
        text(canvas, f"{0 if self.muted else self.volume}%", (800, 366), 0.4, DIM, 1)
        if self.muted:
            cv2.line(canvas, (700, 376), (720, 392), (90, 90, 235), 2)
        text(canvas, "muted" if self.muted else "sound on", (648, 416), 0.42,
             (90, 90, 235) if self.muted else DIM, 1)

        text(canvas, f"zoom {self.zoom}%", (648, 462), 0.5, ACCENT, 1)
        panel(canvas, 648, 472, 856, 520, PANEL_HI, 1.0, LINE)
        inner = 196 * self.zoom / 200
        panel(canvas, 658 + (196 - inner) / 2, 478 + (36 - inner * 36 / 196) / 2,
              658 + (196 + inner) / 2, 478 + (36 + inner * 36 / 196) / 2,
              (60, 120, 160), 1.0)

    def _draw_card(self, canvas) -> None:
        x0, y0, x1, y1 = self.card
        flash = self.frame - self.flash < 8
        fill = GREEN if (flash or self.card_open) else PANEL_HI
        panel(canvas, x0, y0, x1, y1, fill, 1.0, ACCENT if self.dragging else LINE)
        text(canvas, "Song.mp3", (x0 + 14, y0 + 30), 0.5, TEXT, 1)
        text(canvas, "audio - 3.4 MB", (x0 + 14, y0 + 56), 0.4, DIM, 1)
        text(canvas, "open" if self.card_open else "drag me", (x0 + 14, y0 + 78),
             0.4, GREEN if self.card_open else DIM, 1)

    def _draw_page(self, canvas) -> None:
        panel(canvas, 40, 610, 620, 700, (34, 36, 43), 1.0, LINE)
        text(canvas, "document view", (52, 630), 0.42, DIM, 1)
        line_height = max(9, int(9 * self.zoom / 100))
        y = 646
        while y < 694:
            width = int((420 - (y % 40) * 2) * self.zoom / 100)
            width = min(540, max(60, width))
            cv2.line(canvas, (52, y), (52 + width, y), (96, 102, 116), 2)
            y += line_height + 6

        # the album tray the card can be dragged into
        panel(canvas, 636, 556, 868, 700, (30, 33, 39), 1.0,
              GREEN if self.card[0] > 620 else LINE)
        text(canvas, "Album", (648, 672), 0.45, DIM, 1)
        text(canvas, "drop files here", (648, 690), 0.38, DIM, 1)

    def _draw_toasts(self, canvas) -> None:
        self.toasts = [toast for toast in self.toasts if self.frame - toast[1] < 55]
        panel(canvas, 40, 556, 620, 604, (22, 24, 29), 1.0, LINE)
        text(canvas, "last action", (52, 572), 0.38, DIM, 1)
        for index, (message, started, color) in enumerate(self.toasts[-2:][::-1]):
            age = self.frame - started
            fade = max(0.3, 1.0 - age / 55.0)
            text(canvas, message, (52, 588 + index * 16), 0.42,
                 tuple(int(c * fade) for c in color), 1)

    def _draw_context(self, canvas) -> None:
        if not self.context:
            return
        x, y, started = self.context
        if self.frame - started > 70:
            self.context = None
            return
        x = int(min(x, DESKTOP_W - 150))
        y = int(min(y, CANVAS_H - 130))
        panel(canvas, x, y, x + 140, y + 110, (46, 49, 57), 1.0, ACCENT)
        for index, item in enumerate(["Open", "Rename", "Delete"]):
            text(canvas, item, (x + 12, y + 26 + index * 30), 0.45, TEXT, 1)

    def _draw_ripples(self, canvas) -> None:
        self.ripples = [r for r in self.ripples if self.frame - r[2] < 14]
        for x, y, started in self.ripples:
            age = self.frame - started
            radius = 8 + age * 3
            cv2.circle(canvas, (int(x), int(y)), radius, AMBER, 1, cv2.LINE_AA)

    def _draw_cursor(self, canvas) -> None:
        x, y = int(self.cursor[0]), int(self.cursor[1])
        points = np.array([[x, y], [x, y + 20], [x + 5, y + 15], [x + 9, y + 24],
                           [x + 13, y + 22], [x + 9, y + 13], [x + 16, y + 13]])
        cv2.fillPoly(canvas, [points], TEXT)
        cv2.polylines(canvas, [points], True, (20, 20, 24), 1, cv2.LINE_AA)


def build_scenario() -> Scenario:
    from hc.gestures import BY_NAME

    segments = []
    for name, frames in ORDER:
        label = BY_NAME[name].label_en
        title, detail = label.split(" - ", 1)
        segments.append(Segment(name, frames, motion=MOTION.get(name, "still"),
                                title=title, detail=detail))
    return Scenario(segments)


def banner(canvas, title: str, detail: str, index: int, total: int) -> None:
    panel(canvas, 0, 0, DESKTOP_W, 76, (18, 20, 24), 0.92)
    cv2.line(canvas, (0, 76), (DESKTOP_W, 76), ACCENT, 1)
    text(canvas, title, (24, 44), 0.95, TEXT, 2, cv2.FONT_HERSHEY_DUPLEX)
    text(canvas, f"-> {detail}", (24, 66), 0.5, AMBER, 1)
    text(canvas, f"{index}/{total}", (DESKTOP_W - 80, 46), 0.55, DIM, 1)


def intro_frame(index: int, total: int) -> np.ndarray:
    canvas = np.zeros((CANVAS_H, CANVAS_W, 3), np.uint8)
    canvas[:] = (16, 17, 21)
    fade = min(1.0, (index + 1) / 12.0)
    text(canvas, "HAND CONTROL", (140, 250), 2.0,
         tuple(int(c * fade) for c in TEXT), 4, cv2.FONT_HERSHEY_DUPLEX)
    text(canvas, "version 2.0 - control the whole laptop with your hand",
         (144, 300), 0.8, tuple(int(c * fade) for c in ACCENT), 2)
    text(canvas, "20 gestures: cursor, clicks, drag, scroll, windows, media, zoom",
         (144, 352), 0.62, tuple(int(c * fade) for c in DIM), 1)
    panel(canvas, 140, 400, 1140, 500, (30, 32, 38), 1.0, AMBER)
    text(canvas, "The hand in this video is simulated.", (160, 436), 0.7, AMBER, 2)
    text(canvas, "The app is real: its own gesture recognition runs, and every click,", (160, 466), 0.55, TEXT, 1)
    text(canvas, "scroll, key press and drag you see is the app's own code acting.", (160, 490), 0.55, TEXT, 1)
    text(canvas, "Python - MediaPipe - OpenCV - pyautogui - MIT licence", (144, 560), 0.5, DIM, 1)
    return canvas


def outro_frame(index: int, total: int, fired: int) -> np.ndarray:
    canvas = np.zeros((CANVAS_H, CANVAS_W, 3), np.uint8)
    canvas[:] = (16, 17, 21)
    text(canvas, "All 20 gestures, driven by the app's own code", (110, 120), 0.95, TEXT, 2,
         cv2.FONT_HERSHEY_DUPLEX)
    rows = [
        ("Open palm", "move the cursor"), ("Closed fist", "left click"),
        ("Two fingers", "right click"), ("Three fingers", "double click"),
        ("Pinch and move", "drag and drop"), ("One finger up / down", "scroll up / down"),
        ("One finger right / left", "right / left arrow"), ("Three fingers sideways", "back / forward"),
        ("Four fingers, thumb tucked", "switch window (alt+tab)"),
        ("Thumbs up / down", "volume up / down"),
        ("Thumb right / left", "next / previous track"),
        ("Index + pinky", "play / pause"), ("Pinky only", "mute"),
        ("L shape, thumb up / down", "zoom in / out"),
    ]
    for index_row, (name, action) in enumerate(rows):
        column = index_row // 7
        row = index_row % 7
        x = 110 + column * 560
        y = 190 + row * 40
        text(canvas, name, (x, y), 0.52, AMBER, 1)
        text(canvas, action, (x + 250, y), 0.52, TEXT, 1)
    text(canvas, f"{fired} actions fired through the real engine in this recording",
         (110, 520), 0.6, GREEN, 1)
    text(canvas, "Free and open source - MIT - no paid APIs", (110, 560), 0.55, DIM, 1)
    text(canvas, "Hand input simulated: the camera, hand tracking and pyautogui were",
         (110, 600), 0.5, DIM, 1)
    text(canvas, "scripted for this recording; the rest is the app itself.",
         (110, 624), 0.5, DIM, 1)
    return canvas


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="/downloads/hand-control-demo-v2.mp4")
    parser.add_argument("--intro", type=int, default=70)
    parser.add_argument("--outro", type=int, default=110)
    parser.add_argument("--config", default="/tmp/hand-control-demo-config.json")
    parser.add_argument("--frames-dir", help="write a few sample frames here as PNG")
    args = parser.parse_args(argv)

    scenario = build_scenario()
    backend = RecordingBackend()
    desktop = Desktop()
    backend.listeners.append(desktop.apply)
    harness = AppHarness(scenario, backend)

    # A clean settings file for the recording: no start-up card over the HUD.
    import json

    from hc.config import DEFAULTS

    settings = dict(DEFAULTS)
    settings["help_seconds"] = 0
    Path(args.config).write_text(json.dumps(settings, indent=2))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{CANVAS_W}x{CANVAS_H}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    written = 0

    def write(canvas: np.ndarray) -> None:
        nonlocal written
        process.stdin.write(np.ascontiguousarray(canvas).tobytes())
        written += 1

    segments = scenario.segments
    current = {"index": 0}

    def on_frame(app_frame, frame_index: int) -> None:
        desktop.frame = frame_index
        segment = scenario.segment_at(max(0, frame_index - 1))
        canvas = np.zeros((CANVAS_H, CANVAS_W, 3), np.uint8)
        canvas[:] = (16, 17, 21)
        desktop_canvas = canvas[0:CANVAS_H, 0:DESKTOP_W]
        desktop.render(desktop_canvas)
        if segment is not None:
            number = segments.index(segment) + 1
            banner(canvas, segment.title, segment.detail, number, len(segments))

        preview = cv2.resize(app_frame, (380, 285), interpolation=cv2.INTER_AREA)
        canvas[16:301, 890:1270] = preview
        cv2.rectangle(canvas, (889, 15), (1270, 301), LINE, 1)
        text(canvas, "app window (real HUD)", (890, 322), 0.45, DIM, 1)

        panel(canvas, 888, 336, 1272, 470, PANEL, 1.0, LINE)
        text(canvas, "fired through the app", (898, 356), 0.42, DIM, 1)
        recent = backend.actions()[-5:]
        for row, call in enumerate(recent):
            text(canvas, f"- {' '.join(str(part) for part in call)}",
                 (898, 382 + row * 18), 0.42, TEXT, 1)

        panel(canvas, 888, 486, 1272, 560, PANEL, 1.0, LINE)
        text(canvas, "hand input: simulated", (898, 508), 0.45, AMBER, 1)
        text(canvas, "recognition + actions: the app", (898, 530), 0.42, DIM, 1)
        text(canvas, f"frame {frame_index}", (898, 552), 0.4, DIM, 1)

        text(canvas, "Hand Control 2.0 - demo", (890, 600), 0.6, TEXT, 1,
             cv2.FONT_HERSHEY_DUPLEX)
        text(canvas, "github.com/samygamalelshaeir-lab/hand-control", (890, 626), 0.42, DIM, 1)
        write(canvas)

    harness.on_frame = on_frame
    try:
        for index in range(args.intro):
            write(intro_frame(index, args.intro))
        harness.run(args.config)
        for index in range(args.outro):
            write(outro_frame(index, args.outro, len(backend.actions())))
    finally:
        process.stdin.close()
        process.wait()

    print(f"video: {out}  ({written} frames, {written / FPS:.1f}s, {out.stat().st_size / 1e6:.2f} MB)")
    print(f"actions fired: {len(backend.actions())}")
    for call in backend.actions():
        print("  ", call)
    if args.frames_dir:
        folder = Path(args.frames_dir)
        folder.mkdir(parents=True, exist_ok=True)
        for frame in harness.frames[::40]:
            cv2.imwrite(str(folder / f"frame-{harness.frames.index(frame):04d}.png"), frame)
    return 0


if __name__ == "__main__":
    sys.exit(main())
