# Downloading and running Hand Control on Windows

This guide is for anyone who wants to use the program, even without programming
knowledge and without a GitHub account.

## 1) Download the program

1. Open this link in any browser: <https://github.com/samygamalelshaeir-lab/hand-control/releases/latest>
2. Under **Assets**, click `HandControl.exe`.
3. The file lands in your Downloads folder.

You do not need a GitHub account or a sign in. The page is open to anyone, and you can
send the link to anyone.

## 2) Run it

1. Double click `HandControl.exe`.
2. The first time, Windows may say **"Windows protected your PC"**. That happens
   because the file is not code signed (signing costs money and the program is free).
   - Click **More info**
   - Then **Run anyway**
3. If Windows asks for camera permission, choose **Allow**.
4. Wait 10 to 30 seconds the first time, then it opens straight away.

## 3) First use

- A small window opens with the camera picture in it.
- For the first 8 seconds a card shows every gesture. You do not need to memorise
  anything.
- Move your hand in the middle of the picture. Try the **open palm** first: the
  pointer will follow your hand.
- To click: make a **fist**.
- To stop control completely: press **Space** in the camera window.
- To quit: press **q**.

## 4) If something goes wrong

If you hit a problem or have a suggestion about HandControl,
[send it here](https://docs.google.com/forms/d/e/1FAIpQLSf7bWw6qCifxYrxS0K8TeBLzXC0WVGrAMlNnhzqg4tCthkkvA/viewform?usp=header).

| Problem | Fix |
|---|---|
| "Camera not found" | Close Zoom, Teams or any tab using the camera, then start the program again |
| The pointer moves too fast | Open `hand_control_config.json` next to the program and lower `mouse_smoothing` |
| The pointer does not reach the screen edges | Lower `mouse_margin` from 0.15 to 0.10 |
| The gesture cannot tell a fist from a pinch | Bring your hand closer to the camera and add light |
| The program does not open at all | Look at `hand_control.log` next to it and send it to anyone helping you |

`hand_control.log` is written automatically next to the program and holds every error
in Arabic and English.

## 5) Requirements

- Windows 10 or 11
- A camera (any ordinary laptop camera)
- No internet needed after the download
- No account and no subscription
