# Hand Control

I am Samy, a computer science student. This program points the camera at your hand
and turns its movement into a mouse and a keyboard, so you can drive the laptop
without touching it.

Free and open source (MIT). No paid API, no account, no sign up. It runs on Windows,
and on Python 3.9 to 3.12 on macOS and Linux too.

## Why I built it

I wanted to know how much a plain camera could understand about a human hand with no
extra hardware. It started as a small MediaPipe experiment and turned into a full
app: twenty gestures, settings in a file, and a window that shows your hand while it
works.

I use it myself, so I made it open and work straight away: no internet, no account,
no setup steps.

![The app window](docs/shots/hand-control.png)

The on-screen labels are short English words, because OpenCV cannot draw Arabic
letters. Console messages come in Arabic and English (set `language` in the config).

## The gestures (20)

| Gesture | What it does |
|---|---|
| 🖐 Open palm | Move the pointer (it follows your hand) |
| ✊ Fist | Left click |
| ✌️ Two fingers (index and middle) | Right click |
| 🤟 Three fingers | Double click |
| 🤏 Pinch (thumb and index) | Hold and drag, releasing the pinch drops it |
| ☝️ One finger up | Scroll up (repeats while you hold it) |
| ☝️ One finger down | Scroll down |
| ☝️ One finger right | Arrow right |
| ☝️ One finger left | Arrow left |
| ☝️☝️☝️ Three fingers left | Back (alt+left) |
| ☝️☝️☝️ Three fingers right | Forward (alt+right) |
| 🖖 Four fingers with the thumb folded in | Switch windows (alt+tab) |
| 👍 Thumb up | Volume up |
| 👎 Thumb down | Volume down |
| 🤙 Thumb right | Next track |
| 🤙 Thumb left | Previous track |
| 🤘 Index and little finger | Play / pause |
| 🤫 Little finger only | Mute |
| 👆+👍 L shape with the thumb up | Zoom in |
| 👆+👎 L shape with the thumb down | Zoom out |

A gesture has to hold steady for a few frames before it fires, and it fires once no
matter how long you keep holding it. To repeat it, change your hand shape and come
back to it.

Open palm with the thumb folded in (four fingers) means switch windows, so keep the
thumb out when you move the pointer.

A fist is a left click wherever the thumb is, beside the fingers or folded into the
palm. A thumb extended away from the fingers is a thumb gesture (volume or track), not
a click.

## Keys in the camera window

| Key | What it does |
|---|---|
| `Space` | Pause or resume control (the hand is ignored completely) |
| `g` | Show or hide the gesture card |
| `h` | Hide the on-screen display |
| `r` | Reload the config file |
| `q` | Quit |

The card with every gesture shows by itself for the first 8 seconds, so you do not
have to memorise anything before you start.

## Download

1. Open the download page: <https://github.com/samygamalelshaeir-lab/hand-control/releases/latest>
2. Download `HandControl.exe` from the Assets section.
3. Double click it. The first run takes 10 to 30 seconds.

> **Before you run it:** the file is not code signed, so SmartScreen may say "Windows
> protected your PC": click **More info** and then **Run anyway**. On machines with
> Smart App Control on, Windows may block it outright with no "Run anyway" button.
> Do not change your machine's protection settings to run a program from someone you
> do not know.

