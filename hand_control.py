"""
Hand Control: control your laptop with hand gestures using only the webcam.

Gestures:
  Thumbs up            -> Volume up   (repeats while held)
  Thumbs down          -> Volume down (repeats while held)
  Point right (index)  -> Right arrow
  Point left (index)   -> Left arrow
  Pinch thumb + index  -> Space bar   (one press per pinch)
  Open palm            -> Move the mouse cursor
  Closed fist          -> Left click  (one click per fist)

IMPORTANT: arrow keys and space are sent to whichever window has focus.
Click on the window you want to control (video, slides, ...) so it has
focus, and keep the camera window visible beside it. The mouse cursor and
clicks go to the whole screen, so they work whichever window is focused.

Press 'q' in the preview window, or close that window, to quit.
"""

import math
import time

import cv2
import mediapipe as mp
import pyautogui

pyautogui.PAUSE = 0
pyautogui.FAILSAFE = False

# ---------- Settings ----------
CAMERA_INDEX = 0
STABLE_FRAMES = 3          # frames a gesture must stay the same before it counts
VOLUME_INTERVAL = 0.12     # seconds between volume steps while holding
ARROW_INTERVAL = 0.6       # seconds between arrow presses while holding
PINCH_THRESHOLD = 0.35     # thumb-index distance relative to hand size
POINT_MIN_LENGTH = 0.5     # index length (relative to hand size) to count as pointing
FOLDED_RATIO = 0.9         # finger tip this close to the wrist (x middle joint) = folded
MOUSE_MARGIN = 0.15        # frame edge ignored when mapping the hand to the screen
MOUSE_SMOOTHING = 0.35     # 0..1: higher follows the hand faster, lower is smoother
CLICK_COOLDOWN = 0.35      # seconds before another click can fire
# ------------------------------

WINDOW_NAME = "Hand Control (press q to quit)"

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils


def detect_gesture(lm, w, h):
    """Return (gesture, pinch_ratio). Uses pixel coordinates so horizontal
    and vertical distances are measured equally."""

    def pt(i):
        return lm[i].x * w, lm[i].y * h

    def d(a, b):
        ax, ay = pt(a)
        bx, by = pt(b)
        return math.hypot(ax - bx, ay - by)

    size = d(0, 9)  # wrist -> middle finger base = hand size
    if size == 0:
        return None, 0.0

    def extended(tip, pip):
        return d(0, tip) > d(0, pip) * 1.15

    index = extended(8, 6)
    middle = extended(12, 10)
    ring = extended(16, 14)
    pinky = extended(20, 18)
    others_curled = not (middle or ring or pinky)
    # An index folded into the palm (a fist) is never a pinch, and a pinch is
    # never a fist. Comparing the tip to its middle joint keeps them apart.
    index_folded = d(0, 8) <= d(0, 6) * FOLDED_RATIO

    pinch_ratio = d(4, 8) / size

    # 1) Pinch (thumb tip close to index tip, index reaching out not folded in)
    if pinch_ratio < PINCH_THRESHOLD and not index_folded:
        return "pinch", pinch_ratio

    # 2) Thumbs up / down
    if not index and others_curled:
        tx, ty = pt(4)
        bx, by = pt(2)
        dx, dy = tx - bx, ty - by
        if abs(dy) > abs(dx) and abs(dy) / size > 0.5:
            return ("thumb_up" if dy < 0 else "thumb_down"), pinch_ratio

    # 3) Pointing left / right
    if index and others_curled:
        tx, ty = pt(8)
        bx, by = pt(5)
        dx, dy = tx - bx, ty - by
        if abs(dx) > abs(dy) and abs(dx) / size > POINT_MIN_LENGTH:
            return ("point_right" if dx > 0 else "point_left"), pinch_ratio

    # 4) Open palm -> the mouse follows this hand
    if index and middle and ring and pinky:
        return "palm", pinch_ratio

    # 5) Closed fist -> click
    if index_folded and others_curled:
        return "fist", pinch_ratio

    return None, pinch_ratio


def palm_point(lm, w, h):
    """Middle finger base: a steady point in the middle of the hand."""
    return lm[9].x * w, lm[9].y * h


