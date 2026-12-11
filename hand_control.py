#!/usr/bin/env python3
"""Hand Control 2.0 - control your whole laptop with hand gestures.

Run it, keep the small camera window visible, and use your hand:

  open palm    move the cursor        fist         left click
  pinch        drag and drop          two fingers  right click
  three        double click           four fingers switch window
  index up     scroll up              index down   scroll down
  index right  right arrow            index left   left arrow
  thumbs up    volume up              thumbs down  volume down
  thumb right  next track             thumb left   previous track
  index+pinky  play / pause           pinky        mute
  L + thumb up zoom in                L + thumb down zoom out

Keys in the camera window: space pauses and resumes control, g shows the
gesture card, h hides the HUD, r reloads the settings file, q quits.

Settings live in hand_control_config.json next to this file (created on the
first run), so thresholds can be tuned without editing code.
"""

from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

from hc import config as config_module
from hc import i18n
from hc.actions import ActionController, PyAutoGuiBackend
from hc.engine import GestureEngine
from hc.gestures import GESTURES, detect, palm_point
from hc.hud import Hud

WINDOW_NAME = "Hand Control 2.0"
LOG_NAME = "hand_control.log"

KEY_CODES = {"space": 32, "q": ord("q"), "h": ord("h"), "r": ord("r"),
             "g": ord("g")}


def log_line(text: str) -> None:
    """Append to hand_control.log so a user can send it back when something fails."""
    try:
        with open(LOG_NAME, "a", encoding="utf-8") as handle:
            handle.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {text}\n")
    except OSError:
        pass


def print_gesture_map() -> None:
    print(f"{'gesture':<22}{'action':<28}arabic")
    print("-" * 92)
    for gesture in GESTURES:
        print(f"{gesture.label_en.split(' - ')[0]:<22}"
              f"{gesture.label_en.split(' - ')[-1]:<28}{gesture.label_ar}")


