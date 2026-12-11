# Hand Control

Control your laptop with hand gestures, using only the webcam.

Built with Python, [MediaPipe](https://developers.google.com/mediapipe) (hand tracking), OpenCV (camera) and pyautogui (keyboard and mouse control).

## Gestures

| Gesture | What it does |
|---|---|
| 👍 Thumbs up | Volume up (keeps going while you hold it) |
| 👎 Thumbs down | Volume down (keeps going while you hold it) |
| ☝️ Point right with your index finger | Right arrow |
| ☝️ Point left with your index finger | Left arrow |
| 🤏 Pinch thumb and index together | Space bar (one press per pinch) |
| 🖐️ Open palm | Move the mouse cursor (the cursor follows your hand) |
| ✊ Closed fist | Left click (one click per fist, open your hand before clicking again) |

Press `q` in the camera window to quit. Closing the camera window also quits.

## Quick start (Windows, no Python needed)

1. Go to the [Releases](../../releases) page.
2. Download `HandControl.exe`.
3. Double-click it. The first launch takes 10-30 seconds.

> Windows may show a "protected your PC" warning because the app is not code-signed. Click **More info → Run anyway**.

> The release was built before mouse control was added. Rebuild it from source (below) to get the mouse gestures.

## Run from source

Requires Python 3.9 - 3.12.

```bash
   git clone https://github.com/samygamalelshaeir-lab/hand-control.git
   cd hand-control
   pip install -r requirements.txt
   python hand_control.py
```

If `pip install` fails, you are probably on Python 3.13 or newer. MediaPipe has no installer for it yet; use Python 3.12.

## How it works

1. MediaPipe detects 21 landmarks on your hand in every webcam frame.
2. `detect_gesture()` compares distances between landmarks (for example, a finger is extended when its tip is farther from the wrist than its middle joint). Distances are divided by hand size, so it works at any distance from the camera.
3. A gesture must stay stable for a few frames before it triggers (debounce), which avoids accidental presses. Changing your hand stops the old gesture immediately.
4. pyautogui sends the matching key press, or moves the mouse and clicks.

## Mouse control

- Hold an **open palm** and the cursor follows your hand. The outer 15% of the camera frame is ignored, so you can reach the screen edges without your hand leaving the picture.
- Make a **fist** to left click. It clicks once per fist; open your hand and close it again to click again.
- Movement is smoothed, so the cursor glides instead of jittering. A slow hand gives fine control, a fast hand crosses the screen.
- Mouse control works whichever window is focused. Arrow keys and space still go to the focused window, so click the video or slides you want to control first.

## Settings

At the top of `hand_control.py`:

| Setting | Meaning |
|---|---|
| `PINCH_THRESHOLD` | How close thumb and index must be to count as a pinch |
| `STABLE_FRAMES` | Frames a gesture must hold before it triggers |
| `VOLUME_INTERVAL` | Seconds between volume steps while holding |
| `ARROW_INTERVAL` | Seconds between arrow presses while holding |
| `FOLDED_RATIO` | How folded a finger must be to count as closed (keeps a fist from reading as a pinch) |
| `MOUSE_MARGIN` | How much of the camera frame edge is ignored when steering the cursor. Lower it if your hand cannot reach the screen corners |
| `MOUSE_SMOOTHING` | 0 to 1. Higher follows the hand faster, lower is smoother and slower |
| `CLICK_COOLDOWN` | Seconds before a second click can fire |

## Build the .exe yourself

```bash
pip install pyinstaller
python -m PyInstaller --onefile --name HandControl --collect-all mediapipe hand_control.py
```

The result is in `dist/HandControl.exe`. It is large (around 250 MB) because MediaPipe is bundled inside it.

## Notes

- Volume keys work on Windows. On macOS, pyautogui cannot press volume keys, so the thumbs up and thumbs down gestures do nothing there.
- Close other apps that use the camera (Zoom, browser tabs) before running.
- Arrow keys and Space go to the window that has focus. Click on the video or slides you want to control, and keep the camera window visible beside it.

## License

MIT