def map_to_screen(px, py, w, h, screen_w, screen_h):
    """Map a point in the camera frame to a point on the screen.

    The outer MOUSE_MARGIN of the frame is ignored so the cursor can reach the
    screen edges without the hand leaving the picture."""

    span = 1.0 - 2.0 * MOUSE_MARGIN
    nx = (px / w - MOUSE_MARGIN) / span
    ny = (py / h - MOUSE_MARGIN) / span
    nx = min(max(nx, 0.0), 1.0)
    ny = min(max(ny, 0.0), 1.0)
    return nx * (screen_w - 1), ny * (screen_h - 1)


LABELS = {
    "pinch": "Space",
    "thumb_up": "Volume Up",
    "thumb_down": "Volume Down",
    "point_right": "Right Arrow",
    "point_left": "Left Arrow",
    "palm": "Mouse",
    "fist": "Click",
}


def main():
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("Could not open the webcam.")
        return

    screen_w, screen_h = pyautogui.size()

    last_candidate = None
    stable_count = 0
    active = None
    last_fire = 0.0
    pinch_latched = False
    click_latched = False
    last_click = 0.0
    last_sent = ""
    last_sent_time = 0.0
    smooth_x = None
    smooth_y = None

    def send(key):
        nonlocal last_sent, last_sent_time
        pyautogui.press(key)
        last_sent = key
        last_sent_time = time.time()

    try:
        with mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.6,
        ) as hands:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break

                frame = cv2.flip(frame, 1)
                h, w = frame.shape[:2]
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = hands.process(rgb)

                candidate = None
                pinch_ratio = 0.0
                palm_xy = None
                if result.multi_hand_landmarks:
                    hand = result.multi_hand_landmarks[0]
                    mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                    candidate, pinch_ratio = detect_gesture(hand.landmark, w, h)
                    palm_xy = palm_point(hand.landmark, w, h)

                if candidate == last_candidate:
                    stable_count += 1
                else:
                    # The gesture changed: stop the old one straight away so it
                    # cannot keep firing while the new one is being confirmed.
                    last_candidate = candidate
                    stable_count = 1
                    active = None
                    last_fire = 0.0

                if stable_count >= STABLE_FRAMES:
                    active = candidate

                if active != "pinch":
                    pinch_latched = False
                if active != "fist":
                    click_latched = False

                now = time.time()
                if active == "pinch":
                    if not pinch_latched:
                        send("space")
                        pinch_latched = True
                elif active in ("thumb_up", "thumb_down"):
                    if now - last_fire >= VOLUME_INTERVAL:
                        send("volumeup" if active == "thumb_up" else "volumedown")
                        last_fire = now
                elif active in ("point_right", "point_left"):
                    if now - last_fire >= ARROW_INTERVAL:
                        send("right" if active == "point_right" else "left")
                        last_fire = now
                elif active == "palm" and palm_xy is not None:
                    target_x, target_y = map_to_screen(
                        palm_xy[0], palm_xy[1], w, h, screen_w, screen_h
                    )
                    if smooth_x is None:
                        # Start from the cursor's real position so the first
                        # move glides instead of jumping across the screen.
                        current = pyautogui.position()
                        smooth_x, smooth_y = current[0], current[1]
                    smooth_x += (target_x - smooth_x) * MOUSE_SMOOTHING
                    smooth_y += (target_y - smooth_y) * MOUSE_SMOOTHING
                    pyautogui.moveTo(int(round(smooth_x)), int(round(smooth_y)))
                elif active == "fist":
                    if not click_latched and now - last_click >= CLICK_COOLDOWN:
                        pyautogui.click()
                        click_latched = True
                        last_click = now
                else:
                    smooth_x = None
                    smooth_y = None

                cv2.putText(frame, LABELS.get(active, "No gesture"), (20, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(frame, f"pinch ratio: {pinch_ratio:.2f}", (20, 75),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 1)
                if now - last_sent_time < 1.0:
                    cv2.putText(frame, f"sent: {last_sent}", (20, 105),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
                cv2.imshow(WINDOW_NAME, frame)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
                try:
                    if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                        break
                except cv2.error:
                    # The window is gone (closed with the X button).
                    break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