def show_message(cv2, title: str, lines: list[str], seconds: float = 4.0) -> None:
    """Show a short message in a window (English text only: cv2 cannot draw Arabic)."""
    try:
        import numpy as np

        frame = np.zeros((220, 640, 3), dtype=np.uint8)
        for index, line in enumerate(lines):
            cv2.putText(frame, line, (24, 60 + index * 34), cv2.FONT_HERSHEY_SIMPLEX,
                        0.62, (240, 240, 240), 2, cv2.LINE_AA)
        cv2.imshow(title, frame)
        deadline = time.time() + seconds
        while time.time() < deadline:
            if cv2.waitKey(50) & 0xFF in (ord("q"), 27):
                break
        cv2.destroyAllWindows()
    except Exception:  # a broken display must never hide the console message
        pass


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Control your laptop with hand gestures.")
    parser.add_argument("--config", help="path to a settings JSON file")
    parser.add_argument("--camera", type=int, help="camera index (overrides the settings file)")
    parser.add_argument("--no-hud", action="store_true", help="start with the HUD hidden")
    parser.add_argument("--list-gestures", action="store_true",
                        help="print the gesture map and exit")
    parser.add_argument("--version", action="store_true", help="print the version and exit")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)

    if args.version:
        from hc import __version__

        print(f"Hand Control {__version__}")
        return 0
    if args.list_gestures:
        print_gesture_map()
        return 0

    settings, config_path, notes = config_module.load(args.config)
    if args.camera is not None:
        settings["camera_index"] = args.camera
    if args.no_hud:
        settings["hud"] = False

    language = str(settings.get("language", "both"))
    for note in notes:
        print(note)
        log_line(note)

    try:
        import cv2
        import mediapipe as mp
    except ImportError as exc:
        message = i18n.bilingual("missing_dependency", module=exc.name)
        print(message)
        log_line(message)
        return 2

    # ---- camera -----------------------------------------------------------
    camera_index = int(settings.get("camera_index", 0))
    capture = cv2.VideoCapture(camera_index)
    if not capture.isOpened():
        message = i18n.bilingual("camera_error", index=camera_index)
        print(message)
        log_line(message)
        show_message(cv2, WINDOW_NAME, [
            i18n.msg("en", "camera_error_short"),
            "",
            f"camera index: {camera_index}",
            "close Zoom / browser tabs using the camera",
            "or change camera_index in hand_control_config.json",
        ])
        return 1

    backend = PyAutoGuiBackend()
    controller = ActionController(backend, settings)
    engine = GestureEngine(controller, settings)
    hud = Hud(settings)

    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils

    print(f"Hand Control 2.0 - settings: {config_path}")
    print(i18n.for_language(language, "help_footer"))
    log_line(f"started with settings {config_path}")

    first_frame = True
    running = True
    try:
        with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7,
                            min_tracking_confidence=0.6) as hands:
            while running:
                ok, frame = capture.read()
                if not ok:
                    message = i18n.bilingual("camera_busy")
                    print(message)
                    log_line(message)
                    show_message(cv2, WINDOW_NAME, [
                        i18n.msg("en", "camera_busy"),
                    ])
                    break
                if first_frame:
                    first_frame = False
                    frame_height, frame_width = frame.shape[:2]
                    log_line(f"camera {camera_index} gave {frame_width}x{frame_height} frames")

                if settings.get("mirror", True):
                    frame = cv2.flip(frame, 1)
                height, width = frame.shape[:2]
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = hands.process(rgb)

                detection = None
                palm_xy = None
                if result.multi_hand_landmarks:
                    hand = result.multi_hand_landmarks[0]
                    mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                    detection = detect(hand.landmark, width, height, settings)
                    palm_xy = palm_point(hand.landmark, width, height)

                outcome = engine.update(
                    detection.name if detection else None,
                    palm_xy, width, height,
                )
                for _action, label in outcome.fired:
                    hud.flash()
                    print(f"  {label}")

                now = time.time()
                hud.draw(frame, outcome, detection, now, dragging=outcome.dragging)
                cv2.imshow(WINDOW_NAME, frame)

                key = cv2.waitKey(1) & 0xFF
                if key == 255:
                    pass
                elif key == KEY_CODES[settings.get("hotkeys", {}).get("quit", "q")]:
                    running = False
                elif key == KEY_CODES[settings.get("hotkeys", {}).get("toggle", "space")]:
                    paused = engine.toggle_pause()
                    message = i18n.for_language(language, "paused" if paused else "resumed")
                    print(message)
                    log_line(message)
                elif key == KEY_CODES[settings.get("hotkeys", {}).get("hud", "h")]:
                    hud.enabled = not hud.enabled
                elif key == KEY_CODES[settings.get("hotkeys", {}).get("help", "g")]:
                    hud.toggle_help()
                elif key == KEY_CODES[settings.get("hotkeys", {}).get("reload", "r")]:
                    settings, config_path, notes = config_module.load(args.config)
                    if args.camera is not None:
                        settings["camera_index"] = args.camera
                    if args.no_hud:
                        settings["hud"] = False
                    engine.settings = settings
                    engine.controller.settings = settings
                    hud.settings = settings
                    hud.enabled = bool(settings.get("hud", True))
                    engine.reset()
                    message = i18n.for_language(language, "config_reloaded", path=config_path)
                    print(message)
                    log_line(message)
                    for note in notes:
                        print(note)

                try:
                    if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                        running = False
                except cv2.error:
                    running = False
    except KeyboardInterrupt:
        pass
    except Exception:
        details = traceback.format_exc()
        print(details)
        log_line("crashed:\n" + details)
        raise
    finally:
        if engine.dragging:
            try:
                controller.fire("drag_end")
            except Exception:
                pass
        capture.release()
        cv2.destroyAllWindows()
        message = i18n.for_language(language, "quit")
        print(message)
        log_line("stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