If you hit a problem or have a suggestion about HandControl,
[send it here](https://docs.google.com/forms/d/e/1FAIpQLSf7bWw6qCifxYrxS0K8TeBLzXC0WVGrAMlNnhzqg4tCthkkvA/viewform?usp=header).

### Checking the file (SHA-256)

The SHA-256 of `HandControl.exe` in v1.1 (code 2.0.0):

```
bff661f2c7392c0cb5957aa80a01e8cd35a0d58aad88d0673ec0d2d12184cfb3
```

In PowerShell:

```
Get-FileHash .\HandControl.exe -Algorithm SHA256
```

It has to match exactly.

## Limits, honestly

- **Light and a hand close enough:** a gesture does not fire if your hand is far from
  the camera or the room is dark.
- **One gesture fires once** until you change your hand shape, on purpose, so it does
  not click a hundred times by accident.
- **The pinch is what holds and drops**, and if the thumb is folded into the palm
  while you move the pointer, the program may read it as switch windows.
- **Thumb gestures need the thumb out:** if the thumb stays against the fingers it
  will not be read as volume or track. Extend the thumb away from your hand while you
  make the gesture.
- **It really does move your mouse and keyboard**, so be careful the first time, and
  keep the pause key (`Space`) within reach.
- **The file is big** (about 231 MB) because MediaPipe travels inside it, and it needs
  Windows 10 or 11, and Python 3.12 or lower if you run it from source (not 3.13).
- **The on-screen display is English:** the labels inside the window are short English
  words and Arabic lives in the console only, which is a limit of OpenCV itself and
  not a choice.
- **One camera at a time**, and no touch screens.

## The config file

The first run writes `hand_control_config.json` next to the program. You can set
everything from it without touching the code:

| Setting | Meaning |
|---|---|
| `camera_index` | Camera number (0 is the first camera, 1 the next) |
| `stable_frames` | How many frames a gesture must hold before it fires |
| `pinch_threshold` | How close the thumb and index must be to count as a pinch |
| `point_min_length` | How long a finger must be to count as pointing |
| `thumb_out_ratio` | How far the thumb must sit from the palm (relative to the finger spread) to count as a thumb gesture rather than a fist |
| `mouse_margin` | A share of the camera edge that is ignored, so the pointer can reach the screen edge |
| `mouse_smoothing` | 0 to 1: higher follows your hand faster |
| `drag_smoothing` | The same, while dragging |
| `mouse_sensitivity` | Above 1 means a small hand move covers the whole screen |
| `cooldown_seconds` | Minimum time between two firings of the same gesture |
| `scroll_interval` / `scroll_step` | Scroll speed and how far each step goes |
| `volume_interval` / `arrow_interval` / `zoom_interval` | Repeat speed for each gesture |
| `shortcuts` | The shortcuts themselves (`back`, `forward`, `alt_tab`, `zoom_in`, `zoom_out`) |
| `hud`, `show_fps`, `help_seconds` | How the display looks |
| `hotkeys` | The control keys (`toggle`, `quit`, `hud`, `reload`, `help`) |
| `language` | `ar`, `en` or `both` for the console messages |

If the file has a mistake in it, the program runs on the defaults and tells you in the
console.

## Running from source

```bash
git clone https://github.com/samygamalelshaeir-lab/hand-control.git
cd hand-control
pip install -r requirements.txt
python hand_control.py
```

`python hand_control.py --list-gestures` prints the gesture table in the console.

## Tests

Every gesture is tested without a camera: the camera, MediaPipe and pyautogui are
replaced with scripted input, but the rest is the real code.

```bash
pip install -r requirements-dev.txt
python tests/run_tests.py
```

There is also an end to end test (`tests/test_app_loop.py`) that runs
`hand_control.main()` itself and checks that every gesture reaches the mouse and the
keyboard the right way.

## Demo video

`demo/make_demo.py` records a video of the app while it runs. Same approach as the
tests: the real app, with the hand input simulated.

```bash
python demo/make_demo.py --out demo/hand-control-demo.mp4
```

## Building the exe

```bash
pip install pyinstaller
python -m PyInstaller --onefile --name HandControl --version-file version_info.txt \
    --collect-all mediapipe hand_control.py
```

The result is `dist/HandControl.exe`. A GitHub Actions workflow builds the exe and
uploads it to Releases automatically when I push a tag like `v2.1.0`, so you do not
need Windows to make a build. `version_info.txt` is what puts the version number
inside the exe so Windows shows it in Properties.

## Privacy

- The camera picture is never shown, never recorded and never uploaded to any server.
- No internet is needed after the download, and there is no account and no tracking.
- What is saved on your machine: `hand_control_config.json` (your settings), and a log
  file if the program writes one.

## Common problems

| Problem | Fix |
|---|---|
| "Camera not found" | Close Zoom and any tab using the camera, or change `camera_index` in the config |
| The camera opened but there is no picture | Same fix: another program is using the camera |
| `pip install` failed | You are on Python 3.13 or newer; use 3.12 |
| The pointer shakes | Lower `mouse_smoothing` to 0.2 or 0.15 |
| The pointer does not reach the screen edge | Lower `mouse_margin` to 0.1 |
| The gesture does not fire | Bring your hand closer to the camera or add light, and watch the `pinch` readout on screen |
| Windows blocked it with no Run anyway button | That is Smart App Control, and there is no way around it from inside the program |

## Licence

MIT (see `LICENSE`). The project contains the MediaPipe Hands model under Apache 2.0.

## How to reach me

Any question, problem or suggestion: open an issue in this repository, or reach me on
GitHub at [@samygamalelshaeir-lab](https://github.com/samygamalelshaeir-lab) or on
[LinkedIn](https://www.linkedin.com/in/samy-gamal-elshaeir-181b48357).

## About me

I am Samy Gamal, a computer science student at King Salman International University,
third year, graduating 2028. I build small apps end to end, from the idea to the
version people download, and I work in Python and Flutter.

I am looking for an internship in Flutter, web or security, remote or in Egypt.
